# Py-Room Chat Protocol (PRCP) Specification v1.0

## 1. Overview
Py-Room Chat Protocol (PRCP), raw TCP soketleri üzerinde çalışan, JSON formatında serileştirilmiş ve Yeni Satır İmi (`\n`) ile sonlandırılmış (Line-delimited JSON) bir uygulama katmanı iletişim protokolüdür.

---

## 2. Packet Framing & Transport
- **Transport Layer:** TCP / IP
- **Encoding:** UTF-8
- **Delimiter:** `\n` (Newline - Line-delimited JSON framing)

---

## 3. Data Packet Schema

Her veri paketi aşağıdaki JSON yapısını takip etmek zorundadır:

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `msg-id` | String | Yes | Benzersiz mesaj kimliği (örn. `msg-a1b2c3d4`). |
| `type` | String | Yes | İşlem türü belirteci. |
| `to` | String | Yes | Mesaj alıcısı (`SRV`, `RM`, veya `<nickname>`). |
| `fr` | String | Conditional | Gönderen bilgisi. **Yalnızca sunucu tarafından eklenir.** |
| `pl` | String | Yes | İşlem yükü / Mesaj içeriği veya durum kodu. |
| `tm` | String | Conditional | Zaman damgası (`YYYY-MM-DD HH:MM:SS`). **Yalnızca sunucu tarafından eklenir.** |
| `v` | Float | Yes | Protokol versiyonu (varsayılan `1.0`). |

---

## 4. Message Types & Commands

### 4.1 Client Request Types
* `MSG`: Odaya veya özel kullanıcıya mesaj yayınlama.
* `CRT`: Yeni oda oluşturma isteği.
* `JN`: Odaya katılma isteği.
* `JNMN`: Ana lobiye katılım isteği.
* `QT`: Aktif odadan ayrılma isteği.
* `DISC`: Bağlantıyı tamamen sonlandırma bildirimi.
* `PING`: Bağlantı durum kontrolü (Heartbeat).

### 4.2 Server Response Types
* `ACK`: İşlemin başarılı olduğunu doğrular (Belirli bir onay/başarı kodu içerir).
* `ERR`: Hata bildirimi (Standartlaştırılmış hata kodu ve mesajı içerir).
* `PONG`: `PING` paketine verilen durum yanıtı.
* `SYS`: Sistem duyuruları ve olay bildirimleri.

---

## 5. Protocol Rules & Constraints

1. **Client Header Restrictions:** İstemciler tarafından gönderilen paketlerde `fr` (from) alanı **kesinlikle bulunmaz**. Bu alan sunucu tarafında doğrulanır ve yönlendirilen pakete enjekte edilir.
2. **Server Timestamp Authority:** Zaman damgası (`tm`) **kesinlikle ve yalnızca sunucu tarafından üretilir**. İstemciler tarafından gönderilen paketlerdeki zaman damgası bilgileri sunucu tarafından dikkate alınmaz veya geçersiz kılınarak sunucunun yerel saatiyle basılır.
3. **Status & Error Codes:** `ACK` ve `ERR` yanıt paketleri, istemcinin işlem sonucunu kesin olarak anlayabilmesi için **standartlaştırılmış durum/hata kodları** içermek zorundadır (Örn: `200 OK`, `404 ROOM_NOT_FOUND`, `401 WRONG_PASSWORD`, `409 USERNAME_EXISTS`, `400 INVALID_PACKET`).
4. **Payload Routing Scope:** `to` parametresi yalnızca `type: "MSG"` paketlerinde değerlendirilir; diğer tiplerde varsayılan alıcı `SRV` olarak kabul edilir.
5. **Join Request Formatting:** `JN` ve `JNMN` türündeki katılım isteklerinin `pl` (payload) alanı `<room_id>@<room_pass>` formatında olmalıdır.
6. **State Management:** İstemci kimliği ve aktif oda oturumu (session) bilgileri paketlerde taşınmaz; sunucu hafızasında tutulur.

---

## 6. Example Message Flow

### 6.1 Client Request
```json
{
  "msg-id": "msg-8f2a1c0d",
  "type": "MSG",
  "to": "RM",
  "pl": "Selam millet!",
  "v": 1.0
}

6.2 Server Broadcast (Routed to Room Members)
JSON

{
  "msg-id": "msg-8f2a1c0d",
  "type": "MSG",
  "to": "RM",
  "fr": "Alice",
  "pl": "Selam millet!",
  "tm": "2026-07-28 21:00:00",
  "v": 1.0
}

6.3 Server Error Response Example
JSON

{
  "msg-id": "msg-9x3b2a1e",
  "type": "ERR",
  "to": "SRV",
  "pl": "404 ROOM_NOT_FOUND",
  "tm": "2026-07-28 21:00:01",
  "v": 1.0
}