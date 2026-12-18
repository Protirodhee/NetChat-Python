"""
NetworkChat - Shared Utilities Module
======================================
Provides cryptographic password hashing, validation helpers,
and formatting utilities for both Client and Server.
"""

import hashlib
import hmac
import os
import re
from datetime import datetime
from typing import Tuple

# Allowed file extensions for secure file sharing
ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".txt", ".rtf",
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".zip", ".csv", ".json", ".md"
}

# Maximum file size allowed across network (e.g. 25 Megabytes)
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024


def hash_password(password: str, salt: bytes = None) -> str:
    """
    Hashes a password using PBKDF2-HMAC-SHA256 with 100,000 iterations and salt.
    Format returned: salt_hex$hash_hex
    """
    if salt is None:
        salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"{salt.hex()}${hashed.hex()}"


def verify_password(stored_hash: str, password_attempt: str) -> bool:
    """
    Verifies a password against the stored salt$hash string using constant-time comparison.
    """
    try:
        salt_hex, hash_hex = stored_hash.split("$")
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
        attempt_hash = hashlib.pbkdf2_hmac("sha256", password_attempt.encode("utf-8"), salt, 100000)
        return hmac.compare_digest(expected_hash, attempt_hash)
    except Exception:
        return False


def validate_username(username: str) -> Tuple[bool, str]:
    """
    Validates username: 3-20 alphanumeric characters, underscores, or hyphens.
    """
    if not username or len(username.strip()) < 3:
        return False, "Username must be at least 3 characters long."
    if len(username) > 20:
        return False, "Username cannot exceed 20 characters."
    if not re.match(r"^[a-zA-Z0-9_-]+$", username):
        return False, "Username may only contain letters, numbers, hyphens, and underscores."
    if username.upper() in {"SERVER", "ALL", "GROUP", "SYSTEM", "ADMIN"}:
        return False, f"Username '{username}' is reserved."
    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """
    Validates password complexity.
    """
    if not password or len(password) < 4:
        return False, "Password must be at least 4 characters long."
    if len(password) > 64:
        return False, "Password cannot exceed 64 characters."
    return True, ""


def validate_file(file_name: str, file_size: int) -> Tuple[bool, str]:
    """
    Validates filename extension and size limit.
    """
    if not file_name or "." not in file_name:
        return False, "File must have a valid extension."
    
    ext = os.path.splitext(file_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
    
    if file_size <= 0:
        return False, "File is empty (0 bytes)."
    
    if file_size > MAX_FILE_SIZE_BYTES:
        return False, f"File size ({format_size(file_size)}) exceeds limit ({format_size(MAX_FILE_SIZE_BYTES)})."
        
    return True, ""


def sanitize_filename(filename: str) -> str:
    """
    Strips directory paths and dangerous characters from a filename.
    """
    basename = os.path.basename(filename)
    clean = re.sub(r'[^a-zA-Z0-9_.-]', '_', basename)
    return clean[:120]


def format_size(size_bytes: int) -> str:
    """
    Converts bytes into human-readable string (KB, MB, GB).
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}" if unit != 'B' else f"{int(size_bytes)} B"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def get_current_timestamp() -> str:
    """
    Returns ISO-like readable timestamp: YYYY-MM-DD HH:MM:SS
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_file_category(filename: str) -> str:
    """
    Categorizes file for UI rendering: 'pdf', 'image', 'document', 'text', 'archive', 'other'
    """
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return "pdf"
    elif ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
        return "image"
    elif ext in [".doc", ".docx", ".rtf"]:
        return "document"
    elif ext in [".txt", ".md", ".json", ".csv"]:
        return "text"
    elif ext in [".zip", ".tar", ".gz"]:
        return "archive"
    return "other"
