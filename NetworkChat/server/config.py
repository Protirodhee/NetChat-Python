"""
NetworkChat - Server Configuration
==================================
Settings and parameters for the TCP Socket Server.
"""

import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
SERVER_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
UPLOADS_DIR = SERVER_DIR / "uploads"

# Ensure runtime directories exist
DATABASE_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

# Database Configuration
DATABASE_FILE = DATABASE_DIR / "network_chat.db"

# TCP Network Configuration
# Default to binding all interfaces for local network and multi-machine testing
HOST = "0.0.0.0"
PORT = 8888

# Socket Parameters
SOCKET_BACKLOG = 50          # Maximum queued pending TCP connections (SYN queue)
SOCKET_TIMEOUT = None        # Blocking mode for client threads
BUFFER_SIZE = 64 * 1024      # 64 KB recv buffer
MAX_CLIENTS = 100            # Concurrency limit

# Logging
VERBOSE_LOGS = True
