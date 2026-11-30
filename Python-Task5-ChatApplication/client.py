"""
Chat Client - Advanced Tier
Oasis Infobyte Internship - Python Programming Track

- tkinter GUI: login / register screen and chat screen
- Multiple rooms, message history, timestamps
- Notification (window flash + title) for new messages when not focused
- Emoji shortcodes (:smile: -> emoji)
"""

import json
import queue
import socket
import threading
import tkinter as tk
from tkinter import messagebox

HOST = "127.0.0.1"
PORT = 5555

# ===============  COLOUR PALETTE  ===============
BG = "#0b1020"
CARD = "#121a30"
BORDER = "#222e50"
FIELD = "#0b1226"
TEXT = "#eef2ff"
MUTED = "#7f8bb0"
PRIMARY = "#7c5cff"
PRIMARY_HOVER = "#947aff"
SECOND = "#1b2543"
AQUA = "#22e4d0"
PINK = "#ff7ad9"
ERROR = "#ff5c7a"
FONT = "Segoe UI"
# ================================================

EMOJI = {
    ":smile:": "\U0001F604", ":laugh:": "\U0001F602", ":heart:": "\u2764\ufe0f",
    ":thumbsup:": "\U0001F44D", ":fire:": "\U0001F525", ":cry:": "\U0001F622",
    ":wink:": "\U0001F609", ":cool:": "\U0001F60E", ":party:": "\U0001F389",
    ":clap:": "\U0001F44F", ":think:": "\U0001F914", ":star:": "\u2B50",
}


def emojify(text):
    for code, char in EMOJI.items():
        text = text.replace(code, char)
    return text


def flat_button(parent, text, command, bg=PRIMARY, hover=PRIMARY_HOVER, **kw):
    btn = tk.Button(parent, text=text, command=command, bg=bg, fg="white",
                    activebackground=hover, activeforeground="white",
                    relief="flat", bd=0, cursor="hand2",
                    font=(FONT, 10, "bold"), padx=14, pady=7, **kw)
    btn.bind("<Enter>", lambda e: btn.config(bg=hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn


def entry(parent, show=None, width=30):
    return tk.Entry(parent, font=(FONT, 12), bg=FIELD, fg=TEXT,
                    insertbackground=TEXT, relief="flat", width=width,
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=PRIMARY, show=show)


class ChatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Chat Application")
        self.geometry("700x560+20+40")
        self.configure(bg=BG)
        self.minsize(620, 480)

        self.sock = None
        self.inbox = queue.Queue()
        self.username = None
        self.room = "general"
        self.unread = 0

        self.bind("<FocusIn>", self._on_focus)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.login_frame = None
        self.chat_frame = None
        self._connect()
        self._show_login()
        self.after(100, self._poll)

    # ---------------- networking ----------------
    def _connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(4)
            self.sock.connect((HOST, PORT))
            self.sock.settimeout(None)
            threading.Thread(target=self._reader, daemon=True).start()
        except OSError:
            self.sock = None
            messagebox.showerror(
                "Connection failed",
                "Could not connect to the server.\n"
                "Start server.py first, then open this client.")

    def _reader(self):
        buffer = ""
        while True:
            try:
                data = self.sock.recv(4096)
            except OSError:
                break
            if not data:
                break
            buffer += data.decode("utf-8", errors="replace")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                try:
                    self.inbox.put(json.loads(line))
                except ValueError:
                    pass
        self.inbox.put({"type": "closed"})

    def _send(self, payload):
        if not self.sock:
            messagebox.showerror("Not connected", "The server is not running.")
            return
        try:
            self.sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        except OSError:
            messagebox.showerror("Connection lost", "The server closed the connection.")

    def _poll(self):
        while not self.inbox.empty():
            self._handle(self.inbox.get())
        self.after(100, self._poll)

    # ---------------- login screen ----------------
    def _show_login(self):
        if self.chat_frame:
            self.chat_frame.destroy()
            self.chat_frame = None
        f = tk.Frame(self, bg=BG)
        f.pack(expand=True)
        self.login_frame = f

        tk.Label(f, text="Chat", bg=BG, fg=TEXT,
                 font=(FONT, 34, "bold")).pack()
        tk.Label(f, text="Sign in or create an account", bg=BG, fg=MUTED,
                 font=(FONT, 11)).pack(pady=(0, 16))

        box = tk.Frame(f, bg=CARD, highlightbackground=BORDER,
                       highlightthickness=1)
        box.pack(padx=10, ipadx=24, ipady=18)
        tk.Label(box, text="Username", bg=CARD, fg=MUTED,
                 font=(FONT, 9, "bold")).pack(anchor="w", padx=16, pady=(14, 2))
        self.user_entry = entry(box)
        self.user_entry.pack(padx=16, ipady=6)
        tk.Label(box, text="Password", bg=CARD, fg=MUTED,
                 font=(FONT, 9, "bold")).pack(anchor="w", padx=16, pady=(10, 2))
        self.pass_entry = entry(box, show="*")
        self.pass_entry.pack(padx=16, ipady=6)
        self.pass_entry.bind("<Return>", lambda e: self._login())

        self.auth_msg = tk.Label(box, text="", bg=CARD, fg=ERROR,
                                 font=(FONT, 10), wraplength=300)
        self.auth_msg.pack(pady=(10, 0))

        row = tk.Frame(box, bg=CARD)
        row.pack(pady=14)
        flat_button(row, "Login", self._login).pack(side="left", padx=6)
        flat_button(row, "Register", self._do_register, bg=SECOND,
                    hover="#27345e").pack(side="left", padx=6)
        self.user_entry.focus_set()

    def _credentials(self):
        return self.user_entry.get().strip(), self.pass_entry.get()

    def _login(self):
        user, pw = self._credentials()
        if not user or not pw:
            self.auth_msg.config(text="Enter username and password.", fg=ERROR)
            return
        self._send({"type": "login", "username": user, "password": pw})

    def _do_register(self):
        user, pw = self._credentials()
        if not user or not pw:
            self.auth_msg.config(text="Enter username and password.", fg=ERROR)
            return
        self._send({"type": "register", "username": user, "password": pw})

    # ---------------- chat screen ----------------
    def _show_chat(self):
        if self.login_frame:
            self.login_frame.destroy()
            self.login_frame = None
        f = tk.Frame(self, bg=BG)
        f.pack(fill="both", expand=True, padx=12, pady=12)
        self.chat_frame = f

        # left side: rooms and users
        side = tk.Frame(f, bg=CARD, width=210, highlightbackground=BORDER,
                        highlightthickness=1)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text=f"\u25CF {self.username}", bg=CARD, fg=AQUA,
                 font=(FONT, 11, "bold")).pack(anchor="w", padx=12, pady=(12, 6))
        tk.Label(side, text="ROOMS", bg=CARD, fg=PRIMARY_HOVER,
                 font=(FONT, 9, "bold")).pack(anchor="w", padx=12)
        self.room_list = tk.Listbox(side, height=7, bg=FIELD, fg=TEXT,
                                    font=(FONT, 11), relief="flat", bd=0,
                                    highlightthickness=0, activestyle="none",
                                    selectbackground=PRIMARY,
                                    selectforeground="white")
        self.room_list.pack(fill="x", padx=12, pady=(4, 6))
        self.room_list.bind("<<ListboxSelect>>", self._on_room_pick)
        flat_button(side, "+ New room", self._new_room, bg=SECOND,
                    hover="#27345e").pack(padx=12, fill="x")
        tk.Label(side, text="ONLINE IN THIS ROOM", bg=CARD, fg=PRIMARY_HOVER,
                 font=(FONT, 9, "bold")).pack(anchor="w", padx=12, pady=(14, 0))
        self.user_list = tk.Listbox(side, bg=FIELD, fg=MUTED,
                                    font=(FONT, 10), relief="flat", bd=0,
                                    highlightthickness=0, activestyle="none")
        self.user_list.pack(fill="both", expand=True, padx=12, pady=(4, 8))
        flat_button(side, "Logout", self._logout, bg="#3a1f33",
                    hover="#5a2a4d").pack(padx=12, pady=(0, 12), fill="x")

        # right side: messages and input
        main = tk.Frame(f, bg=BG)
        main.pack(side="left", fill="both", expand=True, padx=(12, 0))
        self.room_title = tk.Label(main, text="# general", bg=BG, fg=TEXT,
                                   font=(FONT, 16, "bold"))
        self.room_title.pack(anchor="w")

        box = tk.Frame(main, bg=CARD, highlightbackground=BORDER,
                       highlightthickness=1)
        box.pack(fill="both", expand=True, pady=8)
        self.text = tk.Text(box, bg=CARD, fg=TEXT, font=(FONT, 11),
                            relief="flat", wrap="word", state="disabled",
                            padx=12, pady=10, highlightthickness=0)
        scroll = tk.Scrollbar(box, command=self.text.yview)
        self.text.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        self.text.tag_config("time", foreground=MUTED)
        self.text.tag_config("me", foreground=AQUA, font=(FONT, 11, "bold"))
        self.text.tag_config("other", foreground=PINK, font=(FONT, 11, "bold"))
        self.text.tag_config("system", foreground=MUTED,
                             font=(FONT, 10, "italic"))

        bottom = tk.Frame(main, bg=BG)
        bottom.pack(fill="x")
        self.msg_entry = entry(bottom, width=10)
        self.msg_entry.pack(side="left", fill="x", expand=True, ipady=8,
                            padx=(0, 8))
        self.msg_entry.bind("<Return>", lambda e: self._send_message())
        flat_button(bottom, "Send", self._send_message).pack(side="left")
        tk.Label(main, text="Emoji: :smile: :heart: :fire: :thumbsup: :party: "
                 ":laugh: :cool: :clap:", bg=BG, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w", pady=(6, 0))
        self.msg_entry.focus_set()

    # ---------------- actions ----------------
    def _send_message(self):
        text = self.msg_entry.get().strip()
        if text:
            self._send({"type": "message", "text": text})
            self.msg_entry.delete(0, tk.END)

    def _on_room_pick(self, _event):
        sel = self.room_list.curselection()
        if sel:
            room = self.room_list.get(sel[0]).lstrip("# ").strip()
            if room != self.room:
                self._send({"type": "join", "room": room})

    def _new_room(self):
        win = tk.Toplevel(self, bg=CARD)
        win.title("New room")
        win.geometry("300x150+450+250")
        win.resizable(False, False)
        win.transient(self)
        tk.Label(win, text="Room name", bg=CARD, fg=TEXT,
                 font=(FONT, 11)).pack(pady=(18, 4))
        e = entry(win, width=22)
        e.pack(ipady=5)
        e.focus_set()

        def create():
            name = e.get().strip().lower()
            if name:
                self._send({"type": "create", "room": name})
            win.destroy()

        e.bind("<Return>", lambda ev: create())
        flat_button(win, "Create", create).pack(pady=12)

    def _logout(self):
        try:
            if self.sock:
                self.sock.close()
        except OSError:
            pass
        self.sock = None
        self.username = None
        self._connect()
        self._show_login()

    def _on_close(self):
        try:
            if self.sock:
                self.sock.close()
        except OSError:
            pass
        self.destroy()

    # ---------------- incoming messages ----------------
    def _append(self, parts):
        """parts: list of (text, tag)."""
        self.text.config(state="normal")
        for text, tag in parts:
            self.text.insert(tk.END, text, tag)
        self.text.insert(tk.END, "\n")
        self.text.config(state="disabled")
        self.text.see(tk.END)

    def _add_chat_line(self, time, user, text):
        tag = "me" if user == self.username else "other"
        self._append([(f"[{time}] ", "time"), (f"{user}: ", tag),
                      (emojify(text), "")])

    def _notify(self, user, text):
        """Notify when the window is not focused."""
        if self.focus_displayof() is None:
            self.unread += 1
            self.title(f"({self.unread}) New message - Chat Application")
            self.bell()
            try:
                self.attributes("-topmost", True)
                self.attributes("-topmost", False)
            except tk.TclError:
                pass

    def _on_focus(self, _event):
        self.unread = 0
        self.title("Chat Application")

    def _handle(self, msg):
        kind = msg.get("type")

        if kind == "auth":
            if msg["action"] == "login" and msg["ok"]:
                self.username = msg["username"]
                self._show_chat()
            else:
                colour = "#2de6a4" if msg["ok"] else ERROR
                if self.login_frame:
                    self.auth_msg.config(text=msg["text"], fg=colour)

        elif kind == "joined":
            self.room = msg["room"]
            self.room_title.config(text=f"# {self.room}")
            self.room_list.delete(0, tk.END)
            for r in msg["rooms"]:
                self.room_list.insert(tk.END, f"# {r}")
                if r == self.room:
                    self.room_list.selection_set(tk.END)
            self.text.config(state="normal")
            self.text.delete("1.0", tk.END)
            self.text.config(state="disabled")
            if msg["history"]:
                self._append([("--- previous messages ---", "system")])
                for time, user, text in msg["history"]:
                    self._add_chat_line(time, user, text)
                self._append([("--- end of history ---", "system")])

        elif kind == "message":
            if self.chat_frame:
                self._add_chat_line(msg["time"], msg["user"], msg["text"])
                if msg["user"] != self.username:
                    self._notify(msg["user"], msg["text"])

        elif kind == "system":
            if self.chat_frame:
                self._append([(f"[{msg['time']}] {msg['text']}", "system")])

        elif kind == "users":
            if self.chat_frame:
                self.user_list.delete(0, tk.END)
                for u in msg["users"]:
                    self.user_list.insert(tk.END, f"\u25CF {u}")

        elif kind == "error":
            messagebox.showwarning("Notice", msg["text"])

        elif kind == "closed":
            if self.sock is not None and self.chat_frame:
                messagebox.showerror("Disconnected",
                                     "Lost connection to the server.")
                self.sock = None
                self._logout()


if __name__ == "__main__":
    ChatApp().mainloop()