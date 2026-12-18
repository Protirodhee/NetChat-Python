"""
NetworkChat - Communication Protocol Module
============================================
Computer Networks Subject Project: TCP/IP Client-Server Architecture

This module implements:
1. Length-Prefixed Framing Protocol over TCP byte-streams:
   TCP is a byte-stream transport layer protocol (Layer 4 in OSI).
   It does NOT preserve application-layer message boundaries.
   To solve TCP stream coalescence and fragmentation (sticky/split packets),
   every message starts with a 4-byte big-endian unsigned integer (network byte order)
   denoting the length of the upcoming payload.

   Header Format:
   +-----------------------+------------------------------------------+
   | Payload Length (4B)   | Variable Length Payload (JSON / Binary)  |
   | [struct: '!I' (uint32)]| (UTF-8 encoded JSON or binary data)      |
   +-----------------------+------------------------------------------+

2. Standard Message Types & Schema Validation.
"""

import json
import struct
import socket
from typing import Any, Dict, Optional, Tuple

# Framing Constants
HEADER_SIZE = 4  # 4 bytes for uint32 (can represent up to 4,294,967,295 bytes)
HEADER_FORMAT = "!I"  # Network byte order (big-endian), unsigned 32-bit int
MAX_PACKET_SIZE = 50 * 1024 * 1024  # 50 MB safety ceiling to prevent memory exhaustion

# Protocol Message Types
class MessageType:
    REGISTER = "REGISTER"
    REGISTER_SUCCESS = "REGISTER_SUCCESS"
    REGISTER_FAILED = "REGISTER_FAILED"

    LOGIN = "LOGIN"
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"

    LOGOUT = "LOGOUT"

    CHAT_MESSAGE = "CHAT_MESSAGE"          # Public / Group message
    PRIVATE_MESSAGE = "PRIVATE_MESSAGE"    # 1-on-1 private message

    USER_CONNECTED = "USER_CONNECTED"      # Broadcast: new user joined
    USER_DISCONNECTED = "USER_DISCONNECTED" # Broadcast: user left
    ONLINE_USERS = "ONLINE_USERS"          # List of active usernames

    FILE_TRANSFER = "FILE_TRANSFER"        # File broadcast / direct transfer
    FILE_REQUEST = "FILE_REQUEST"          # Request file download from server
    FILE_RESPONSE = "FILE_RESPONSE"        # Server sending requested file

    GET_HISTORY = "GET_HISTORY"            # Fetch chat history
    HISTORY_RESPONSE = "HISTORY_RESPONSE"  # Historic messages

    HEARTBEAT = "HEARTBEAT"                # Keepalive / ping
    HEARTBEAT_ACK = "HEARTBEAT_ACK"

    ERROR = "ERROR"


def send_packet(sock: socket.socket, data: bytes) -> bool:
    """
    Sends raw bytes over a TCP socket using length-prefixed framing.
    Uses sock.sendall() to guarantee complete transmission across TCP windows.
    """
    try:
        length = len(data)
        if length > MAX_PACKET_SIZE:
            raise ValueError(f"Payload exceeds MAX_PACKET_SIZE ({length} > {MAX_PACKET_SIZE})")
        
        # Pack 4-byte big-endian header
        header = struct.pack(HEADER_FORMAT, length)
        # Send header followed immediately by payload
        sock.sendall(header + data)
        return True
    except (socket.error, BrokenPipeError, ConnectionResetError) as e:
        return False


def receive_exact(sock: socket.socket, num_bytes: int) -> Optional[bytes]:
    """
    Reads exactly `num_bytes` from the TCP socket buffer.
    Loops until the entire requested byte count is received or socket is closed.
    This is CRITICAL in socket programming because sock.recv(N) may return fewer than N bytes.
    """
    buffer = bytearray()
    while len(buffer) < num_bytes:
        try:
            chunk = sock.recv(num_bytes - len(buffer))
            if not chunk:
                # Socket was closed by remote peer
                return None
            buffer.extend(chunk)
        except (socket.timeout, BlockingIOError):
            continue
        except (socket.error, ConnectionResetError, BrokenPipeError):
            return None
    return bytes(buffer)


def receive_packet(sock: socket.socket) -> Optional[bytes]:
    """
    Receives a single complete packet from the TCP socket:
    1. Reads 4-byte length prefix.
    2. Reads payload of that exact length.
    Returns None if the connection was terminated.
    """
    header = receive_exact(sock, HEADER_SIZE)
    if not header:
        return None
    
    (payload_length,) = struct.unpack(HEADER_FORMAT, header)
    if payload_length > MAX_PACKET_SIZE:
        raise ValueError(f"Received payload length {payload_length} exceeds limit")
    
    return receive_exact(sock, payload_length)


def send_json(sock: socket.socket, payload: Dict[str, Any]) -> bool:
    """
    Serializes a Python dictionary to JSON, encodes to UTF-8, and sends with framing.
    """
    try:
        data = json.dumps(payload).encode("utf-8")
        return send_packet(sock, data)
    except Exception:
        return False


def receive_json(sock: socket.socket) -> Optional[Dict[str, Any]]:
    """
    Receives a framed packet and deserializes it from UTF-8 JSON.
    Returns None on disconnect or error.
    """
    raw_data = receive_packet(sock)
    if raw_data is None:
        return None
    try:
        decoded = raw_data.decode("utf-8")
        return json.loads(decoded)
    except Exception:
        return None
