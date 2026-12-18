from config import BUFFERSIZE, SERVER_PORT, lock
import config
from protocol import send_packet


def get_user_by_name(username: str):
    if not username or not isinstance(username, str):
        return None

    targ_usr = config.active_clients.get(username)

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

    target_user_name = parts[1] if len(parts) > 1 else ""
    if not target_user_name.strip():
        return False, "EMPTY_TARGET"

    reason = parts[2].strip() if len(parts) > 2 else "No reason provided"

    room = commander_user.get("room")
    if not room:
        return False, "NOT_IN_A_ROOM"

    target_in_room = room.members.get(target_user_name)
    if not target_in_room:
        return False, "USER_NOT_IN_ROOM"

    commander_name = commander_user.get("nickname")
    if target_user_name == commander_name:
        return False, "CANNOT_TARGET_SELF"

    if command == "kick":
        if target_in_room['role'] == "ADMIN":
            return False, "CANNOT_KICK_ADMIN"

        send_packet(commander_user["connection"], "SYS", f"{target_user_name} kicked.", "RM", "SRV")
        room.remove_member(target_user_name, target_in_room["connection"])
        return True, "KICK_SUCCESS"

    elif command == "ban":
        if target_in_room['role'] == "ADMIN":
            return False, "CANNOT_BAN_ADMIN"

        room.banned_users[target_user_name] = target_in_room['connection']
        room.remove_member(target_user_name, target_in_room["connection"])
        return True, "BAN_SUCCESS"

    elif command == "ch-role":
        if commander_user.get("role") == "ADMIN":
            target_role = reason.upper()
            target_global = config.active_clients.get(target_user_name)

            if target_role == "ADMIN":
                with lock:
                    commander_user["role"] = "USER"
                    if commander_name and commander_name in room.members and isinstance(room.members[commander_name], dict):
                        room.members[commander_name]["role"] = "USER"

                    target_in_room["role"] = "ADMIN"
                    if target_global and isinstance(target_global, dict):
                        target_global["role"] = "ADMIN"

                send_packet(target_in_room["connection"], "SYS", "Your role has been updated to ADMIN.", "RM", "SRV")
                send_packet(commander_user["connection"], "SYS", f"You transferred ADMIN to {target_user_name} and are now USER.", "RM", "SRV")
                return True, "CHANGE_SUCCESS"

            elif target_role == "MOD":
                with lock:
                    target_in_room["role"] = "MOD"
                    if target_global and isinstance(target_global, dict):
                        target_global["role"] = "MOD"

                send_packet(target_in_room["connection"], "SYS", "Your role has been updated to MOD.", "RM", "SRV")
                send_packet(commander_user["connection"], "SYS", f"{target_user_name} is now MOD.", "RM", "SRV")
                return True, "CHANGE_SUCCESS"

            elif target_role == "USER" or target_role == "USR":
                with lock:
                    target_in_room["role"] = "USR"
                    if target_global and isinstance(target_global, dict):
                        target_global["role"] = "USR"
            
                send_packet(target_in_room["connection"], "SYS", "Your role has been updated to USER.", "RM", "SRV")
                send_packet(commander_user["connection"], "SYS", f"{target_user_name} is now USER.", "RM", "SRV")
                return True, "CHANGE_SUCCESS"

            else:
                return False, "WRONG_ROLE"
    else:
        return False, "PERMISSION_DENIED"