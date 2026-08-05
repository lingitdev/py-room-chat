from config import BUFFERSIZE, SERVER_PORT, active_clients, lock
from protocol import send_packet


def get_user_by_name(username: str):
    if not username or not isinstance(username, str):
        return None

    targ_usr = active_clients.get(username)

    if not targ_usr:
        print("USER_NOT_FOUND")
        return None

    return targ_usr


def admin_commands(input_text: str, commander_user: dict):
    if not input_text.startswith("/"):
        return False, "NOT_A_COMMAND"

    if commander_user.get("role", "USER") == "USER":
        return False, "PERMISSION_DENIED"

    parts = input_text.split(" ", 2)
    command = parts[0][1:]
    
    if not command:
        return False, "INVALID_COMMAND"

    target_user_name = parts[1] if len(parts) > 1 else ""
    if not target_user_name.strip():
        return False, "EMPTY_TARGET"

    target_user_inf = get_user_by_name(target_user_name)
    if not target_user_inf:
        return False, "USER_NOT_FOUND"

    if command == "kick":
        room = commander_user["room"]
        with lock:
            if target_user_name in room.members:
                room.remove_member(target_user_name, target_user_inf["connection"])
                print("SUCCESS_REAL")

                send_packet(
                    commander_user["connection"],
                    "SYS",
                    f"{target_user_name} odadan atıldı.",
                    "SRV",
                )
                return True, "KICK_SUCCESS"
            else:
                send_packet(
                    commander_user["connection"],
                    "SYS",
                    f"{target_user_name} odada bulunamadı.",
                    "SRV",
                )
                return False, "USER_NOT_IN_ROOM"

    return False, "COMMAND_NOT_FOUND"