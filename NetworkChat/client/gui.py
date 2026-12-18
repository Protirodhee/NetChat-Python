"""
NetworkChat - Client GUI Master Window Controller
=================================================
Orchestrates screen transitions, binds TCP socket callbacks to Tkinter's
main thread event loop via `root.after()`, and handles window lifecycle.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from typing import Dict, List, Optional, Any

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from client.client import NetworkClient
from client.login_ui import LoginScreen
from client.chat_ui import ChatScreen
from client.file_transfer import ClientFileTransfer


class NetworkChatGUI(tk.Tk):
    """
    Main Tkinter Desktop Window Controller.
    """

    def __init__(self, default_server: str = "127.0.0.1", default_port: int = 8888):
        super().__init__()

        self.title("NetworkChat – Client Server Chat & File Sharing")
        self.geometry("980x640")
        self.minsize(800, 520)
        self.configure(bg="#1e1f22")

        self.default_server = default_server
        self.default_port = default_port

        # Core TCP Socket Client instance
        self.network_client = NetworkClient()
        self._bind_client_callbacks()

        # Download tracking: file_id -> destination disk path
        self.pending_download_destinations: Dict[str, str] = {}

        # Screen containers
        self.login_screen: Optional[LoginScreen] = None
        self.chat_screen: Optional[ChatScreen] = None

        self.protocol("WM_DELETE_WINDOW", self._on_window_close)

        # Show initial Login Screen
        self.show_login_screen()

    def _bind_client_callbacks(self):
        """Binds TCP client event hooks using self.after() for GUI thread safety."""
        nc = self.network_client

        nc.on_login_success = lambda u, online: self.after(0, self._handle_login_success, u, online)
        nc.on_login_failed = lambda err: self.after(0, self._handle_login_failed, err)
        nc.on_register_success = lambda msg: self.after(0, self._handle_register_success, msg)
        nc.on_register_failed = lambda err: self.after(0, self._handle_register_failed, err)

        nc.on_chat_message = lambda m: self.after(0, self._handle_chat_message, m)
        nc.on_private_message = lambda m: self.after(0, self._handle_private_message, m)

        nc.on_user_connected = lambda u, online: self.after(0, self._handle_user_connected, u, online)
        nc.on_user_disconnected = lambda u, online: self.after(0, self._handle_user_disconnected, u, online)
        nc.on_online_users_updated = lambda online: self.after(0, self._handle_online_users, online)

        nc.on_file_transfer = lambda m: self.after(0, self._handle_file_transfer, m)
        nc.on_file_response = lambda m: self.after(0, self._handle_file_response, m)

        nc.on_history_response = lambda t, msgs: self.after(0, self._handle_history_response, t, msgs)
        nc.on_error = lambda err: self.after(0, self._handle_error, err)
        nc.on_disconnected = lambda: self.after(0, self._handle_server_disconnect)

    # --- Screen Transitions ---

    def show_login_screen(self):
        if self.chat_screen:
            self.chat_screen.destroy()
            self.chat_screen = None

        self.login_screen = LoginScreen(
            parent=self,
            on_connect=self._action_connect,
            on_login=self._action_login,
            on_register=self._action_register,
            default_host=self.default_server,
            default_port=self.default_port
        )
        self.login_screen.pack(fill="both", expand=True)

    def show_chat_screen(self, username: str, online_users: List[str]):
        if self.login_screen:
            self.login_screen.destroy()
            self.login_screen = None

        self.chat_screen = ChatScreen(
            parent=self,
            current_username=username,
            on_send_message=self._action_send_message,
            on_send_file=self._action_send_file,
            on_request_download=self._action_request_download,
            on_request_history=self._action_request_history,
            on_logout=self._action_logout
        )
        self.chat_screen.pack(fill="both", expand=True)
        self.chat_screen.update_online_users(online_users)

    # --- UI Outbound Actions ---

    def _action_connect(self, host: str, port: int):
        ok, msg = self.network_client.connect(host, port)
        if self.login_screen:
            self.login_screen.set_connected_status(ok, host, port)
            self.login_screen.show_alert(msg, is_error=(not ok))

    def _action_login(self, username: str, password: str):
        if not self.network_client.is_connected:
            # Auto-connect if needed
            host = self.login_screen.host_entry.get().strip() if self.login_screen else self.default_server
            port = int(self.login_screen.port_entry.get().strip()) if self.login_screen else self.default_port
            ok, msg = self.network_client.connect(host, port)
            if not ok:
                if self.login_screen:
                    self.login_screen.show_alert(f"Connection failed: {msg}", is_error=True)
                return

        sent = self.network_client.login(username, password)
        if not sent and self.login_screen:
            self.login_screen.show_alert("Failed to transmit login packet to server.", is_error=True)

    def _action_register(self, username: str, password: str):
        if not self.network_client.is_connected:
            host = self.login_screen.host_entry.get().strip() if self.login_screen else self.default_server
            port = int(self.login_screen.port_entry.get().strip()) if self.login_screen else self.default_port
            ok, msg = self.network_client.connect(host, port)
            if not ok:
                if self.login_screen:
                    self.login_screen.show_alert(f"Connection failed: {msg}", is_error=True)
                return

        sent = self.network_client.register(username, password)
        if not sent and self.login_screen:
            self.login_screen.show_alert("Failed to transmit registration packet to server.", is_error=True)

    def _action_send_message(self, target: str, content: str):
        if target == "ALL":
            self.network_client.send_chat_message(content)
        else:
            self.network_client.send_private_message(target, content)

    def _action_send_file(self, target: str, file_path: str):
        ok, res_msg = self.network_client.send_file(target, file_path)
        if not ok:
            messagebox.showerror("File Transfer Error", res_msg)

    def _action_request_download(self, file_id: str):
        self.network_client.request_file_download(file_id)

    def _action_request_history(self, target: str):
        self.network_client.request_history(target)

    def _action_logout(self):
        self.network_client.disconnect()
        self.show_login_screen()

    # --- Incoming Network Event Handlers (Executed on main GUI thread) ---

    def _handle_login_success(self, username: str, online_users: List[str]):
        self.show_chat_screen(username, online_users)

    def _handle_login_failed(self, err_msg: str):
        if self.login_screen:
            self.login_screen.show_alert(err_msg, is_error=True)

    def _handle_register_success(self, msg: str):
        if self.login_screen:
            self.login_screen.show_alert(msg, is_error=False)

    def _handle_register_failed(self, err_msg: str):
        if self.login_screen:
            self.login_screen.show_alert(err_msg, is_error=True)

    def _handle_chat_message(self, msg_data: Dict[str, Any]):
        if self.chat_screen:
            self.chat_screen.add_message("ALL", msg_data)

    def _handle_private_message(self, msg_data: Dict[str, Any]):
        if self.chat_screen:
            sender = msg_data.get("sender")
            receiver = msg_data.get("receiver")
            # If current user is sender, the other party is receiver, and vice versa
            partner = receiver if sender == self.chat_screen.current_username else sender
            self.chat_screen.add_message(partner, msg_data)

    def _handle_user_connected(self, username: str, online_users: List[str]):
        if self.chat_screen:
            self.chat_screen.update_online_users(online_users)
            # Add system notice to group chat
            self.chat_screen.add_message("ALL", {
                "sender": "SYSTEM",
                "content": f"User '{username}' connected to the server.",
                "timestamp": "",
                "message_type": "SYSTEM"
            })

    def _handle_user_disconnected(self, username: str, online_users: List[str]):
        if self.chat_screen:
            self.chat_screen.update_online_users(online_users)
            self.chat_screen.add_message("ALL", {
                "sender": "SYSTEM",
                "content": f"User '{username}' disconnected.",
                "timestamp": "",
                "message_type": "SYSTEM"
            })

    def _handle_online_users(self, online_users: List[str]):
        if self.chat_screen:
            self.chat_screen.update_online_users(online_users)

    def _handle_file_transfer(self, msg_data: Dict[str, Any]):
        receiver = msg_data.get("receiver", "ALL")
        sender = msg_data.get("sender")

        target = "ALL" if receiver == "ALL" else (receiver if sender == self.network_client.username else sender)
        if self.chat_screen:
            self.chat_screen.add_message(target, msg_data)

    def _handle_file_response(self, msg_data: Dict[str, Any]):
        file_id = msg_data.get("file_id")
        file_name = msg_data.get("file_name", "downloaded_file")
        data_b64 = msg_data.get("data_b64", "")

        dest_path = self.pending_download_destinations.pop(file_id, None)
        if not dest_path:
            dest_path = os.path.join(os.path.expanduser("~"), "Downloads", file_name)

        success, save_msg = ClientFileTransfer.save_downloaded_file(dest_path, data_b64)
        if success:
            messagebox.showinfo("Download Complete", save_msg)
        else:
            messagebox.showerror("Download Failed", save_msg)

    def _handle_history_response(self, target: str, messages: List[Dict[str, Any]]):
        if self.chat_screen:
            self.chat_screen.set_history(target, messages)

    def _handle_error(self, err_msg: str):
        messagebox.showerror("NetworkChat Error", err_msg)

    def _handle_server_disconnect(self):
        if self.chat_screen:
            messagebox.showwarning("Connection Lost", "The TCP connection to the server was closed.")
            self.show_login_screen()

    def _on_window_close(self):
        self.network_client.disconnect()
        self.destroy()


def main_gui(default_server: str = "127.0.0.1", default_port: int = 8888):
    app = NetworkChatGUI(default_server=default_server, default_port=default_port)
    app.mainloop()


if __name__ == "__main__":
    main_gui()
