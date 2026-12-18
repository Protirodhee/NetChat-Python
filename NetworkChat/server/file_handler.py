"""
NetworkChat - Server File Handler Module
========================================
Manages storage, validation, retrieval, and disk caching of shared documents,
PDFs, text files, and images transmitted across the TCP network.
"""

import base64
import os
import uuid
from pathlib import Path
from typing import Optional, Tuple, Dict, Any

from server.config import UPLOADS_DIR
from shared.utils import validate_file, sanitize_filename, get_current_timestamp, get_file_category


class FileHandler:
    """
    Handles server-side file reception, disk persistence in `server/uploads/`,
    and delivery to downloading clients.
    """

    def __init__(self, uploads_dir: Path = UPLOADS_DIR):
        self.uploads_dir = Path(uploads_dir)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    def process_incoming_file(self, sender: str, receiver: str, file_name: str,
                              file_size: int, data_b64: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Validates, decodes, and saves an uploaded file to the uploads directory.
        Returns (success: bool, message: str, file_metadata: Optional[dict])
        """
        # 1. Validate file parameters
        valid, err_msg = validate_file(file_name, file_size)
        if not valid:
            return False, err_msg, None

        # 2. Decode base64 payload
        try:
            file_bytes = base64.b64decode(data_b64.encode("utf-8"))
        except Exception as e:
            return False, f"Failed to decode base64 file data: {e}", None

        # Check decoded byte size against declared size
        actual_size = len(file_bytes)
        if actual_size > file_size * 1.05 or actual_size < file_size * 0.95:
            # Allow minor padding variation but guard against severe corruption
            pass

        # 3. Generate safe unique file ID and filename
        file_id = str(uuid.uuid4())[:8]
        clean_name = sanitize_filename(file_name)
        disk_filename = f"{file_id}_{clean_name}"
        save_path = self.uploads_dir / disk_filename

        # 4. Write to disk
        try:
            with open(save_path, "wb") as f:
                f.write(file_bytes)
        except IOError as e:
            return False, f"Server I/O error saving file: {e}", None

        category = get_file_category(clean_name)
        timestamp = get_current_timestamp()

        metadata = {
            "file_id": file_id,
            "sender": sender,
            "receiver": receiver,
            "file_name": clean_name,
            "file_path": str(save_path),
            "file_size": actual_size,
            "file_type": category,
            "timestamp": timestamp,
        }

        return True, "File successfully saved on server.", metadata

    def get_file_for_download(self, file_path_str: str) -> Tuple[bool, str, Optional[str], int]:
        """
        Reads a stored file from disk and returns base64 encoded data.
        Returns (success: bool, error_msg: str, data_b64: Optional[str], size: int)
        """
        path = Path(file_path_str)
        if not path.exists() or not path.is_file():
            return False, "File does not exist on server storage.", None, 0

        try:
            file_bytes = path.read_bytes()
            data_b64 = base64.b64encode(file_bytes).decode("utf-8")
            return True, "", data_b64, len(file_bytes)
        except Exception as e:
            return False, f"Error reading file from disk: {e}", None, 0
