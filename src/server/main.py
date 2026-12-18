import socket
import json
import threading
<<<<<<< HEAD
from config import BUFFERSIZE, SERVER_PORT, lock, active_clients
from protocol import send_packet
from models import create_room, find_room, WrongPasswordError
=======
import models
import config
from config import BUFFERSIZE, SERVER_PORT, lock, active_clients
from protocol import send_packet
from models import create_room, find_room, WrongPasswordError
from  commands import admin_commands


# Hedef: 
main_lobby = models.Main({})

def find_client_by_connection(target_connection):
    for nickname, client_info in active_clients.items():
        if client_info["connection"] == target_connection:
            return nickname, client_info
    return None, None

>>>>>>> banned-users

def join_a_room(conn, room_information):
    try:
        nickname, room_id, room_pass = [x.strip() for x in room_information.split("@")]
    except ValueError:
        send_packet(conn, "ERR", "400 INVALID_PACKET", "SRV")
        return None, None

    if not nickname:
        send_packet(conn, "ERR", "400 INVALID_NICKNAME", "SRV")
        return None, None

    try:
        room = find_room(room_id, room_pass)

        if room is not None:
            with lock:
                if nickname in room.members:
                    send_packet(conn, "ERR", "409 NICKNAME_ALREADY_IN_USE", "SRV")
                    return None, None

            room.add_member(nickname, conn)
            send_packet(conn, "ACK", "200 OK", "SRV")
            return room, nickname
        else:
            send_packet(conn, "ERR", "404 ROOM_NOT_FOUND", "SRV")
            return None, None
        
    except WrongPasswordError:
        send_packet(conn, "ERR", "401 WRONG_PASSWORD", "SRV")
        return None, None

def client_handler(connection: socket.socket):
    nickname: str = None
    current_room: object = None
    buffer = ""
    while True:
        while "\n" not in buffer:
            try:
                chunk = connection.recv(BUFFERSIZE).decode("utf-8", errors="ignore")
            except (ConnectionResetError, OSError):
                if current_room and nickname:
                    current_room.remove_member(nickname, connection)
                with lock:
                    active_clients.pop(nickname, None)
                return

            if not chunk:
                if current_room is not None:
                    current_room.remove_member(nickname, connection)
                    return
                else:
                    print("Server disconnected during handshake.")
                    return
            buffer += chunk

        line, buffer = buffer.split("\n", 1)
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            send_packet(connection, "ERR", "400 INVALID_JSON", "SRV")
            continue

        if data.get('type') and data['type'] != "":
<<<<<<< HEAD
=======
            if data['type'] == "JNMN":
                if data.get('pl') and data['pl'] != "":
                    nickname = data['pl'].strip()

                    if nickname:
                        with lock:
                            active_clients[nickname] = {
                                "connection": connection,
                                "room": None,
                            }

                        main_lobby.add_member(nickname, connection)
                        send_packet(connection, "LST", main_lobby.get_rooms_info(), "SRV")

>>>>>>> banned-users
            if data['type'] == "JN":
                if data.get('pl') and data['pl'] != "":
                    current_room, nickname = join_a_room(connection, data['pl'])
                    if nickname:
                        with lock:
<<<<<<< HEAD
                            active_clients[nickname] = connection
=======
                            active_clients[nickname] = {"connection": connection, "room": current_room, "role": "USER"} 
>>>>>>> banned-users

            elif data['type'] == "DISC":
                if current_room and nickname:
                    current_room.remove_member(nickname, connection)
<<<<<<< HEAD
=======
                    del active_clients[nickname]
>>>>>>> banned-users

                connection.close()

                with lock:
                    active_clients.pop(nickname, None)
                break
                    
            elif data['type'] == "MSG":
                if current_room and nickname:
                    if not data["pl"].strip():
                        send_packet(connection, "ERR", "400 EMPTY_MESSAGE", "SRV")
                        continue
<<<<<<< HEAD
=======
                    
                    if data["pl"].startswith("/"):
                        message_user_nickname, message_user_info = find_client_by_connection(connection)
                        if message_user_info:
                            success, reason = admin_commands(data['pl'], message_user_info)
                            if not success:
                                send_packet(connection, "ERR", f"403 {reason}", "SRV")
                            continue 
>>>>>>> banned-users

                    current_room.broadcast(nickname, connection, data["pl"])
                else:
                    send_packet(connection, "ERR", "400 NOT_IN_A_ROOM", "SRV")

            elif data['type'] == "QT":
                if current_room and nickname:
                    current_room.remove_member(nickname, connection)
                    current_room = None
                    send_packet(connection, "ACK", "200 LEFT_ROOM", "SRV")
                    with lock:
                        if nickname in active_clients:
                            del active_clients[nickname] 
                else:
                    send_packet(connection, "ERR", "400 NOT_IN_A_ROOM", "SRV")

            elif data['type'] == "PING":
                send_packet(connection, "PONG", "PONG", "SRV")

            elif data['type'] == "CRT":
                try:
                    nickname, room_id, room_pass = [x.strip() for x in data['pl'].split("@")]
                except ValueError:
                    send_packet(connection, "ERR", "400 INVALID_PACKET", "SRV")
                    continue

                new_room = create_room(room_id, nickname, room_pass, {})
<<<<<<< HEAD
                new_room.add_member(nickname, connection)
                current_room = new_room
                send_packet(connection, "ACK", "200 CREATE_ROOM", "SRV")
                with lock:
                    active_clients[nickname] = connection
=======
                new_room.add_member(nickname, connection, "ADMIN")
                current_room = new_room
                send_packet(connection, "ACK", "200 CREATE_ROOM", "SRV")
                with lock:
                    active_clients[nickname] = {"connection": connection, "room": current_room, "role": "ADMIN"} 

            elif data['type'] == "GETROLE":
                niname = data.get('pl')
                if niname:
                    user_info = active_clients.get(niname)
                    if user_info and "role" in user_info:
                        send_packet(connection, "BCKROLE", payload=user_info["role"])
                        continue
                    else:
                        send_packet(connection, "ERR", "404 USER_NOT_FOUND", "SRV")
                        continue
                else:
                    send_packet(connection, "ERR", "001 INVALID_PL", "SRV")

            elif data['type'] == "WAI":
                niname = data.get('pl')
                if niname:
                    user_info = active_clients.get(niname)
                    if user_info and "role" in user_info:
                        pl = f"{user_info['role']}@{niname}"
                        send_packet(connection, "BCK_WAI", payload=pl)
                        continue
                    else:
                        send_packet(connection, "ERR", "404 USER_NOT_FOUND", "SRV")
                        continue
                else:
                    send_packet(connection, "ERR", "001 INVALID_PL", "SRV")

            elif data['type'] == "WHE":
                niname = data.get('pl')
                if niname:
                    user_info = active_clients.get(niname)
                    if user_info and "role" in user_info:
                        usr_room = user_info.get("room")
                        if usr_room:
                            members_str = ",".join(usr_room.members.keys()) if isinstance(usr_room.members, dict) else str(usr_room.members)
                            pl = f"{usr_room.name}@{usr_room.id}@{usr_room.password}@{members_str}"
                            send_packet(connection, "BCK_WHE", payload=pl)
                        else:
                            send_packet(connection, "ERR", "404 ROOM_NOT_FOUND", "SRV")
                        continue
                    else:
                        send_packet(connection, "ERR", "404 USER_NOT_FOUND", "SRV")
                        continue
                else:
                    send_packet(connection, "ERR", "001 INVALID_PL", "SRV")
                    continue
>>>>>>> banned-users

            elif data['type'] == "DM":
                target_nickname = data.get('to')
                
                if not nickname:
                    send_packet(connection, "ERR", "400 NOT_LOGGED_IN", "SRV")
                    continue

                if not data["pl"].strip():
                    send_packet(connection, "ERR", "400 EMPTY_MESSAGE", "SRV")
                    continue

                with lock:
                    target_conn = active_clients.get(target_nickname)

                    if target_conn:
                        send_packet(target_conn, "DM", data["pl"], to=target_nickname, fr=nickname)
                        send_packet(connection, "ACK", "200 DM_SENT", "SRV")
<<<<<<< HEAD

                    else:
                        send_packet(connection, "ERR", "404 USER_NOT_FOUND", "SRV")

def main():
    create_room("MAIN", "", "", {})
=======
                        continue

                    else:
                        send_packet(connection, "ERR", "404 USER_NOT_FOUND", "SRV")
                        continue

def main():
    create_room("MAIN", "", "", {})
    create_room("R1", "BESTROOMEVERCREATED", "121", {'Ali', 'Veli'})
>>>>>>> banned-users

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(('0.0.0.0', SERVER_PORT))
    server_socket.listen()

    print("Server Started")
    print("Listening for incoming connections...")

    while True:
        connection, addr = server_socket.accept()
        handler_thread = threading.Thread(target=client_handler, args=(connection,))
        handler_thread.daemon = True
        handler_thread.start()

if __name__ == "__main__":
<<<<<<< HEAD
    main()
=======
    main()
>>>>>>> banned-users
