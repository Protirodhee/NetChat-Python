"""
NetworkChat - Client Handler Thread Module
==========================================
Handles an individual TCP client connection in a dedicated thread.
Implements the protocol dispatching loop, authentication, message routing,
file reception, and clean disconnection cleanup.
"""

import socket
import threading
from typing import Any, Dict, Optional, TYPE_CHECKING

from shared.protocol import MessageType, send_json, receive_json
from shared.utils import validate_username, validate_password, get_current_timestamp

if TYPE_CHECKING:
    from server.server import ChatServer


class ClientHandler(threading.Thread):
    """
    Dedicated worker thread managing TCP communication with a single client.
    """

    def __init__(self, client_socket: socket.socket, client_address: tuple, server: "ChatServer"):
        super().__init__(daemon=True)
        self.sock = client_socket
        self.address = client_address
        self.server = server
        self.username: Optional[str] = None
        self.is_running = True

    def run(self):
        """Main listening loop for this client socket."""
        self.server.log_info(f"Worker thread started for {self.address[0]}:{self.address[1]}")
        try:
            while self.is_running:
                packet = receive_json(self.sock)
                if packet is None:
                    # Remote peer closed connection or socket error occurred
                    break
                self.dispatch_message(packet)
        except Exception as e:
            self.server.log_error(f"Exception in client loop for {self.username or self.address}: {e}")
        finally:
            self.cleanup()

    def send_msg(self, payload: Dict[str, Any]) -> bool:
        """Sends a JSON-framed packet to this client."""
        return send_json(self.sock, payload)

    def dispatch_message(self, msg: Dict[str, Any]):
        """Dispatches an incoming message packet according to its type."""
        msg_type = msg.get("type")

        # 1. Unauthenticated requests
        if msg_type == MessageType.REGISTER:
            self.handle_register(msg)
        elif msg_type == MessageType.LOGIN:
            self.handle_login(msg)
        elif msg_type == MessageType.HEARTBEAT:
            self.send_msg({"type": MessageType.HEARTBEAT_ACK, "timestamp": get_current_timestamp()})
        
        # 2. Authenticated requests only
        elif not self.username:
            self.send_msg({
                "type": MessageType.ERROR,
                "message": "Authentication required. Please log in first."
            })
        elif msg_type == MessageType.CHAT_MESSAGE:
            self.handle_chat_message(msg)
        elif msg_type == MessageType.PRIVATE_MESSAGE:
            self.handle_private_message(msg)
        elif msg_type == MessageType.FILE_TRANSFER:
            self.handle_file_transfer(msg)
        elif msg_type == MessageType.FILE_REQUEST:
            self.handle_file_request(msg)
        elif msg_type == MessageType.GET_HISTORY:
            self.handle_get_history(msg)
        elif msg_type == MessageType.LOGOUT:
            self.is_running = False
            try:
                self.sock.close()
            except Exception:
                pass
        else:
            self.server.log_warning(f"Unknown message type received from {self.username}: {msg_type}")

    # --- Handlers ---

    def handle_register(self, msg: Dict[str, Any]):
        username = msg.get("username", "").strip()
        password = msg.get("password", "")

        val_u, err_u = validate_username(username)
        if not val_u:
            self.send_msg({"type": MessageType.REGISTER_FAILED, "message": err_u})
            return

        val_p, err_p = validate_password(password)
        if not val_p:
            self.send_msg({"type": MessageType.REGISTER_FAILED, "message": err_p})
            return

        success, db_msg = self.server.db.register_user(username, password)
        if success:
            self.server.log_info(f"New user registered: '{username}' from {self.address}")
            self.send_msg({"type": MessageType.REGISTER_SUCCESS, "message": db_msg})
        else:
            self.send_msg({"type": MessageType.REGISTER_FAILED, "message": db_msg})

    def handle_login(self, msg: Dict[str, Any]):
        username = msg.get("username", "").strip()
        password = msg.get("password", "")

        success, auth_msg = self.server.db.authenticate_user(username, password)
        if not success:
            self.server.log_warning(f"Failed login attempt for '{username}' from {self.address}: {auth_msg}")
            self.send_msg({"type": MessageType.LOGIN_FAILED, "message": auth_msg})
            return

        # Check if already connected elsewhere
        with self.server.clients_lock:
            if username in self.server.online_clients:
                self.send_msg({
                    "type": MessageType.LOGIN_FAILED,
                    "message": f"User '{username}' is already logged in from another session."
                })
                return

            self.username = username
            self.server.online_clients[username] = self

        self.server.log_info(f"User authenticated: '{username}' from {self.address}")

        # Send login success with current online roster
        online_list = self.server.get_online_usernames()
        self.send_msg({
            "type": MessageType.LOGIN_SUCCESS,
            "username": username,
            "online_users": online_list,
            "timestamp": get_current_timestamp()
        })

        # Broadcast to all other clients that this user has connected
        self.server.broadcast({
            "type": MessageType.USER_CONNECTED,
            "username": username,
            "online_users": online_list,
            "timestamp": get_current_timestamp()
        }, exclude_user=username)

    def handle_chat_message(self, msg: Dict[str, Any]):
        content = msg.get("content", "").strip()
        if not content:
            return

        timestamp = get_current_timestamp()
        # Save group message to SQLite
        self.server.db.save_message(
            sender=self.username,
            receiver="ALL",
            message=content,
            message_type="TEXT",
            timestamp=timestamp
        )

        self.server.log_chat(f"[{self.username} -> ALL]: {content[:80]}")

        # Broadcast to all connected clients
        broadcast_payload = {
            "type": MessageType.CHAT_MESSAGE,
            "sender": self.username,
            "content": content,
            "timestamp": timestamp
        }
        self.server.broadcast(broadcast_payload)

    def handle_private_message(self, msg: Dict[str, Any]):
        target = msg.get("receiver", "").strip()
        content = msg.get("content", "").strip()

        if not target or not content:
            return

        timestamp = get_current_timestamp()

        # Save to SQLite
        self.server.db.save_message(
            sender=self.username,
            receiver=target,
            message=content,
            message_type="PRIVATE_TEXT",
            timestamp=timestamp
        )

        self.server.log_chat(f"[{self.username} -> {target}] (PRIVATE): {content[:80]}")

        payload = {
            "type": MessageType.PRIVATE_MESSAGE,
            "sender": self.username,
            "receiver": target,
            "content": content,
            "timestamp": timestamp
        }

        # Deliver to target if online
        target_client = self.server.get_client(target)
        if target_client:
            target_client.send_msg(payload)

        # Echo back to sender so their private chat window confirms delivery
        self.send_msg(payload)

    def handle_file_transfer(self, msg: Dict[str, Any]):
        receiver = msg.get("receiver", "ALL")
        file_name = msg.get("file_name", "")
        file_size = msg.get("file_size", 0)
        data_b64 = msg.get("data_b64", "")

        self.server.log_info(f"File transfer incoming from '{self.username}': '{file_name}' ({file_size} bytes) for '{receiver}'")

        success, status_msg, metadata = self.server.file_handler.process_incoming_file(
            sender=self.username,
            receiver=receiver,
            file_name=file_name,
            file_size=file_size,
            data_b64=data_b64
        )

        if not success:
            self.send_msg({
                "type": MessageType.ERROR,
                "message": f"File upload failed: {status_msg}"
            })
            return

        # Record in DB files table
        self.server.db.save_file_record(
            file_id=metadata["file_id"],
            sender=self.username,
            receiver=receiver,
            file_name=metadata["file_name"],
            file_path=metadata["file_path"],
            file_size=metadata["file_size"],
            file_type=metadata["file_type"],
            timestamp=metadata["timestamp"]
        )

        # Record file event in messages table for chat history
        self.server.db.save_message(
            sender=self.username,
            receiver=receiver,
            message=f"[FILE:{metadata['file_id']}:{metadata['file_name']}:{metadata['file_size']}:{metadata['file_type']}]",
            message_type="FILE",
            timestamp=metadata["timestamp"]
        )

        transfer_packet = {
            "type": MessageType.FILE_TRANSFER,
            "file_id": metadata["file_id"],
            "sender": self.username,
            "receiver": receiver,
            "file_name": metadata["file_name"],
            "file_size": metadata["file_size"],
            "file_type": metadata["file_type"],
            "timestamp": metadata["timestamp"]
        }

        if receiver == "ALL":
            self.server.broadcast(transfer_packet)
        else:
            target_client = self.server.get_client(receiver)
            if target_client:
                target_client.send_msg(transfer_packet)
            # Echo to sender
            self.send_msg(transfer_packet)

    def handle_file_request(self, msg: Dict[str, Any]):
        """Client wants to download a specific file."""
        file_id = msg.get("file_id", "")
        record = self.server.db.get_file_record(file_id)
        if not record:
            self.send_msg({
                "type": MessageType.ERROR,
                "message": f"Requested file '{file_id}' not found on server."
            })
            return

        success, err, data_b64, size = self.server.file_handler.get_file_for_download(record["file_path"])
        if not success:
            self.send_msg({
                "type": MessageType.ERROR,
                "message": err
            })
            return

        self.server.log_info(f"Delivering file '{record['file_name']}' to '{self.username}'")
        self.send_msg({
            "type": MessageType.FILE_RESPONSE,
            "file_id": file_id,
            "file_name": record["file_name"],
            "file_size": size,
            "file_type": record["file_type"],
            "data_b64": data_b64,
            "timestamp": get_current_timestamp()
        })

    def handle_get_history(self, msg: Dict[str, Any]):
        target = msg.get("target", "ALL")
        history = self.server.db.get_chat_history(target, self.username)
        self.send_msg({
            "type": MessageType.HISTORY_RESPONSE,
            "target": target,
            "messages": history
        })

    def cleanup(self):
        """Closes socket and removes user from active registries."""
        self.is_running = False
        try:
            self.sock.close()
        except Exception:
            pass

        if self.username:
            with self.server.clients_lock:
                if self.username in self.server.online_clients:
                    del self.server.online_clients[self.username]

            self.server.log_info(f"User disconnected: '{self.username}' ({self.address})")

            # Broadcast departure to remaining users
            online_list = self.server.get_online_usernames()
            self.server.broadcast({
                "type": MessageType.USER_DISCONNECTED,
                "username": self.username,
                "online_users": online_list,
                "timestamp": get_current_timestamp()
            })
        else:
            self.server.log_info(f"Unauthenticated client disconnected: {self.address}")
