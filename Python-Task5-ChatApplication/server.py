"""
Chat Server - Advanced Tier
Oasis Infobyte Internship - Python Programming Track

- Accepts multiple clients (one thread per client)
- Registration and login (passwords stored as salted PBKDF2 hashes in SQLite)
- Multiple chat rooms
- Message history stored in SQLite and sent when a user joins a room
- Join / leave notifications
Protocol: one JSON object per line over TCP.
"""

import hashlib
import json
import os
import socket
import sqlite3
import threading
from datetime import datetime

HOST = "127.0.0.1"
PORT = 5555
DB_FILE = "chat.db"
HISTORY_LIMIT = 50

db_lock = threading.Lock()
clients = {}            # socket -> {"user": str, "room": str}
clients_lock = threading.Lock()


# ---------------------------------------------------------------
# Database
# ---------------------------------------------------------------
def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room TEXT NOT NULL,
            username TEXT NOT NULL,
            text TEXT NOT NULL,
            sent_at TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS rooms (
            name TEXT PRIMARY KEY)""")
        conn.execute("INSERT OR IGNORE INTO rooms (name) VALUES ('general')")


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                               bytes.fromhex(salt), 120_000).hex()


def register_user(username, password):
    if not (3 <= len(username) <= 20) or not username.replace("_", "").isalnum():
        return False, "Username: 3-20 letters, numbers or underscore."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    salt = os.urandom(16).hex()
    try:
        with db_lock, sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT INTO users VALUES (?, ?, ?)",
                         (username, salt, hash_password(password, salt)))
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    return True, "Account created. You can log in now."


def check_login(username, password):
    with db_lock, sqlite3.connect(DB_FILE) as conn:
        row = conn.execute("SELECT salt, password_hash FROM users "
                           "WHERE username = ?", (username,)).fetchone()
    if not row:
        return False
    return hash_password(password, row[0]) == row[1]


def list_rooms():
    with db_lock, sqlite3.connect(DB_FILE) as conn:
        return [r[0] for r in conn.execute("SELECT name FROM rooms ORDER BY name")]


def create_room(name):
    if not (2 <= len(name) <= 20) or not name.replace("_", "").replace("-", "").isalnum():
        return False
    with db_lock, sqlite3.connect(DB_FILE) as conn:
        conn.execute("INSERT OR IGNORE INTO rooms (name) VALUES (?)", (name,))
    return True


def save_message(room, username, text):
    sent_at = datetime.now().strftime("%H:%M")
    with db_lock, sqlite3.connect(DB_FILE) as conn:
        conn.execute("INSERT INTO messages (room, username, text, sent_at) "
                     "VALUES (?, ?, ?, ?)", (room, username, text, sent_at))
    return sent_at


def load_history(room):
    with db_lock, sqlite3.connect(DB_FILE) as conn:
        rows = conn.execute("SELECT sent_at, username, text FROM messages "
                            "WHERE room = ? ORDER BY id DESC LIMIT ?",
                            (room, HISTORY_LIMIT)).fetchall()
    return list(reversed(rows))


# ---------------------------------------------------------------
# Networking helpers
# ---------------------------------------------------------------
def send(sock, payload):
    try:
        sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
    except OSError:
        pass


def broadcast(room, payload, skip=None):
    with clients_lock:
        targets = [s for s, info in clients.items()
                   if info["room"] == room and s is not skip]
    for s in targets:
        send(s, payload)


def room_users(room):
    with clients_lock:
        return sorted(info["user"] for info in clients.values()
                      if info["room"] == room)


def system_message(room, text, skip=None):
    broadcast(room, {"type": "system", "text": text,
                     "time": datetime.now().strftime("%H:%M")}, skip)


def send_users(room):
    broadcast(room, {"type": "users", "room": room, "users": room_users(room)})


def join_room(sock, room):
    """Move a client into a room and send history."""
    with clients_lock:
        info = clients[sock]
        old_room = info["room"]
        user = info["user"]
        info["room"] = room
    if old_room and old_room != room:
        system_message(old_room, f"{user} left the room.")
        send_users(old_room)
    send(sock, {"type": "joined", "room": room, "rooms": list_rooms(),
                "history": load_history(room)})
    system_message(room, f"{user} joined the room.", skip=sock)
    send_users(room)


# ---------------------------------------------------------------
# Client handler
# ---------------------------------------------------------------
def handle_client(sock):
    buffer = ""
    user = None
    try:
        while True:
            data = sock.recv(4096)
            if not data:
                break
            buffer += data.decode("utf-8", errors="replace")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                user = process(sock, msg, user)
    except OSError:
        pass
    finally:
        with clients_lock:
            info = clients.pop(sock, None)
        if info and info["room"]:
            system_message(info["room"], f"{info['user']} disconnected.")
            send_users(info["room"])
        try:
            sock.close()
        except OSError:
            pass


def process(sock, msg, user):
    kind = msg.get("type")

    if kind == "register":
        ok, text = register_user(str(msg.get("username", "")).strip(),
                                 str(msg.get("password", "")))
        send(sock, {"type": "auth", "ok": ok, "text": text, "action": "register"})
        return user

    if kind == "login":
        name = str(msg.get("username", "")).strip()
        if not check_login(name, str(msg.get("password", ""))):
            send(sock, {"type": "auth", "ok": False, "action": "login",
                        "text": "Wrong username or password."})
            return user
        with clients_lock:
            if any(i["user"] == name for i in clients.values()):
                send(sock, {"type": "auth", "ok": False, "action": "login",
                            "text": "This user is already logged in."})
                return user
            clients[sock] = {"user": name, "room": None}
        send(sock, {"type": "auth", "ok": True, "action": "login",
                    "text": "Welcome!", "username": name})
        join_room(sock, "general")
        return name

    if sock not in clients:          # everything below needs a login
        return user

    if kind == "message":
        text = str(msg.get("text", "")).strip()[:500]
        if not text:
            return user
        room = clients[sock]["room"]
        sent_at = save_message(room, user, text)
        broadcast(room, {"type": "message", "time": sent_at,
                         "user": user, "text": text, "room": room})

    elif kind == "join":
        room = str(msg.get("room", "")).strip()
        if room in list_rooms():
            join_room(sock, room)

    elif kind == "create":
        room = str(msg.get("room", "")).strip().lower()
        if create_room(room):
            join_room(sock, room)
        else:
            send(sock, {"type": "error",
                        "text": "Room name: 2-20 letters, numbers, - or _."})

    return user


def main():
    init_db()
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    server.settimeout(1.0)   # wake up every second so Ctrl+C works on Windows
    print(f"Chat server running on {HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        while True:
            try:
                sock, addr = server.accept()
            except socket.timeout:
                continue
            print(f"Connection from {addr}")
            threading.Thread(target=handle_client, args=(sock,),
                             daemon=True).start()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.close()


if __name__ == "__main__":
    main()