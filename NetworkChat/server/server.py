"""
NetworkChat - Main TCP Socket Server
====================================
Core multi-threaded TCP server handling concurrent client connections,
message broadcasting, user registry, database transactions, and file distribution.

Computer Networks Subject Demonstration:
- Layer 4: TCP Protocol (Reliable byte-stream, connection-oriented)
- Socket Lifecycle: socket() -> bind() -> listen() -> accept() -> recv()/sendall() -> close()
- Concurrency: Thread-per-client model for simultaneous connections
- Framing: Length-prefixed protocol to guarantee message boundary integrity
"""

import argparse
import os
import signal
import socket
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Ensure project root is in Python sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.config import HOST, PORT, SOCKET_BACKLOG
from server.database import DatabaseManager
from server.file_handler import FileHandler
from server.client_handler import ClientHandler
from shared.utils import get_current_timestamp

# ANSI Color codes for professional terminal logs
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    RESET = '\033[0m'


class ChatServer:
    """
    Central TCP Socket Server for NetworkChat.
    """

    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.is_running = False

        # Thread-safe client registry: username -> ClientHandler instance
        self.online_clients: Dict[str, ClientHandler] = {}
        self.clients_lock = threading.Lock()

        # Database and file services
        self.db = DatabaseManager()
        self.file_handler = FileHandler()

    def _log(self, tag: str, message: str, color: str = Colors.RESET):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"{Colors.BOLD}[{timestamp}]{Colors.RESET} {color}[{tag}]{Colors.RESET} {message}")

    def log_info(self, msg: str):
        self._log("INFO", msg, Colors.GREEN)

    def log_chat(self, msg: str):
        self._log("CHAT", msg, Colors.CYAN)

    def log_warning(self, msg: str):
        self._log("WARN", msg, Colors.YELLOW)

    def log_error(self, msg: str):
        self._log("ERROR", msg, Colors.RED)

    def get_client(self, username: str) -> Optional[ClientHandler]:
        """Looks up an active client handler by username."""
        with self.clients_lock:
            return self.online_clients.get(username)

    def get_online_usernames(self) -> List[str]:
        """Returns snapshot list of currently logged in usernames."""
        with self.clients_lock:
            return sorted(list(self.online_clients.keys()))

    def broadcast(self, payload: dict, exclude_user: Optional[str] = None):
        """
        Broadcasts a packet to all connected authenticated clients.
        Optional: exclude a specific username (e.g. the original sender).
        """
        with self.clients_lock:
            clients_snapshot = list(self.online_clients.items())

        for username, client in clients_snapshot:
            if exclude_user and username == exclude_user:
                continue
            try:
                client.send_msg(payload)
            except Exception as e:
                self.log_warning(f"Failed to broadcast to {username}: {e}")

    def start(self):
        """Initializes TCP listening socket and accepts incoming connections."""
        try:
            # 1. Create TCP socket (AF_INET = IPv4, SOCK_STREAM = TCP)
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            
            # 2. Allow port reuse immediately after restart (prevents TIME_WAIT bind errors)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            # 3. Bind to specified Host IP and Port
            self.server_socket.bind((self.host, self.port))

            # 4. Listen for incoming TCP connection handshakes (SYN backlog)
            self.server_socket.listen(SOCKET_BACKLOG)
            self.is_running = True

            print("\n" + "=" * 65)
            print(f"{Colors.BOLD}{Colors.CYAN}    NetworkChat - TCP Socket Server v1.0{Colors.RESET}")
            print(f"    Computer Networks Laboratory Project")
            print("=" * 65)
            self.log_info(f"Server bound to: {self.host}:{self.port}")
            self.log_info(f"Max queued backlog: {SOCKET_BACKLOG}")
            self.log_info(f"SQLite DB initialized: {self.db.db_path}")
            self.log_info(f"Uploads storage: {self.file_handler.uploads_dir}")
            self.log_info("Ready to accept incoming client TCP connections...\n")

            while self.is_running:
                try:
                    # Blocking call waiting for client 3-way handshake completion
                    client_sock, client_addr = self.server_socket.accept()
                    self.log_info(f"TCP Connection established from: {client_addr[0]}:{client_addr[1]}")

                    # Spawn dedicated worker thread for each client
                    handler = ClientHandler(client_sock, client_addr, self)
                    handler.start()

                except socket.timeout:
                    continue
                except OSError:
                    # Raised when socket is closed during shutdown
                    break

        except Exception as e:
            self.log_error(f"Fatal server socket error: {e}")
        finally:
            self.stop()

    def stop(self):
        """Gracefully terminates server, closes sockets, and notifies clients."""
        if not self.is_running:
            return

        self.log_warning("Initiating server graceful shutdown...")
        self.is_running = False

        # Close all active client connections
        with self.clients_lock:
            for username, client in list(self.online_clients.items()):
                try:
                    client.sock.close()
                except Exception:
                    pass
            self.online_clients.clear()

        # Close main listening socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass

        self.log_info("Server stopped cleanly. Goodbye.")


def main():
    parser = argparse.ArgumentParser(description="NetworkChat TCP Socket Server")
    parser.add_argument("--host", type=str, default=HOST, help="Host IP to bind (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=PORT, help="Port number (default: 8888)")
    args = parser.parse_args()

    server = ChatServer(host=args.host, port=args.port)

    # Handle Ctrl+C cleanly
    def signal_handler(sig, frame):
        print("\n[SIGINT] Interrupt received. Shutting down server...")
        server.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    server.start()


if __name__ == "__main__":
    main()
