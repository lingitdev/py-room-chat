import socket
import threading
import json
import config
from protocol import send_packet
from sender import send_messages

def main():
    while True:
        config.client_nickname = input("Enter your nickname: ").strip()
        
        if not config.client_nickname:
            print("Nickname cannot be empty! Please enter a valid nickname.\n")
        elif "@" in config.client_nickname or " " in config.client_nickname:
            print("Nickname cannot contain spaces or '@' character!\n")
        else:
            break

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        client_socket.connect((config.SERVER_IP, config.SERVER_PORT))
    except Exception as e:
        print(f"Connection failed: {e}")
        return

    send_packet(client_socket, "JNMN", f"{config.client_nickname}", "SRV")
    buffer = ""
    while "\n" not in buffer:
        chunk = client_socket.recv(config.BUFFER_SIZE).decode('utf-8', errors='ignore')
        if not chunk:
            print("\r\033[K\nServer disconnected.")
            break
        buffer += chunk
                    
        if not buffer:
            break

    line, buffer = buffer.split("\n", 1)
    data = json.loads(line)

    is_connected_to_main = False
    if data['type'] == "ACK":
        is_connected_to_main = True
        
        while "\n" not in buffer:
            chunk = client_socket.recv(config.BUFFER_SIZE).decode("utf-8", errors="ignore")
            if not chunk:
                print("\r\033[K\nServer disconnected before room list.")
                client_socket.close()
                return
                
            buffer += chunk

        if "\n" in buffer:
            lst_line, buffer = buffer.split("\n", 1)
            lst_data = json.loads(lst_line)

            if lst_data.get("type") == "LST":
                if lst_data.get("pl"):
                    rooms = lst_data["pl"]
                    if isinstance(rooms, dict):
                        rooms = [rooms]

                    for r in rooms:
                        print(
                            f"ID: {r.get('id')} | "
                            f"Name: {r.get('name') or '-'} | "
                            f"Members: {r.get('member_count', 0)} | "
                            f"Password: {'Yes' if r.get('has_password') else 'No'}"
                        )
        
    is_connected_to_room = False
    while True:
            room_name = None
            desicion = input("Press C to create a new room || Press J to join a room that have created before: ").strip().lower()

            if desicion == 'c':
                room_name = input("Plase give a name to your room: ")
                room_pass = input("Plase give a password to your room (If you would like your room to be without a password, you can leave this blank.): ")
                if not room_name:
                    print("You can NOT leave your rooms name blank.")
                    continue

                send_packet(client_socket, "CRT", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV")

                while "\n" not in buffer:
                    chunk = client_socket.recv(config.BUFFER_SIZE).decode('utf-8', errors='ignore')
                    if not chunk:
                        print("Server disconnected during room creation.")
                        client_socket.close()
                        return
                    buffer += chunk

                line, buffer = buffer.split("\n", 1)
                data = json.loads(line)

                if data.get("type") == "ACK":
                    is_connected_to_room = True
                    break
                else:
                    print(f"Room creation failed: {data.get('pl')}")
                    continue

            elif desicion == "j":
                room_name = input("Plase enter the rooms name: ")
                room_pass = input("Please enter the room password (leave blank if the room has no password): ")

                if not room_name:
                    print("You can NOT leave your rooms name blank.")
                    continue

                while True:
                    send_packet(client_socket, "JN", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV")

                    while "\n" not in buffer:
                        chunk = client_socket.recv(config.BUFFER_SIZE).decode('utf-8', errors='ignore')
                        if not chunk:
                            print("Server disconnected during handshake.")
                            client_socket.close()
                            return
                        buffer += chunk

                    line, buffer = buffer.split("\n", 1)
                    data = json.loads(line)

                    if data.get("type") == "ACK":
                        is_connected_to_room = True
                        break

                    elif data.get("type") == "ERR":
                        error_code = str(data.get("pl", ""))
                        print(f"Server Error: {error_code}")

                        if "404" in error_code or "NOT_FOUND" in error_code:
                            decision = input(f"Room '{room_name}' not found. Would you like to create it? (y/n): ").strip().lower()
                            if decision == 'y':
                                send_packet(client_socket, "CRT", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV")

                                while "\n" not in buffer:
                                    chunk = client_socket.recv(config.BUFFER_SIZE).decode('utf-8', errors='ignore')
                                    if not chunk:
                                        print("Server disconnected during room creation.")
                                        client_socket.close()
                                        return
                                    buffer += chunk

                                line, buffer = buffer.split("\n", 1)
                                crt_data = json.loads(line)

                                if crt_data.get("type") == "ACK":
                                    is_connected_to_room = True
                                    break
                                else:
                                    print(f"Room creation failed: {crt_data.get('pl')}")
                                    client_socket.close()
                                    return
                            else:
                                send_packet(client_socket, "DISC", "", "SRV")
                                client_socket.close()
                                return

                        elif "401" in error_code or "402" in error_code or "WRONG_PASSWORD" in error_code:
                            pass_true = False
                            while not pass_true:
                                room_pass = input(f"Enter password for Room '{room_name}': ").strip()
                                if room_pass in ['/q', '/out']:
                                    client_socket.close()
                                    return

                                send_packet(client_socket, "JN", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV")

                                while "\n" not in buffer:
                                    chunk = client_socket.recv(config.BUFFER_SIZE).decode('utf-8', errors='ignore')
                                    if not chunk:
                                        print("Server disconnected during handshake.")
                                        client_socket.close()
                                        return
                                    buffer += chunk

                                line, buffer = buffer.split("\n", 1)
                                data = json.loads(line)

                                if data.get('type') == "ACK":
                                    pass_true = True
                                    is_connected_to_room = True
                                    break
                                else:
                                    err_retry = str(data.get("pl", ""))
                                    print(f"Server Error: {err_retry}")
                                    if not ("401" in err_retry or "402" in err_retry or "WRONG_PASSWORD" in err_retry):
                                        client_socket.close()
                                        return
                            if is_connected_to_room:
                                break
                        else:
                            client_socket.close()
                            return
                    else:
                        print(f"Unexpected response: {data}")
                        client_socket.close()
                        return

                if is_connected_to_room:
                    break

            else:
                print("Plase enter 'C' or 'J'.")

    if is_connected_to_room:
        print(f"--- Successfully joined room: {room_name} ---")
        input_thread = threading.Thread(target=send_messages, args=(client_socket,), daemon=True)
        input_thread.start()

    while True:
        try:
            while "\n" not in buffer:
                chunk = client_socket.recv(config.BUFFER_SIZE).decode('utf-8', errors='ignore')
                if not chunk:
                    print("\r\033[K\nServer disconnected.")
                    break
                buffer += chunk
                
            if not buffer:
                break

            line, buffer = buffer.split("\n", 1)
            message = json.loads(line)
        
            msg_type = message.get("type")
            if msg_type == "MSG":
                sender = message.get("fr", "Unknown")
                content = message.get("pl", "")
                print(f"\r\033[K{sender}: {content}\n{config.client_nickname}: ", end="", flush=True)
            elif msg_type == "SYS":
                print(f"\r\033[K[SYS] {message.get('pl')}\n{config.client_nickname}: ", end="", flush=True)
            elif msg_type == "DM":
                sender = message.get("fr", "Unknown")
                content = message.get("pl", "")
                print(f"\r\033[K[DM - {sender}]: {content}\n{config.client_nickname}: ", end="", flush=True)
            elif msg_type == "BCKROLE":
                content = message.get("pl", "")
                print(f"\r\033[K[SYSTEM] Your role is: {content}\n{config.client_nickname}: ", end="", flush=True)
            elif msg_type == "BCK_WAI":
                content = message.get("pl", "")
                role, name = [x.strip() for x in content.split("@")]
                print(f"\r\033[K[SYSTEM] Your name is: {name}\n{config.client_nickname}: ", end="", flush=True)
                print(f"\r\033[K[SYSTEM] Your role is: {role}\n{config.client_nickname}: ", end="", flush=True)
            elif msg_type == "BCK_WHE":
                content = message.get("pl", "")
                Rname, Rpass, Rid, Rmembers = [x.strip() for x in content.split("@")]
                print(f"\r\033[K[SYSTEM] Your rooms name is: {Rname}\n{config.client_nickname}: ", end="", flush=True)
                print(f"\r\033[K[SYSTEM] Your rooms pass is: {Rpass}\n{config.client_nickname}: ", end="", flush=True)
                print(f"\r\033[K[SYSTEM] Your rooms id is: {Rid}\n{config.client_nickname}: ", end="", flush=True)
                print(f"\r\033[K[SYSTEM] Your rooms members are: {Rmembers}\n{config.client_nickname}: ", end="", flush=True)

                    
        except Exception:
            print("\r\033[K\nConnection error occurred.")
            break

if __name__ == "__main__":
    main()