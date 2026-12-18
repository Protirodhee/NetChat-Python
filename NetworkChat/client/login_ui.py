"""
NetworkChat - Client Login & Server Connection UI
=================================================
Modern Dark-Mode Login, Registration, and TCP Server Connection Screen.
Built with Tkinter/TTK styled to look clean and professional like Discord/Slack.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional


class LoginScreen(ttk.Frame):
    """
    Combines Server Connection details and User Authentication in a clean card layout.
    """

    def __init__(self, parent: tk.Widget,
                 on_connect: Callable[[str, int], None],
                 on_login: Callable[[str, str], None],
                 on_register: Callable[[str, str], None],
                 default_host: str = "127.0.0.1",
                 default_port: int = 8888):
        super().__init__(parent)
        self.on_connect_callback = on_connect
        self.on_login_callback = on_login
        self.on_register_callback = on_register

        self.default_host = default_host
        self.default_port = default_port

        self._build_ui()

    def _build_ui(self):
        # Configure grid expansion
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Centered Container Card
        card = tk.Frame(self, bg="#2b2d31", padx=36, pady=32, relief="flat", bd=0)
        card.grid(row=0, column=0)

        # 1. Header & Title
        title_label = tk.Label(
            card,
            text="NetworkChat",
            font=("Segoe UI", 22, "bold"),
            fg="#5865f2",
            bg="#2b2d31"
        )
        title_label.pack(pady=(0, 4))

        subtitle_label = tk.Label(
            card,
            text="TCP/IP Client–Server Chat & Document Sharing",
            font=("Segoe UI", 9),
            fg="#949ba4",
            bg="#2b2d31"
        )
        subtitle_label.pack(pady=(0, 20))

        # 2. Server Connection Group
        conn_frame = tk.LabelFrame(
            card,
            text=" 1. TCP Server Socket Connection ",
            font=("Segoe UI", 9, "bold"),
            fg="#dbdee1",
            bg="#2b2d31",
            padx=14,
            pady=10,
            relief="solid",
            bd=1
        )
        conn_frame.pack(fill="x", pady=(0, 16))

        # Host and Port row
        hp_row = tk.Frame(conn_frame, bg="#2b2d31")
        hp_row.pack(fill="x")

        # Host
        tk.Label(hp_row, text="Server IP:", font=("Segoe UI", 9), fg="#b5bac1", bg="#2b2d31").pack(side="left")
        self.host_entry = tk.Entry(
            hp_row,
            font=("Consolas", 10),
            bg="#1e1f22",
            fg="#f2f3f5",
            insertbackground="#f2f3f5",
            relief="flat",
            width=15
        )
        self.host_entry.insert(0, self.default_host)
        self.host_entry.pack(side="left", padx=(6, 14), ipady=3)

        # Port
        tk.Label(hp_row, text="Port:", font=("Segoe UI", 9), fg="#b5bac1", bg="#2b2d31").pack(side="left")
        self.port_entry = tk.Entry(
            hp_row,
            font=("Consolas", 10),
            bg="#1e1f22",
            fg="#f2f3f5",
            insertbackground="#f2f3f5",
            relief="flat",
            width=6
        )
        self.port_entry.insert(0, str(self.default_port))
        self.port_entry.pack(side="left", padx=(6, 12), ipady=3)

        # Connect Button
        self.connect_btn = tk.Button(
            hp_row,
            text="Connect",
            font=("Segoe UI", 9, "bold"),
            bg="#5865f2",
            fg="#ffffff",
            activebackground="#4752c4",
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=2,
            cursor="hand2",
            command=self._handle_connect
        )
        self.connect_btn.pack(side="left")

        # Connection Status indicator line
        self.status_label = tk.Label(
            conn_frame,
            text="● Disconnected from server",
            font=("Segoe UI", 8),
            fg="#ed4245",
            bg="#2b2d31"
        )
        self.status_label.pack(anchor="w", pady=(8, 0))

        # 3. Authentication Group
        auth_frame = tk.LabelFrame(
            card,
            text=" 2. User Authentication ",
            font=("Segoe UI", 9, "bold"),
            fg="#dbdee1",
            bg="#2b2d31",
            padx=14,
            pady=12,
            relief="solid",
            bd=1
        )
        auth_frame.pack(fill="x", pady=(0, 16))

        # Username
        tk.Label(auth_frame, text="Username", font=("Segoe UI", 9, "bold"), fg="#b5bac1", bg="#2b2d31").pack(anchor="w")
        self.user_entry = tk.Entry(
            auth_frame,
            font=("Segoe UI", 10),
            bg="#1e1f22",
            fg="#f2f3f5",
            insertbackground="#f2f3f5",
            relief="flat"
        )
        self.user_entry.pack(fill="x", pady=(4, 10), ipady=4)

        # Password
        tk.Label(auth_frame, text="Password", font=("Segoe UI", 9, "bold"), fg="#b5bac1", bg="#2b2d31").pack(anchor="w")
        self.pass_entry = tk.Entry(
            auth_frame,
            font=("Segoe UI", 10),
            show="•",
            bg="#1e1f22",
            fg="#f2f3f5",
            insertbackground="#f2f3f5",
            relief="flat"
        )
        self.pass_entry.pack(fill="x", pady=(4, 14), ipady=4)
        self.pass_entry.bind("<Return>", lambda e: self._handle_login())

        # Buttons Row: Login and Register
        btn_row = tk.Frame(auth_frame, bg="#2b2d31")
        btn_row.pack(fill="x")

        self.login_btn = tk.Button(
            btn_row,
            text="Log In",
            font=("Segoe UI", 10, "bold"),
            bg="#248046",
            fg="#ffffff",
            activebackground="#1a6334",
            activeforeground="#ffffff",
            relief="flat",
            cursor="hand2",
            pady=6,
            command=self._handle_login
        )
        self.login_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self.register_btn = tk.Button(
            btn_row,
            text="Register",
            font=("Segoe UI", 10, "bold"),
            bg="#4e5058",
            fg="#ffffff",
            activebackground="#3f4147",
            activeforeground="#ffffff",
            relief="flat",
            cursor="hand2",
            pady=6,
            command=self._handle_register
        )
        self.register_btn.pack(side="right", expand=True, fill="x", padx=(6, 0))

        # Alert feedback label
        self.alert_label = tk.Label(
            card,
            text="",
            font=("Segoe UI", 9),
            fg="#f2f3f5",
            bg="#2b2d31",
            wraplength=360
        )
        self.alert_label.pack(pady=(4, 0))

    def set_connected_status(self, connected: bool, host: str = "", port: int = 0):
        if connected:
            self.status_label.config(text=f"● Connected to {host}:{port}", fg="#57f287")
            self.connect_btn.config(text="Reconnect", bg="#4e5058")
        else:
            self.status_label.config(text="● Disconnected from server", fg="#ed4245")
            self.connect_btn.config(text="Connect", bg="#5865f2")

    def show_alert(self, text: str, is_error: bool = False):
        color = "#f38688" if is_error else "#57f287"
        self.alert_label.config(text=text, fg=color)

    def _handle_connect(self):
        host = self.host_entry.get().strip()
        port_str = self.port_entry.get().strip()

        if not host:
            self.show_alert("Please enter a valid Server IP.", is_error=True)
            return

        try:
            port = int(port_str)
            if not (1 <= port <= 65535):
                raise ValueError()
        except ValueError:
            self.show_alert("Port must be an integer between 1 and 65535.", is_error=True)
            return

        self.show_alert("Connecting to server socket...", is_error=False)
        self.on_connect_callback(host, port)

    def _handle_login(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get()

        if not username or not password:
            self.show_alert("Please provide both username and password.", is_error=True)
            return

        self.show_alert("Sending login credentials...", is_error=False)
        self.on_login_callback(username, password)

    def _handle_register(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get()

        if not username or not password:
            self.show_alert("Please provide both username and password to register.", is_error=True)
            return

        self.show_alert("Sending registration request...", is_error=False)
        self.on_register_callback(username, password)
