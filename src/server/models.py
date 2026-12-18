import random
from datetime import datetime
from config import lock, rooms
from protocol import send_packet
<<<<<<< HEAD
=======
from commands import get_user_by_name
import config
>>>>>>> banned-users

class WrongPasswordError(Exception):
    pass

class Room:
    def __init__(self, room_id: str, name: str, password: str, members: dict):
        self.name = name
        self.password = password
        self.id = room_id
        self.members = members
<<<<<<< HEAD

    def add_member(self, nickname: str, conn=None):
        with lock:
            self.members[nickname] = conn
        self.broadcast("SYSTEM", conn, f"{nickname} joined.")

    def remove_member(self, nickname: str, conn=None):
        with lock:
            if nickname in self.members:
                del self.members[nickname]
=======
        self.banned_users = {}

    def add_member(self, nickname: str, conn=None, role="USER"):
        if nickname in self.banned_users:
            send_packet(conn, "SYS", f"You banned from {self.id}. You can not join again.", "RM", "SRV")
            return

        if nickname in self.members:
            send_packet(conn, "SYS", "This nickname is already in the room.", "RM", "SRV")
            return

        with lock:
            member_entry = {"connection": conn, "role": role, "room": self}
            self.members[nickname] = member_entry

            client_entry = config.active_clients.get(nickname)
            if isinstance(client_entry, dict):
                client_entry["connection"] = conn
                client_entry["role"] = role
                client_entry["room"] = self

        self.broadcast("SYSTEM", conn, f"{nickname} joined.")

    def remove_member(self, nickname: str, conn=None):
        new_adm = None

        with lock:
            if nickname in self.members:
                adm = self.members[nickname].get('role') == "ADMIN"

                if adm:
                    for name, info in self.members.items():
                        if name != nickname and info.get('role') == "MOD":
                            new_adm = name
                            break

                    if not new_adm:
                        for name, info in self.members.items():
                            if name != nickname and info.get('role') == "USER":
                                new_adm = name
                                break

                    if new_adm:
                        self.members[new_adm]['role'] = "ADMIN"
                        new_adm_client = config.active_clients.get(new_adm)
                        if isinstance(new_adm_client, dict):
                            new_adm_client['role'] = "ADMIN"

                del self.members[nickname]

            client_entry = config.active_clients.get(nickname)
            if isinstance(client_entry, dict) and client_entry.get("room") is self:
                client_entry["room"] = None

        if new_adm:
            self.broadcast("SYSTEM", None, f"{new_adm} is the new ADMIN.")

>>>>>>> banned-users
        self.broadcast("SYSTEM", conn, f"{nickname} left.")

    def broadcast(self, sender, sender_conn, message):
        with lock:
<<<<<<< HEAD
            member_list = list(self.members.values())
=======
            members_snapshot = list(self.members.values())
>>>>>>> banned-users

        date_and_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(f"logs/room_{self.id}.txt", "a", encoding="utf-8") as f:
            f.write(f"[{date_and_time}] {sender}: {message}\n")

<<<<<<< HEAD
        for conn in member_list:
            if conn != sender_conn:
                try:
                    send_packet(conn, "MSG", payload=message, to="RM", fr=sender)
=======
        for member in members_snapshot:
            conn = member["connection"] if isinstance(member, dict) else (member[0] if isinstance(member, tuple) else member)
            if conn != sender_conn:
                try:
                    send_packet(conn, "MSG", message, "RM", sender)
>>>>>>> banned-users
                except Exception:
                    pass

def find_room(room_id: str, room_pass: str):
    with lock:
        for room in rooms:
            if room.id == room_id and room.password == room_pass:
                return room
            elif room.id == room_id and room.password != room_pass:
                raise WrongPasswordError()
    return None

def create_room(room_id: str, room_name: str, room_pass: str, room_members: dict):
    if room_id == "":
        room_id = str(random.randint(100001, 999999))
    new_room = Room(f"{room_id}", f"{room_name}", f"{room_pass}", room_members)
    with lock:
        rooms.append(new_room)
    return new_room
<<<<<<< HEAD
=======


class Main:
    def __init__(self, members: dict | None = None):
        self.members = members if members is not None else {}

    def get_rooms_info(self) -> list[dict]:
        result = []
        with lock:
            for room in config.rooms:
                has_password = bool(room.password and room.password.strip())
                result.append({
                    "id": room.id,
                    "name": room.name,
                    "member_count": len(room.members),
                    "has_password": has_password,
                })
        return result

    def add_member(self, nickname: str, conn=None):
        if nickname in self.members:
            if conn:
                send_packet(conn, "SYS", "Already in Main.", "MAIN", "SRV")
            return

        with lock:
            self.members[nickname] = {"connection": conn, "room": None}

            client_entry = config.active_clients.get(nickname)
            if isinstance(client_entry, dict):
                client_entry["connection"] = conn
                client_entry["room"] = None

        if conn:
            send_packet(conn, "ACK", "200 ACK", "MAIN", "SRV")

    def remove_member(self, nickname: str, conn=None):
        if nickname not in self.members:
            print(f"There is no {nickname} in main")
            return
        
        with lock:
            del self.members[nickname]

    
>>>>>>> banned-users
