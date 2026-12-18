"""
NetworkChat - Main Chat GUI Screen
==================================
Modern Dark-Mode Chat Interface resembling Discord / WhatsApp.
Includes:
- Left Sidebar: Group Chat channel, Online Users list, Private 1-on-1 switching, user profile
- Main Chat Area: Scrollable chat bubbles with distinct sender (right) & receiver (left) alignment,
  timestamps, usernames, and custom file attachment cards (PDF, DOC, TXT, Images) with Download actions
- Bottom Area: Text entry, Emoji picker palette, Attach File dialog, Send button.
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Callable, Dict, List, Optional, Any

from shared.utils import format_size, get_file_category


class ChatScreen(ttk.Frame):
    """
    Main Chat Window featuring Channels, Direct Messaging, and File Sharing.
    """

    def __init__(self, parent: tk.Widget,
                 current_username: str,
                 on_send_message: Callable[[str, str], None],      # (target, text)
                 on_send_file: Callable[[str, str], None],         # (target, filepath)
                 on_request_download: Callable[[str], None],       # (file_id)
                 on_request_history: Callable[[str], None],        # (target)
                 on_logout: Callable[[], None]):
        super().__init__(parent)

        self.current_username = current_username
        self.on_send_message = on_send_message
        self.on_send_file = on_send_file
        self.on_request_download = on_request_download
        self.on_request_history = on_request_history
        self.on_logout = on_logout

        # Active conversation target: "ALL" for Group Chat, or specific username
        self.active_target = "ALL"
        self.online_users: List[str] = []

        # Local cache of message histories: target -> list of message dicts
        self.chat_histories: Dict[str, List[Dict[str, Any]]] = {"ALL": []}

        # Staged file ready to send
        self.staged_file_path: Optional[str] = None

        self._build_ui()
        self._select_target("ALL")

    def _build_ui(self):
        # Configure layout weights
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # -------------------------------------------------------------
        # LEFT SIDEBAR (Width: 260px)
        # -------------------------------------------------------------
        sidebar = tk.Frame(self, bg="#1e1f22", width=250)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # 1. Brand Header
        header_frame = tk.Frame(sidebar, bg="#1e1f22", padx=16, pady=16)
        header_frame.pack(fill="x")

        tk.Label(
            header_frame,
            text="● NetworkChat",
            font=("Segoe UI", 14, "bold"),
            fg="#5865f2",
            bg="#1e1f22"
        ).pack(anchor="w")

        tk.Label(
            header_frame,
            text="TCP/IP Networks Lab",
            font=("Segoe UI", 8),
            fg="#80848e",
            bg="#1e1f22"
        ).pack(anchor="w")

        # Divider
        tk.Frame(sidebar, bg="#313338", height=1).pack(fill="x", padx=12, pady=(4, 12))

        # 2. Channels Section
        tk.Label(
            sidebar,
            text="CHANNELS",
            font=("Segoe UI", 8, "bold"),
            fg="#949ba4",
            bg="#1e1f22"
        ).pack(anchor="w", padx=16, pady=(0, 6))

        self.group_btn = tk.Button(
            sidebar,
            text="#  Group Chat",
            font=("Segoe UI", 10, "bold"),
            fg="#f2f3f5",
            bg="#35373c",
            activebackground="#404249",
            activeforeground="#ffffff",
            relief="flat",
            anchor="w",
            padx=14,
            pady=8,
            cursor="hand2",
            command=lambda: self._select_target("ALL")
        )
        self.group_btn.pack(fill="x", padx=10, pady=(0, 10))

        # 3. Direct Messages / Online Users Section
        tk.Label(
            sidebar,
            text="ONLINE USERS",
            font=("Segoe UI", 8, "bold"),
            fg="#949ba4",
            bg="#1e1f22"
        ).pack(anchor="w", padx=16, pady=(8, 6))

        # Scrollable container for users
        user_list_container = tk.Frame(sidebar, bg="#1e1f22")
        user_list_container.pack(fill="both", expand=True, padx=8)

        self.user_buttons_frame = tk.Frame(user_list_container, bg="#1e1f22")
        self.user_buttons_frame.pack(fill="both", expand=True)

        # 4. User Profile Footer
        profile_frame = tk.Frame(sidebar, bg="#111214", padx=12, pady=10)
        profile_frame.pack(fill="x", side="bottom")

        tk.Label(
            profile_frame,
            text="●",
            font=("Segoe UI", 10),
            fg="#23a55a",
            bg="#111214"
        ).pack(side="left", padx=(0, 6))

        tk.Label(
            profile_frame,
            text=self.current_username,
            font=("Segoe UI", 10, "bold"),
            fg="#f2f3f5",
            bg="#111214"
        ).pack(side="left")

        logout_btn = tk.Button(
            profile_frame,
            text="Exit",
            font=("Segoe UI", 8, "bold"),
            bg="#313338",
            fg="#f23f43",
            relief="flat",
            padx=8,
            pady=2,
            cursor="hand2",
            command=self.on_logout
        )
        logout_btn.pack(side="right")

        # -------------------------------------------------------------
        # MAIN CHAT AREA
        # -------------------------------------------------------------
        main_chat = tk.Frame(self, bg="#313338")
        main_chat.grid(row=0, column=1, sticky="nsew")
        main_chat.columnconfigure(0, weight=1)
        main_chat.rowconfigure(1, weight=1)

        # Top Bar: Chat Title & Status
        self.top_bar = tk.Frame(main_chat, bg="#2b2d31", padx=20, pady=12)
        self.top_bar.grid(row=0, column=0, sticky="ew")

        self.chat_title_label = tk.Label(
            self.top_bar,
            text="# Group Chat",
            font=("Segoe UI", 12, "bold"),
            fg="#f2f3f5",
            bg="#2b2d31"
        )
        self.chat_title_label.pack(side="left")

        self.chat_subtitle_label = tk.Label(
            self.top_bar,
            text="Broadcasting messages & documents to all connected clients",
            font=("Segoe UI", 9),
            fg="#949ba4",
            bg="#2b2d31"
        )
        self.chat_subtitle_label.pack(side="left", padx=(12, 0))

        # Scrollable Chat History Canvas
        chat_scroll_frame = tk.Frame(main_chat, bg="#313338")
        chat_scroll_frame.grid(row=1, column=0, sticky="nsew")
        chat_scroll_frame.columnconfigure(0, weight=1)
        chat_scroll_frame.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(chat_scroll_frame, bg="#313338", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(chat_scroll_frame, orient="vertical", command=self.canvas.yview)

        self.messages_inner = tk.Frame(self.canvas, bg="#313338")
        self.messages_inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self.canvas_frame = self.canvas.create_window((0, 0), window=self.messages_inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.bind('<Configure>', self._on_canvas_configure)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        # Staged Attachment Banner (Appears when a file is selected)
        self.attachment_bar = tk.Frame(main_chat, bg="#232428", padx=16, pady=6)
        self.attachment_label = tk.Label(
            self.attachment_bar,
            text="",
            font=("Segoe UI", 9, "bold"),
            fg="#5865f2",
            bg="#232428"
        )
        self.attachment_label.pack(side="left")

        self.cancel_attach_btn = tk.Button(
            self.attachment_bar,
            text="✕ Cancel",
            font=("Segoe UI", 8),
            fg="#ed4245",
            bg="#232428",
            relief="flat",
            cursor="hand2",
            command=self._clear_staged_file
        )
        self.cancel_attach_btn.pack(side="right")

        # Emoji Palette bar (Compact quick emojis)
        self.emoji_bar = tk.Frame(main_chat, bg="#2b2d31", padx=14, pady=4)
        emojis = ["😀", "😂", "👍", "❤️", "🎉", "🔥", "🚀", "💻", "📁", "🔒"]
        for em in emojis:
            b = tk.Button(
                self.emoji_bar,
                text=em,
                font=("Segoe UI Emoji", 10),
                bg="#2b2d31",
                fg="#f2f3f5",
                relief="flat",
                cursor="hand2",
                padx=4,
                pady=1,
                command=lambda e=em: self._insert_emoji(e)
            )
            b.pack(side="left", padx=2)

        # Bottom Input Controls Area
        bottom_area = tk.Frame(main_chat, bg="#2b2d31", padx=16, pady=10)
        bottom_area.grid(row=2, column=0, sticky="ew")

        # Attach File Button
        self.attach_btn = tk.Button(
            bottom_area,
            text="📎 Attach File",
            font=("Segoe UI", 9, "bold"),
            bg="#383a40",
            fg="#dbdee1",
            activebackground="#474950",
            activeforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._browse_file
        )
        self.attach_btn.pack(side="left", padx=(0, 8))

        # Text input field
        self.msg_entry = tk.Entry(
            bottom_area,
            font=("Segoe UI", 10),
            bg="#383a40",
            fg="#f2f3f5",
            insertbackground="#f2f3f5",
            relief="flat"
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.msg_entry.bind("<Return>", lambda e: self._send())

        # Send Button
        self.send_btn = tk.Button(
            bottom_area,
            text="Send",
            font=("Segoe UI", 10, "bold"),
            bg="#5865f2",
            fg="#ffffff",
            activebackground="#4752c4",
            activeforeground="#ffffff",
            relief="flat",
            padx=18,
            pady=6,
            cursor="hand2",
            command=self._send
        )
        self.send_btn.pack(side="right")

    def _on_canvas_configure(self, event):
        """Ensures inner frame matches canvas width."""
        self.canvas.itemconfig(self.canvas_frame, width=event.width)

    def _scroll_to_bottom(self):
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def _insert_emoji(self, emoji: str):
        self.msg_entry.insert(tk.END, emoji)
        self.msg_entry.focus_set()

    def _browse_file(self):
        """Opens file selection dialog for PDF, DOC, Images, etc."""
        filetypes = [
            ("All Supported Files", "*.pdf;*.doc;*.docx;*.txt;*.jpg;*.jpeg;*.png;*.zip"),
            ("PDF Documents (*.pdf)", "*.pdf"),
            ("Word Documents (*.doc;*.docx)", "*.doc;*.docx"),
            ("Text Files (*.txt)", "*.txt"),
            ("Images (*.jpg;*.png)", "*.jpg;*.png"),
            ("All Files", "*.*")
        ]
        chosen = filedialog.askopenfilename(title="Select Document or Image to Send", filetypes=filetypes)
        if chosen:
            self.staged_file_path = chosen
            file_name = os.path.basename(chosen)
            file_size = os.path.getsize(chosen)
            self.attachment_label.config(text=f"Selected: {file_name} ({format_size(file_size)})")
            self.attachment_bar.grid(row=1, column=0, sticky="sew", pady=(0, 0))
            self.attachment_bar.lift()
            self.msg_entry.focus_set()

    def _clear_staged_file(self):
        self.staged_file_path = None
        self.attachment_bar.grid_remove()

    def _select_target(self, target: str):
        """Switches conversation between Group Chat and private DM."""
        self.active_target = target
        if target == "ALL":
            self.group_btn.config(bg="#404249")
            self.chat_title_label.config(text="#  Group Chat")
            self.chat_subtitle_label.config(text="Broadcasting messages & files to all connected clients")
        else:
            self.group_btn.config(bg="#35373c")
            self.chat_title_label.config(text=f"@  {target}")
            self.chat_subtitle_label.config(text=f"Direct 1-on-1 private socket session with {target}")

        self._refresh_users_ui()
        self._render_conversation(target)
        self.on_request_history(target)

    def update_online_users(self, users: List[str]):
        """Updates the online user list from server broadcast."""
        self.online_users = [u for u in users if u != self.current_username]
        self._refresh_users_ui()

    def _refresh_users_ui(self):
        """Re-renders the user buttons in the sidebar."""
        for child in self.user_buttons_frame.winfo_children():
            child.destroy()

        if not self.online_users:
            tk.Label(
                self.user_buttons_frame,
                text="No other users online",
                font=("Segoe UI", 9, "italic"),
                fg="#6d6f78",
                bg="#1e1f22"
            ).pack(anchor="w", padx=12, pady=8)
            return

        for user in sorted(self.online_users):
            is_active = (self.active_target == user)
            bg_col = "#404249" if is_active else "#1e1f22"

            u_btn = tk.Button(
                self.user_buttons_frame,
                text=f"●  {user}",
                font=("Segoe UI", 9, "bold" if is_active else "normal"),
                fg="#57f287" if not is_active else "#ffffff",
                bg=bg_col,
                activebackground="#35373c",
                activeforeground="#ffffff",
                relief="flat",
                anchor="w",
                padx=10,
                pady=6,
                cursor="hand2",
                command=lambda u=user: self._select_target(u)
            )
            u_btn.pack(fill="x", padx=4, pady=1)

    def _send(self):
        # 1. Check if a file is staged for sending
        if self.staged_file_path:
            file_path = self.staged_file_path
            self._clear_staged_file()
            self.on_send_file(self.active_target, file_path)

        # 2. Check if text is present
        text = self.msg_entry.get().strip()
        if text:
            self.msg_entry.delete(0, tk.END)
            self.on_send_message(self.active_target, text)

    def add_message(self, target: str, msg_data: Dict[str, Any]):
        """Adds a message to the target conversation history and renders it if active."""
        if target not in self.chat_histories:
            self.chat_histories[target] = []
        self.chat_histories[target].append(msg_data)

        if self.active_target == target:
            self._render_single_message(msg_data)
            self._scroll_to_bottom()

    def set_history(self, target: str, messages: List[Dict[str, Any]]):
        """Replaces history with server-stored history."""
        self.chat_histories[target] = messages
        if self.active_target == target:
            self._render_conversation(target)

    def _render_conversation(self, target: str):
        """Clears and re-renders all messages for the selected target."""
        for child in self.messages_inner.winfo_children():
            child.destroy()

        history = self.chat_histories.get(target, [])
        for msg in history:
            self._render_single_message(msg)

        self._scroll_to_bottom()

    def _render_single_message(self, msg: Dict[str, Any]):
        """Renders an individual chat bubble with left/right alignment and file cards."""
        sender = msg.get("sender", "Unknown")
        content = msg.get("content") or msg.get("message", "")
        timestamp = msg.get("timestamp", "")
        msg_type = msg.get("type") or msg.get("message_type", "TEXT")

        is_self = (sender == self.current_username)

        # Outer row wrapper
        row = tk.Frame(self.messages_inner, bg="#313338", pady=4, padx=16)
        row.pack(fill="x", anchor="e" if is_self else "w")

        # Bubble Card
        bubble_bg = "#248046" if is_self else "#2b2d31"
        bubble = tk.Frame(row, bg=bubble_bg, padx=12, pady=8, relief="flat")
        bubble.pack(side="right" if is_self else "left")

        # Header in bubble: Sender Name & Timestamp
        meta_row = tk.Frame(bubble, bg=bubble_bg)
        meta_row.pack(fill="x", pady=(0, 3))

        sender_label = tk.Label(
            meta_row,
            text="You" if is_self else sender,
            font=("Segoe UI", 9, "bold"),
            fg="#57f287" if is_self else "#5865f2",
            bg=bubble_bg
        )
        sender_label.pack(side="left", padx=(0, 8))

        time_label = tk.Label(
            meta_row,
            text=timestamp[-8:] if len(timestamp) >= 8 else timestamp,
            font=("Segoe UI", 8),
            fg="#b5bac1",
            bg=bubble_bg
        )
        time_label.pack(side="left")

        # Message Body (Text vs File)
        if msg_type == "FILE" or msg.get("type") == "FILE_TRANSFER" or content.startswith("[FILE:"):
            # Parse file metadata
            if content.startswith("[FILE:"):
                # [FILE:id:name:size:type]
                parts = content.strip("[]").split(":")
                file_id = parts[1] if len(parts) > 1 else ""
                file_name = parts[2] if len(parts) > 2 else "File"
                file_size = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
                file_type = parts[4] if len(parts) > 4 else "doc"
            else:
                file_id = msg.get("file_id", "")
                file_name = msg.get("file_name", "Document")
                file_size = msg.get("file_size", 0)
                file_type = msg.get("file_type", "doc")

            self._render_file_card(bubble, bubble_bg, file_id, file_name, file_size, file_type, is_self)
        else:
            # Regular text message
            content_label = tk.Label(
                bubble,
                text=content,
                font=("Segoe UI", 10),
                fg="#f2f3f5",
                bg=bubble_bg,
                wraplength=450,
                justify="left"
            )
            content_label.pack(anchor="w")

    def _render_file_card(self, parent: tk.Widget, bg_color: str,
                          file_id: str, file_name: str, file_size: int,
                          file_type: str, is_self: bool):
        """Renders an interactive file card showing document icon, name, size, and download button."""
        card = tk.Frame(parent, bg="#1e1f22", padx=12, pady=10, relief="solid", bd=1)
        card.pack(fill="x", pady=4)

        # Icon based on type
        icon = "📄"
        if file_type == "pdf" or file_name.lower().endswith(".pdf"):
            icon = "📕 PDF"
        elif file_type == "image":
            icon = "🖼️ IMG"
        elif file_type == "document":
            icon = "📝 DOC"
        elif file_type == "archive":
            icon = "📦 ZIP"

        icon_label = tk.Label(
            card,
            text=icon,
            font=("Segoe UI", 11, "bold"),
            fg="#f2f3f5",
            bg="#1e1f22"
        )
        icon_label.pack(side="left", padx=(0, 10))

        info_col = tk.Frame(card, bg="#1e1f22")
        info_col.pack(side="left", fill="x", expand=True)

        name_label = tk.Label(
            info_col,
            text=file_name,
            font=("Segoe UI", 9, "bold"),
            fg="#f2f3f5",
            bg="#1e1f22",
            anchor="w"
        )
        name_label.pack(anchor="w")

        size_label = tk.Label(
            info_col,
            text=f"Size: {format_size(file_size)}",
            font=("Segoe UI", 8),
            fg="#949ba4",
            bg="#1e1f22",
            anchor="w"
        )
        size_label.pack(anchor="w")

        # Download button
        download_btn = tk.Button(
            card,
            text="⬇ Download",
            font=("Segoe UI", 9, "bold"),
            bg="#5865f2",
            fg="#ffffff",
            activebackground="#4752c4",
            activeforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda fid=file_id, fn=file_name: self._handle_download(fid, fn)
        )
        download_btn.pack(side="right", padx=(10, 0))

    def _handle_download(self, file_id: str, default_name: str):
        """Prompts user where to save the file, then triggers server download request."""
        save_path = filedialog.asksaveasfilename(
            title="Save Downloaded File",
            initialfile=default_name,
            defaultextension=os.path.splitext(default_name)[1]
        )
        if save_path:
            self.master.pending_download_destinations[file_id] = save_path
            self.on_request_download(file_id)
