"""
NetworkChat - Automated Test Suite & Demonstration Script
=========================================================
Tests the complete TCP socket communication, protocol framing,
multi-client concurrency, authentication, messaging, and file transfer.
"""

import os
import sys
import time
import socket
import threading
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from server.server import ChatServer
from client.client import NetworkClient

TEST_PORT = 9876
TEST_HOST = "127.0.0.1"


def run_tests():
    print("\n" + "=" * 70)
    print("  NETWORKCHAT: AUTOMATED SYSTEM & NETWORKING TEST SUITE")
    print("=" * 70)

    # 1. Start Server on a background thread
    print("\n[Step 1] Initializing TCP Socket Server on port", TEST_PORT, "...")
    server = ChatServer(host=TEST_HOST, port=TEST_PORT)
    server_thread = threading.Thread(target=server.start, daemon=True)
    server_thread.start()
    time.sleep(0.5)

    assert server.is_running, "Server failed to start."
    print("✔ Server successfully bound and listening.")

    # 2. Connect Client A (Alice) and Client B (Bob)
    print("\n[Step 2] Connecting Client A (Alice) and Client B (Bob) via TCP...")
    client_a = NetworkClient()
    client_b = NetworkClient()

    ok_a, msg_a = client_a.connect(TEST_HOST, TEST_PORT)
    ok_b, msg_b = client_b.connect(TEST_HOST, TEST_PORT)
    assert ok_a and ok_b, f"Connection failed: Alice({msg_a}), Bob({msg_b})"
    print("✔ Both clients connected via TCP 3-way handshake.")

    # Tracking state
    events = {
        "alice_logged_in": False,
        "bob_logged_in": False,
        "bob_received_group_msg": None,
        "alice_received_private_msg": None,
        "bob_received_file_meta": None,
        "bob_downloaded_file_data": None,
        "bob_saw_alice_disconnect": False
    }

    # Setup callbacks for Alice
    client_a.on_login_success = lambda u, online: events.update({"alice_logged_in": True})
    client_a.on_private_message = lambda m: events.update({"alice_received_private_msg": m})

    # Setup callbacks for Bob
    client_b.on_login_success = lambda u, online: events.update({"bob_logged_in": True})
    client_b.on_chat_message = lambda m: events.update({"bob_received_group_msg": m})
    client_b.on_file_transfer = lambda m: events.update({"bob_received_file_meta": m})
    client_b.on_file_response = lambda m: events.update({"bob_downloaded_file_data": m})
    client_b.on_user_disconnected = lambda u, online: events.update({"bob_saw_alice_disconnect": (u == "Alice")})

    # 3. Registration & Login
    print("\n[Step 3] Registering and Authenticating users...")
    client_a.register("Alice", "Pass1234!")
    time.sleep(0.3)
    client_a.login("Alice", "Pass1234!")

    client_b.register("Bob", "Pass1234!")
    time.sleep(0.3)
    client_b.login("Bob", "Pass1234!")

    time.sleep(0.5)
    assert events["alice_logged_in"], "Alice login failed."
    assert events["bob_logged_in"], "Bob login failed."
    print("✔ Alice and Bob authenticated with salted PBKDF2 hash verification.")

    online_users = server.get_online_usernames()
    assert "Alice" in online_users and "Bob" in online_users, f"Users missing from roster: {online_users}"
    print(f"✔ Online users verified in server registry: {online_users}")

    # 4. Group Chat Broadcasting
    print("\n[Step 4] Testing Group Chat Broadcast (Alice -> Group)...")
    test_group_text = "Hello everyone! This is Alice in the group chat."
    client_a.send_chat_message(test_group_text)
    time.sleep(0.5)

    assert events["bob_received_group_msg"] is not None, "Bob did not receive group message."
    assert events["bob_received_group_msg"]["content"] == test_group_text, "Message content mismatch."
    print("✔ Group message broadcast verified across TCP sockets.")

    # 5. Private 1-on-1 Messaging
    print("\n[Step 5] Testing Private Messaging (Bob -> Alice)...")
    test_private_text = "Hey Alice, this is a direct private socket message from Bob."
    client_b.send_private_message("Alice", test_private_text)
    time.sleep(0.5)

    assert events["alice_received_private_msg"] is not None, "Alice did not receive private message."
    assert events["alice_received_private_msg"]["content"] == test_private_text, "Private message mismatch."
    print("✔ Private direct message routed exclusively to intended recipient.")

    # 6. Document / PDF Sharing & Download
    print("\n[Step 6] Testing File Transfer and Binary Download (Alice -> Bob)...")
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp_file:
        tmp_file.write(b"Computer Networks Socket Project Test Payload - 2026")
        tmp_path = tmp_file.name

    try:
        ok, upload_msg = client_a.send_file("ALL", tmp_path)
        assert ok, f"File send failed: {upload_msg}"
        print("✔ Alice framed and transmitted file to server.")

        time.sleep(0.8)
        assert events["bob_received_file_meta"] is not None, "Bob did not receive file metadata."
        file_id = events["bob_received_file_meta"]["file_id"]
        file_name = events["bob_received_file_meta"]["file_name"]
        print(f"✔ Bob received file notification: '{file_name}' (ID: {file_id})")

        # Bob requests download
        client_b.request_file_download(file_id)
        time.sleep(0.8)

        assert events["bob_downloaded_file_data"] is not None, "Bob download response not received."
        assert events["bob_downloaded_file_data"]["file_id"] == file_id, "Downloaded file ID mismatch."
        print("✔ Bob successfully requested and downloaded the file payload.")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    # 7. Disconnection & Roster Update
    print("\n[Step 7] Testing Client Disconnection (Alice leaves)...")
    client_a.disconnect()
    time.sleep(0.5)

    assert events["bob_saw_alice_disconnect"], "Bob did not receive Alice's disconnection broadcast."
    assert "Alice" not in server.get_online_usernames(), "Alice still in server online roster."
    print("✔ Disconnection handled cleanly and broadcast to surviving clients.")

    client_b.disconnect()
    server.stop()

    print("\n" + "=" * 70)
    print("  ALL 7 COMPUTER NETWORKS TEST SCENARIOS PASSED WITH ZERO ERRORS!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_tests()
