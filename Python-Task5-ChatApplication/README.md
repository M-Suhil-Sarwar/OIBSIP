# Chat Application (Advanced Tier)

**Oasis Infobyte Internship - Python Programming Track**

**Task 5: Chat Application**

**Intern:** Merajuddin Suhil Sarwar

## Description

A real-time multi-user chat application built with Python sockets, threading, tkinter and SQLite. A central server handles many clients at once; each client has a graphical chat window.

## Features

- TCP server with one thread per client (localhost)
- GUI client built with tkinter
- User registration and login (username + password, stored in SQLite)
- Multiple chat rooms: create or join named rooms
- Message history: previous messages of a room are loaded when a user joins
- Timestamp on every message, for example `[14:35] ali: Hello`
- Join, leave and disconnect notifications
- List of users online in the current room
- Notification for new messages when the window is not focused (title counter and sound)
- Emoji shortcodes (for example `:smile:` becomes an emoji)

## Technologies Used

- Python 3.13
- socket, threading, sqlite3, hashlib, json, tkinter (standard library only)

## How to Run

1. Open the project folder:

   ```
   cd Python-Task5-ChatApplication
   ```

2. (Optional) create and activate a virtual environment:

   ```
   py -3.13 -m venv venv
   venv\Scripts\activate
   ```

3. Start the server in one terminal:

   ```
   python server.py
   ```

4. Start a client in another terminal (open more terminals for more users):

   ```
   python client.py
   ```

5. Register a new account, log in, and start chatting.

## Emoji Shortcodes

`:smile:` `:laugh:` `:heart:` `:thumbsup:` `:fire:` `:cry:` `:wink:` `:cool:` `:party:` `:clap:` `:think:` `:star:`

## Data Storage and Security Transparency

**How data is stored**

- All data is stored locally on the server machine in the SQLite file `chat.db`.
- Passwords are never stored in plain text. Each password is hashed with PBKDF2-HMAC-SHA256 (120,000 iterations) and a random salt.
- Chat messages are stored in plain text in the `messages` table (room, username, text, time) so that history can be shown. Anyone with access to `chat.db` can read them.
- `chat.db` is excluded from GitHub by `.gitignore`.

**What is NOT encrypted**

- Network traffic between client and server is **not encrypted** (plain TCP, no TLS). Usernames, passwords and messages are sent as readable JSON. This project is designed for localhost and learning only.
- Messages are **not end-to-end encrypted**; the server can read every message.
- Do not use real passwords or sensitive information in this app.

**Possible improvements:** TLS with the `ssl` module, end-to-end encryption, rate limiting.

## Screenshots

![Chat window](screenshots/chat.png)