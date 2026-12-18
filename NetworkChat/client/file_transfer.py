"""
NetworkChat - Client File Transfer Helper
=========================================
Handles local file reading, base64 encoding, destination writing,
and file validation on the client side.
"""

import base64
import os
from pathlib import Path
from typing import Optional, Tuple, Callable, Dict, Any

from shared.utils import validate_file, sanitize_filename, format_size, get_file_category


class ClientFileTransfer:
    """
    Client-side file preparation, transmission encoding, and download saving.
    """

    @staticmethod
    def prepare_file_for_upload(file_path: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Reads a local file, validates size/type, and encodes to base64.
        Returns (success: bool, message: str, payload: Optional[dict])
        """
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            return False, "Selected file does not exist.", None

        file_name = path.name
        file_size = path.stat().st_size

        is_valid, err_msg = validate_file(file_name, file_size)
        if not is_valid:
            return False, err_msg, None

        try:
            file_bytes = path.read_bytes()
            data_b64 = base64.b64encode(file_bytes).decode("utf-8")
            file_type = get_file_category(file_name)

            payload = {
                "file_name": file_name,
                "file_size": file_size,
                "file_type": file_type,
                "data_b64": data_b64,
            }
            return True, "File prepared successfully.", payload

        except Exception as e:
            return False, f"Failed to read file from disk: {e}", None

    @staticmethod
    def save_downloaded_file(save_destination_path: str, data_b64: str) -> Tuple[bool, str]:
        """
        Decodes received base64 data and saves it to the target disk path.
        """
        try:
            dest = Path(save_destination_path)
            dest.parent.mkdir(parents=True, exist_ok=True)

            file_bytes = base64.b64decode(data_b64.encode("utf-8"))
            dest.write_bytes(file_bytes)
            return True, f"File successfully saved to:\n{dest}"
        except Exception as e:
            return False, f"Failed to save downloaded file: {e}"
