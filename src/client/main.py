import socket
import threading
import json
import config
from protocol import send_packet
from sender import send_messages

initial_rooms = None

def recv_line(client_socket: socket.socket, buffer: str):
    while "\n" not in buffer:
        chunk = client_socket.recv(config.BUFFER_SIZE).decode("utf-8", errors="ignore")
        if not chunk:
            return None, buffer
        buffer += chunk
    line, buffer = buffer.split("\n", 1)
    return line, buffer


def print_rooms(rooms_payload):
    if not rooms_payload:
        return
    rooms = rooms_payload
    if isinstance(rooms, dict):
        rooms = [rooms]
    for r in rooms:
        print(
            f"ID: {r.get('id')} | "
            f"Name: {r.get('name') or '-'} | "
            f"Members: {r.get('member_count', 0)} | "
            f"Password: {'Yes' if r.get('has_password') else 'No'}"
        )


def enter_room_flow(client_socket: socket.socket, buffer: str, rooms_payload=None):
    if rooms_payload:
        print_rooms(rooms_payload)
    else:
        print("007")
        
    while True:
        room_name = None
        decision = input(
            "Press C to create a new room || Press J to join a room that have created before: "
        ).strip().lower()

        if decision == "c":
            room_name = input("Please give a name to your room: ")
            room_pass = input(
                "Please give a password to your room (If you would like your room to be without a password, you can leave this blank.): "
            )
            if not room_name:
                print("You can NOT leave your rooms name blank.")
                continue

            send_packet(client_socket, "CRT", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV")

            line, buffer = recv_line(client_socket, buffer)
            if line is None:
                print("Server disconnected during room creation.")
                return None, buffer

            data = json.loads(line)
            if data.get("type") == "ACK":
                return room_name, buffer
            else:
                print(f"Room creation failed: {data.get('pl')}")
                continue

        elif decision == "j":
            room_name = input("Please enter the rooms id: ")
            room_pass = input(
                "Please enter the room password (leave blank if the room has no password): "
            )

            if not room_name:
                print("You can NOT leave your rooms name blank.")
                continue

            while True:
                send_packet(client_socket, "JN", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV")

                line, buffer = recv_line(client_socket, buffer)
                if line is None:
                    print("Server disconnected during handshake.")
                    return None, buffer

                data = json.loads(line)

                if data.get("type") == "ACK":
                    return room_name, buffer

                elif data.get("type") == "ERR":
                    error_code = str(data.get("pl", ""))
                    print(f"Server Error: {error_code}")

                    if "404" in error_code or "NOT_FOUND" in error_code:
                        create_decision = input(
                            f"Room '{room_name}' not found. Would you like to create it? (y/n): "
                        ).strip().lower()
                        if create_decision == "y":
                            send_packet(
                                client_socket, "CRT", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV"
                            )

                            line, buffer = recv_line(client_socket, buffer)
                            if line is None:
                                print("Server disconnected during room creation.")
                                return None, buffer

                            crt_data = json.loads(line)
                            if crt_data.get("type") == "ACK":
                                return room_name, buffer
                            else:
                                print(f"Room creation failed: {crt_data.get('pl')}")
                                return None, buffer
                        else:
                            send_packet(client_socket, "DISC", "", "SRV")
                            return None, buffer

                    elif "401" in error_code or "402" in error_code or "WRONG_PASSWORD" in error_code:
                        while True:
                            room_pass = input(f"Enter password for Room '{room_name}': ").strip()
                            if room_pass in ["/q", "/out"]:
                                return None, buffer

                            send_packet(
                                client_socket, "JN", f"{config.client_nickname}@{room_name}@{room_pass}", "SRV"
                            )

                            line, buffer = recv_line(client_socket, buffer)
                            if line is None:
                                print("Server disconnected during handshake.")
                                return None, buffer

                            data = json.loads(line)
                            if data.get("type") == "ACK":
                                return room_name, buffer
                            else:
                                err_retry = str(data.get("pl", ""))
                                print(f"Server Error: {err_retry}")
                                if not ("401" in err_retry or "402" in err_retry or "WRONG_PASSWORD" in err_retry):
                                    return None, buffer
                    else:
                        return None, buffer
                else:
                    print(f"Unexpected response: {data}")
                    return None, buffer

        else:
            print("Please enter 'C' or 'J'.")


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

    line, buffer = recv_line(client_socket, buffer)
    if line is None:
        print("\r\033[K\nServer disconnected.")
        client_socket.close()
        return

    data = json.loads(line)
    initial_rooms = None

    if data.get("type") == "ACK":
        lst_line, buffer = recv_line(client_socket, buffer)
        if lst_line is None:
            print("\r\033[K\nServer disconnected before room list.")
            client_socket.close()
            return

        lst_data = json.loads(lst_line)
        if lst_data.get("type") == "LST" and lst_data.get("pl"):
            initial_rooms = lst_data["pl"]

    while True:
        room_name, buffer = enter_room_flow(client_socket, buffer, rooms_payload=initial_rooms)
        initial_rooms = None  

        if not room_name:
            client_socket.close()
            return

        print(f"\n--- Successfully joined room: {room_name} ---")
        input_thread = threading.Thread(target=send_messages, args=(client_socket,), daemon=True)
        input_thread.start()

        left_room = False
        disconnected = False

        while True:
            try:
                line, buffer = recv_line(client_socket, buffer)
                if line is None:
                    print("\r\033[K\nServer disconnected.")
                    disconnected = True
                    break

                message = json.loads(line)
                msg_type = message.get("type")
                payload_str = str(message.get("pl", ""))

                if msg_type == "LEFT":
                    print("\r\033[K[SYSTEM] You left the room.\n", end="", flush=True)
                    initial_rooms = message["pl"]
                    left_room = True
                    break

                if msg_type == "LST" and message.get("pl"):
                    print("\r\033[K", end="", flush=True)
                    print_rooms(message["pl"])
                    continue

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
                    rname, rid, rpass, rmembers = [x.strip() for x in content.split("@")]
                    print(f"\r\033[K[SYSTEM] Your rooms name is: {rname}\n{config.client_nickname}: ", end="", flush=True)
                    print(f"\r\033[K[SYSTEM] Your rooms pass is: {rpass}\n{config.client_nickname}: ", end="", flush=True)
                    print(f"\r\033[K[SYSTEM] Your rooms id is: {rid}\n{config.client_nickname}: ", end="", flush=True)
                    print(f"\r\033[K[SYSTEM] Your rooms members are: {rmembers}\n{config.client_nickname}: ", end="", flush=True)

            except Exception:
                print("\r\033[K\nConnection error occurred.")
                disconnected = True
                break

        if disconnected or not left_room:
            client_socket.close()
            return


if __name__ == "__main__":
    main()