"""
NetworkChat - Server Database Module (SQLite)
==============================================
Provides persistent storage for users, chat message history, and file transfers.
Thread-safe implementation with connection locking.
"""

import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from server.config import DATABASE_FILE
from shared.utils import hash_password, verify_password, get_current_timestamp


class DatabaseManager:
    """
    Manages SQLite database operations with thread-safe serialization.
    """

    def __init__(self, db_path: Path = DATABASE_FILE):
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self):
        """Initializes tables and indexes if they do not exist."""
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()

            # 1. USERS Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            # 2. MESSAGES Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    receiver TEXT NOT NULL,
                    message TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)

            # 3. FILES Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id TEXT PRIMARY KEY,
                    sender TEXT NOT NULL,
                    receiver TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    file_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)

            # Indexes for faster chat history retrieval
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_receiver ON messages (receiver)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_sender ON messages (sender)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_time ON messages (timestamp)")

            conn.commit()
            conn.close()

    # --- User Authentication ---

    def register_user(self, username: str, password_plain: str) -> Tuple[bool, str]:
        """
        Registers a new user with a hashed password.
        Returns (success: bool, message: str)
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                # Check existence
                cursor.execute("SELECT id FROM users WHERE username = ?", (username.strip(),))
                if cursor.fetchone():
                    return False, f"Username '{username}' is already registered."

                pwd_hash = hash_password(password_plain)
                created_at = get_current_timestamp()

                cursor.execute(
                    "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                    (username.strip(), pwd_hash, created_at)
                )
                conn.commit()
                return True, "Registration successful. You may now log in."
            except Exception as e:
                return False, f"Database error during registration: {str(e)}"
            finally:
                conn.close()

    def authenticate_user(self, username: str, password_plain: str) -> Tuple[bool, str]:
        """
        Authenticates a user against the stored password hash.
        Returns (success: bool, message: str)
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "SELECT password_hash FROM users WHERE username = ?",
                    (username.strip(),)
                )
                row = cursor.fetchone()
                if not row:
                    return False, "Username not found. Please register first."

                stored_hash = row["password_hash"]
                if verify_password(stored_hash, password_plain):
                    return True, "Authentication successful."
                else:
                    return False, "Invalid password. Please try again."
            except Exception as e:
                return False, f"Authentication error: {str(e)}"
            finally:
                conn.close()

    # --- Chat Messages ---

    def save_message(self, sender: str, receiver: str, message: str, message_type: str, timestamp: str = None) -> int:
        """
        Stores a chat message (Group or Private) in SQLite.
        """
        if timestamp is None:
            timestamp = get_current_timestamp()

        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO messages (sender, receiver, message, message_type, timestamp)
                VALUES (?, ?, ?, ?, ?)
                """,
                (sender, receiver, message, message_type, timestamp)
            )
            msg_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return msg_id

    def get_chat_history(self, target: str, current_user: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Fetches historic messages:
        - If target == 'ALL': fetches group chat messages
        - If target == username: fetches 1-on-1 private messages between current_user and target
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                if target == "ALL":
                    cursor.execute(
                        """
                        SELECT id, sender, receiver, message, message_type, timestamp
                        FROM messages
                        WHERE receiver = 'ALL'
                        ORDER BY id DESC LIMIT ?
                        """,
                        (limit,)
                    )
                else:
                    cursor.execute(
                        """
                        SELECT id, sender, receiver, message, message_type, timestamp
                        FROM messages
                        WHERE (sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?)
                        ORDER BY id DESC LIMIT ?
                        """,
                        (current_user, target, target, current_user, limit)
                    )
                rows = cursor.fetchall()
                # Return in chronological order
                results = [dict(r) for r in reversed(rows)]
                return results
            finally:
                conn.close()

    # --- File Tracking ---

    def save_file_record(self, file_id: str, sender: str, receiver: str,
                         file_name: str, file_path: str, file_size: int,
                         file_type: str, timestamp: str = None) -> bool:
        """
        Stores metadata for an uploaded file.
        """
        if timestamp is None:
            timestamp = get_current_timestamp()

        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO files (id, sender, receiver, file_name, file_path, file_size, file_type, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (file_id, sender, receiver, file_name, str(file_path), file_size, file_type, timestamp)
                )
                conn.commit()
                return True
            except Exception as e:
                print(f"[DB Error] Failed to save file record: {e}")
                return False
            finally:
                conn.close()

    def get_file_record(self, file_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves file metadata by ID.
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT * FROM files WHERE id = ?", (file_id,))
                row = cursor.fetchone()
                return dict(row) if row else None
            finally:
                conn.close()
