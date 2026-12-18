import subprocess
import time
import random
import sys

BOT_ID = sys.argv[1] if len(sys.argv) > 1 else f"Fuzzer_{random.randint(100, 999)}"

# --- BOZUK / ZORLAYICI PAYLOAD HAVUZU ---
BAD_NICKS = [
    "user@with@at",               # Yasaklı @ karakteri
    "user with spaces",           # Yasaklı boşluk
    "A" * 500,                    # Aşırı uzun nick
    "   ",                        # Sadece boşluk
    "🚀🔥_emoji_nick",            # Unicode / Emoji testi
    "'; DROP TABLE users; --",    # SQL Injection taklidi
    "%s%x%d%n",                   # Format string exploit taklidi
]

FUZZ_MESSAGES = [
    "A" * 4000,                   # Dev mesaj (Buffer / JSON parser stresi)
    "{\"type\": \"FAKE\", \"pl\": \"hack\"}", # Sunucuyu kafalamak için elle yazılmış JSON
    "@@@@@@@@@@@@@@@@@",          # Bozuk DM formatı
    "/join " + "B" * 1000,        # Devasa oda adı
    "/dm  ",                      # Hedefi olmayan DM
    "\n\n\n\n\n",                 # Peş peşe newline
    "İşğüöçŞĞÜÖÇ_utf8_test",     # Türkçe UTF-8 sınır testi
    "/leave",                     # Aniden odadan çıkma
    "/q"                          # Aniden bağlantı kesme
]

def run_fuzzer_session(session_num):
    print(f"\n⚡ [{BOT_ID}] --- OTURUM #{session_num} BAŞLATILIYOR ---")

    # Client sürecini başlat
    process = subprocess.Popen(
        [sys.executable, "client.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )

    def send(data, delay=0.1):
        """Süreç canlıysa veriyi basar."""
        if process.poll() is not None:
            return False
        time.sleep(delay)
        try:
            process.stdin.write(data + "\n")
            process.stdin.flush()
            return True
        except Exception:
            return False

    # 1. NICKNAME STRESİ (%40 ihtimalle hatalı/bozuk nick dener)
    if random.random() < 0.4:
        nick = random.choice(BAD_NICKS)
    else:
        nick = f"{BOT_ID}_{random.randint(10, 99)}"
    
    send(nick, delay=0.3)

    # 2. ODA & ŞİFRE STRESİ
    room = random.choice(["GenelOda", "A" * 200, ""])
    send(room, delay=0.3)
    send("1234", delay=0.3)
    send("y", delay=0.3) # Oda yoksa kur komutu

    # 3. MİKRO-BOMBARDIMAN DÖNGÜSÜ
    step = 0
    while process.poll() is None:
        step += 1
        payload = random.choice(FUZZ_MESSAGES)
        
        # %20 ihtimalle spam (0.01 sn aralıklarla peş peşe 8 paket)
        if random.random() < 0.2:
            for _ in range(8):
                if not send("SPAM_" + payload, delay=0.01):
                    break
        else:
            if not send(payload, delay=random.uniform(0.05, 0.4)):
                break

        # Tek oturumda çok kalmasın, 40 hamlede bir kendini resetleyip yeni nickle girsin
        if step > 40:
            send("/q", delay=0.1)
            break

    # 4. ÇÖKME / KAPANMA ANALİZİ
    stdout, stderr = process.communicate()
    ret_code = process.returncode

    if ret_code != 0:
        print(f"💥 [{BOT_ID}] CLIENT ÇÖKTÜ! (Exit Code: {ret_code})")
        if stderr:
            print(f"🔴 [{BOT_ID}] TRACEBACK:\n{stderr[-400:]}")
    else:
        print(f"💀 [{BOT_ID}] Oturum kapandı / Sunucu bağlantıyı kesti.")

def main():
    session = 1
    print(f"🔥 [{BOT_ID}] DURMAKSIZIN ÇALIŞAN FUZZER BAŞLATILDI (Durdurmak için Ctrl+C)")
    
    while True:
        try:
            run_fuzzer_session(session)
            session += 1
            time.sleep(1) # Reincarnation gecikmesi
        except KeyboardInterrupt:
            print(f"\n👋 [{BOT_ID}] Fuzzer durduruldu.")
            break

if __name__ == "__main__":
    main()