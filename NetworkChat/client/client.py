"""
NetworkChat - Client Socket Controller Module
=============================================
Manages the TCP socket connection to the server, length-prefixed framing,
background listening thread, and callback dispatching for the GUI or CLI.

Computer Networks Subject Demonstration:
- Layer 4 TCP connection lifecycle: socket() -> connect() -> sendall()/recv() -> close()
- Asynchronous listener thread ensures non-blocking GUI execution.
"""

import argparse
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.protocol import MessageType, send_json, receive_json
from client.file_transfer import ClientFileTransfer


class NetworkClient:
    """
    Client-side TCP socket manager with callback hooks.
    """

    def __init__(self):
        self.sock: Optional[socket.socket] = None
        self.server_host: str = "127.0.0.1"
        self.server_port: int = 8888
        self.is_connected: bool = False
        self.username: Optional[str] = None

        # Background listener thread
        self.listener_thread: Optional[threading.Thread] = None

        # Event callbacks
        self.on_login_success: Optional[Callable[[str, List[str]], None]] = None
        self.on_login_failed: Optional[Callable[[str], None]] = None
        self.on_register_success: Optional[Callable[[str], None]] = None
        self.on_register_failed: Optional[Callable[[str], None]] = None

        self.on_chat_message: Optional[Callable[[Dict[str, Any]], None]] = None
        self.on_private_message: Optional[Callable[[Dict[str, Any]], None]] = None

        self.on_user_connected: Optional[Callable[[str, List[str]], None]] = None
        self.on_user_disconnected: Optional[Callable[[str, List[str]], None]] = None
        self.on_online_users_updated: Optional[Callable[[List[str]], None]] = None

        self.on_file_transfer: Optional[Callable[[Dict[str, Any]], None]] = None
        self.on_file_response: Optional[Callable[[Dict[str, Any]], None]] = None

        self.on_history_response: Optional[Callable[[str, List[Dict[str, Any]]], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
        self.on_disconnected: Optional[Callable[[], None]] = None

    def connect(self, host: str, port: int) -> Tuple[bool, str]:
        """
        Performs TCP 3-way handshake to establish connection with server.
        """
        try:
            if self.is_connected:
                self.disconnect()

            self.server_host = host
            self.server_port = port

            # Create standard IPv4 TCP stream socket
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5.0)  # 5 seconds timeout for connection handshake
            self.sock.connect((self.server_host, self.server_port))
            self.sock.settimeout(None)  # Switch back to blocking mode for continuous listening

            self.is_connected = True

            # Launch background listener thread for incoming packets
            self.listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
            self.listener_thread.start()

            return True, f"Connected to {host}:{port}"
        except socket.timeout:
            return False, f"Connection timed out. Ensure server is running at {host}:{port}."
        except ConnectionRefusedError:
            return False, f"Connection refused. Server is not active at {host}:{port}."
        except Exception as e:
            return False, f"Connection error: {str(e)}"

    def disconnect(self):
        """Closes TCP socket and stops listening thread."""
        if self.is_connected and self.sock:
            try:
                # Send polite LOGOUT packet so server cleans up immediately
                send_json(self.sock, {"type": MessageType.LOGOUT})
            except Exception:
                pass
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass

        self.is_connected = False
        self.username = None
        self.sock = None

        if self.on_disconnected:
            self.on_disconnected()

    def _listen_loop(self):
        """Background thread continuously receiving framed packets from server."""
        while self.is_connected and self.sock:
            try:
                msg = receive_json(self.sock)
                if msg is None:
                    # Server closed connection
                    break
                self._dispatch_incoming(msg)
            except Exception as e:
                break

        if self.is_connected:
            self.is_connected = False
            if self.on_disconnected:
                self.on_disconnected()

    def _dispatch_incoming(self, msg: Dict[str, Any]):
        """Dispatches an incoming message packet to registered callback handlers."""
        msg_type = msg.get("type")

        if msg_type == MessageType.LOGIN_SUCCESS:
            self.username = msg.get("username")
            online_users = msg.get("online_users", [])
            if self.on_login_success:
                self.on_login_success(self.username, online_users)

        elif msg_type == MessageType.LOGIN_FAILED:
            if self.on_login_failed:
                self.on_login_failed(msg.get("message", "Login failed."))

        elif msg_type == MessageType.REGISTER_SUCCESS:
            if self.on_register_success:
                self.on_register_success(msg.get("message", "Registration successful."))

        elif msg_type == MessageType.REGISTER_FAILED:
            if self.on_register_failed:
                self.on_register_failed(msg.get("message", "Registration failed."))

        elif msg_type == MessageType.CHAT_MESSAGE:
            if self.on_chat_message:
                self.on_chat_message(msg)

        elif msg_type == MessageType.PRIVATE_MESSAGE:
            if self.on_private_message:
                self.on_private_message(msg)

        elif msg_type == MessageType.USER_CONNECTED:
            user = msg.get("username", "")
            online = msg.get("online_users", [])
            if self.on_user_connected:
                self.on_user_connected(user, online)

        elif msg_type == MessageType.USER_DISCONNECTED:
            user = msg.get("username", "")
            online = msg.get("online_users", [])
            if self.on_user_disconnected:
                self.on_user_disconnected(user, online)

        elif msg_type == MessageType.ONLINE_USERS:
            online = msg.get("users", [])
            if self.on_online_users_updated:
                self.on_online_users_updated(online)

        elif msg_type == MessageType.FILE_TRANSFER:
            if self.on_file_transfer:
                self.on_file_transfer(msg)

        elif msg_type == MessageType.FILE_RESPONSE:
            if self.on_file_response:
                self.on_file_response(msg)

        elif msg_type == MessageType.HISTORY_RESPONSE:
            target = msg.get("target", "ALL")
            messages = msg.get("messages", [])
            if self.on_history_response:
                self.on_history_response(target, messages)

        elif msg_type == MessageType.ERROR:
            err = msg.get("message", "Unknown error")
            if self.on_error:
                self.on_error(err)

    # --- Outbound Requests ---

    def register(self, username: str, password: str) -> bool:
        if not self.is_connected or not self.sock:
            return False
        return send_json(self.sock, {
            "type": MessageType.REGISTER,
            "username": username,
            "password": password
        })

    def login(self, username: str, password: str) -> bool:
        if not self.is_connected or not self.sock:
            return False
        return send_json(self.sock, {
            "type": MessageType.LOGIN,
            "username": username,
            "password": password
        })

    def send_chat_message(self, content: str) -> bool:
        if not self.is_connected or not self.sock:
            return False
        return send_json(self.sock, {
            "type": MessageType.CHAT_MESSAGE,
            "content": content
        })

    def send_private_message(self, receiver: str, content: str) -> bool:
        if not self.is_connected or not self.sock:
            return False
        return send_json(self.sock, {
            "type": MessageType.PRIVATE_MESSAGE,
            "receiver": receiver,
            "content": content
        })

    def send_file(self, receiver: str, local_file_path: str) -> Tuple[bool, str]:
        if not self.is_connected or not self.sock:
            return False, "Not connected to server."

        success, err, file_data = ClientFileTransfer.prepare_file_for_upload(local_file_path)
        if not success:
            return False, err

        payload = {
            "type": MessageType.FILE_TRANSFER,
            "receiver": receiver,
            "file_name": file_data["file_name"],
            "file_size": file_data["file_size"],
            "file_type": file_data["file_type"],
            "data_b64": file_data["data_b64"],
        }
        sent = send_json(self.sock, payload)
        if sent:
            return True, f"File '{file_data['file_name']}' successfully transmitted to server."
        else:
            return False, "Socket transmission failed."

    def request_file_download(self, file_id: str) -> bool:
        if not self.is_connected or not self.sock:
            return False
        return send_json(self.sock, {
            "type": MessageType.FILE_REQUEST,
            "file_id": file_id
        })

    def request_history(self, target: str = "ALL") -> bool:
        if not self.is_connected or not self.sock:
            return False
        return send_json(self.sock, {
            "type": MessageType.GET_HISTORY,
            "target": target
        })


# --- CLI Client Runner (For terminal demonstration or automated testing) ---

def run_cli_client(host: str, port: int, username: Optional[str] = None):
    print("=" * 65)
    print("    NetworkChat - Terminal CLI Client")
    print("    Demonstrating TCP Socket Communication without GUI")
    print("=" * 65)

    client = NetworkClient()

    # Define callbacks for CLI output
    client.on_login_success = lambda u, online: print(f"\n[LOGIN SUCCESS] Welcome {u}! Online users: {online}\n> ", end="")
    client.on_login_failed = lambda err: print(f"\n[LOGIN FAILED] {err}\n> ", end="")
    client.on_chat_message = lambda m: print(f"\n[{m.get('timestamp')}] {m.get('sender')}: {m.get('content')}\n> ", end="")
    client.on_private_message = lambda m: print(f"\n[PRIVATE] [{m.get('timestamp')}] {m.get('sender')} -> {m.get('receiver')}: {m.get('content')}\n> ", end="")
    client.on_user_connected = lambda u, online: print(f"\n[NOTICE] User '{u}' entered the chat. Active: {online}\n> ", end="")
    client.on_user_disconnected = lambda u, online: print(f"\n[NOTICE] User '{u}' left the chat. Active: {online}\n> ", end="")
    client.on_file_transfer = lambda m: print(f"\n[FILE RECEIVED] From {m.get('sender')}: {m.get('file_name')} ({m.get('file_size')} bytes, id: {m.get('file_id')})\n> ", end="")
    client.on_disconnected = lambda: print("\n[DISCONNECTED] Connection with server ended.")

    print(f"Connecting to {host}:{port}...")
    ok, msg = client.connect(host, port)
    if not ok:
        print(f"[ERROR] {msg}")
        return

    print(f"[OK] {msg}")

    # Prompt login or registration
    print("\nCommands:")
    print("  /register <user> <pass>")
    print("  /login <user> <pass>")
    print("  /msg <user> <text>  (Send private message)")
    print("  /file <user|ALL> <path> (Send file)")
    print("  /history            (View group history)")
    print("  /quit               (Exit)")
    print("  Or just type a message to send to the Group Chat.\n")

    try:
        while client.is_connected:
            line = input("> ").strip()
            if not line:
                continue
            if line == "/quit":
                break
            elif line.startswith("/register "):
                parts = line.split(" ", 2)
                if len(parts) >= 3:
                    client.register(parts[1], parts[2])
                else:
                    print("Usage: /register <username> <password>")
            elif line.startswith("/login "):
                parts = line.split(" ", 2)
                if len(parts) >= 3:
                    client.login(parts[1], parts[2])
                else:
                    print("Usage: /login <username> <password>")
            elif line.startswith("/msg "):
                parts = line.split(" ", 2)
                if len(parts) >= 3:
                    client.send_private_message(parts[1], parts[2])
                else:
                    print("Usage: /msg <username> <message>")
            elif line.startswith("/file "):
                parts = line.split(" ", 2)
                if len(parts) >= 3:
                    ok, res = client.send_file(parts[1], parts[2])
                    print(f"[{'OK' if ok else 'FAIL'}] {res}")
                else:
                    print("Usage: /file <ALL|username> <filepath>")
            elif line == "/history":
                client.request_history("ALL")
            else:
                client.send_chat_message(line)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        client.disconnect()
        print("\nExiting CLI Client.")


def main():
    parser = argparse.ArgumentParser(description="NetworkChat Client")
    parser.add_argument("--server", type=str, default="127.0.0.1", help="Server IP (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8888, help="Server Port (default: 8888)")
    parser.add_argument("--cli", action="store_true", help="Force command-line interface mode")
    args = parser.parse_args()

    # Try launching GUI unless --cli requested
    if not args.cli:
        try:
            from client.gui import main_gui
            main_gui(default_server=args.server, default_port=args.port)
            return
        except (ImportError, Exception) as e:
            print(f"[Notice] Desktop GUI could not be initialized ({e}). Falling back to Terminal CLI mode.")

    run_cli_client(args.server, args.port)


if __name__ == "__main__":
    main()
