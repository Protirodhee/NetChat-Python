# NetworkChat – Client Server Chat & File Sharing Application

> **Subject:** Computer Networks (CS/IT Laboratory Project)  
> **Architecture:** Centralized Client–Server Model over TCP/IP  
> **Programming Language:** Python 3 (Standard Library + Optional CustomTkinter)  
> **Transport Layer Protocol:** Transmission Control Protocol (TCP, IPv4, Stream Sockets)

---

## 1. Project Title
**NetworkChat – High-Performance Multi-Client Chat & Document Sharing System using TCP Socket Programming**

---

## 2. Introduction
In modern computer networks, distributed client-server applications form the backbone of instant messaging and collaborative file transfer (e.g., WhatsApp, Discord, Slack). **NetworkChat** is a complete, real-world implementation of a multi-client chat and document-sharing system engineered from the ground up using raw Berkeley Socket programming in Python. 

The application facilitates concurrent communication between multiple independent client nodes routed through a centralized multi-threaded server, offering group discussions, private end-to-end messaging, secure user authentication with password salting/hashing, and binary file transmission (PDF, DOCX, TXT, images) with length-prefixed packet framing.

---

## 3. Problem Statement
Standard HTTP/REST web protocols introduce overhead and latency when continuous, two-way, full-duplex communication is required. Traditional socket implementations often suffer from:
1. **TCP Stream Coalescence and Fragmentation:** Because TCP treats data as a continuous, unstructured byte stream, separate `send()` calls can merge into a single `recv()`, or a single large packet can be fractured into multiple chunks.
2. **Blocking I/O Bottlenecks:** A single-threaded server blocks on `recv()` or `accept()`, freezing all other clients.
3. **Unprotected File Transfers:** Transferring raw binary files directly on a control stream corrupts textual control messages unless framed properly.

NetworkChat directly solves these problems through:
- An explicit **4-byte Length-Prefixed Binary Framing Protocol** (`!I` network byte order).
- A **Thread-per-Client Concurrency Architecture** with synchronization locks.
- A robust, transactional **SQLite Database** engine for user credentials and audit history.

---

## 4. Objectives
- Implement real low-level socket communication using Python's `socket` module.
- Overcome the TCP packet boundary problem through framing protocols.
- Demonstrate concurrent server design using Python multithreading (`threading.Thread`).
- Provide an intuitive, modern dark-mode graphical user interface (GUI) modeled after Discord/WhatsApp.
- Support robust file uploads (PDF, DOC/DOCX, TXT, PNG/JPG) with server-side validation and client download-on-demand.
- Secure user credentials using cryptographic hashing (PBKDF2-HMAC-SHA256).

---

## 5. Technologies Used
| Component | Technology | Description |
|---|---|---|
| **Language** | Python 3.10+ | Core language for server, protocol, and client |
| **Networking** | Berkeley Sockets (`socket` module) | TCP/IP stream sockets (`AF_INET`, `SOCK_STREAM`) |
| **Framing Protocol** | `struct` + `json` | 4-byte big-endian header prefix + UTF-8 payload |
| **Concurrency** | `threading` | Dedicated worker threads per client + mutex locks |
| **Database** | SQLite 3 (`sqlite3`) | Relational database for accounts, messages, and files |
| **Cryptography** | `hashlib` & `hmac` | PBKDF2-HMAC-SHA256 with random 16-byte salt |
| **User Interface** | Tkinter / TTK | Responsive dark-mode desktop GUI |

---

## 6. System Architecture

```
                                  +---------------------------------------+
                                  |         CENTRAL TCP SERVER            |
                                  |             (server.py)               |
                                  |  - Host: 0.0.0.0, Port: 8888          |
                                  |  - Thread-per-Client Dispatcher       |
                                  |  - Framing Encoder / Decoder          |
                                  +-------------------+-------------------+
                                                      |
                         +----------------------------+----------------------------+
                         |                                                         |
          +--------------v--------------+                           +--------------v--------------+
          |     ClientHandler (Alice)   |                           |      ClientHandler (Bob)    |
          |  - Socket: 192.168.1.15:5200|                           |  - Socket: 192.168.1.20:5201|
          |  - Thread Worker            |                           |  - Thread Worker            |
          +--------------+--------------+                           +--------------+--------------+
                         |                                                         |
         +---------------+---------------+                         +---------------+---------------+
         |                               |                         |                               |
+--------v---------+           +---------v--------+        +-------v---------+           +---------v--------+
| SQLite Database  |           | Uploads Storage  |        | CLIENT A (GUI)  |           | CLIENT B (GUI)   |
| (network_chat.db)|           | (server/uploads) |        | (Alice)         |           | (Bob)            |
+------------------+           +------------------+        +-----------------+           +------------------+
```

---

## 7. Client-Server Communication Explanation
1. **Connection Establishment:** The client initiates a standard 3-way TCP handshake (`SYN`, `SYN-ACK`, `ACK`) with the server's listening socket.
2. **Session Thread Spawning:** Upon `server_socket.accept()`, the server creates a dedicated `ClientHandler` thread for that client socket.
3. **Authentication:** The client sends a `REGISTER` or `LOGIN` packet. The server hashes/verifies the credentials against SQLite and responds with `LOGIN_SUCCESS` or `LOGIN_FAILED`.
4. **Presence Broadcasting:** When a user logs in, the server broadcasts a `USER_CONNECTED` packet containing the updated roster to all other online clients.
5. **Message Routing:**
   - **Group Chat:** Client sends `CHAT_MESSAGE`. The server persists it in SQLite and broadcasts it to all connected client sockets.
   - **Private Message:** Client sends `PRIVATE_MESSAGE` with `receiver="Bob"`. The server queries the client registry for Bob's active socket and delivers the packet directly.
6. **Graceful Disconnection:** When a client quits or closes the window, it sends a `LOGOUT` packet. The server terminates the thread, removes the client from memory, and broadcasts `USER_DISCONNECTED`.

---

## 8. Socket Programming Explanation
The Berkeley Sockets API provides the standard interface to the network transport stack:

```
SERVER SOCKET LIFECYCLE:
  socket()       -> Allocates an IPv4 TCP stream socket (AF_INET, SOCK_STREAM)
  setsockopt()   -> Sets SO_REUSEADDR so port can be immediately rebound
  bind()         -> Binds the socket to an IP address and Port (e.g., 0.0.0.0:8888)
  listen()       -> Marks socket as passive with a pending connection queue (backlog=50)
  accept()       -> Blocks until an incoming TCP connection arrives; returns (new_socket, address)
  recv()         -> Reads bytes from the incoming socket stream buffer
  sendall()      -> Transmits all bytes across the socket, handling partial writes
  close()        -> Closes socket descriptor and terminates TCP session (FIN/ACK)

CLIENT SOCKET LIFECYCLE:
  socket()       -> Creates local socket descriptor
  connect()      -> Initiates TCP 3-way handshake with target (server_ip, server_port)
  recv()/send()  -> Full duplex exchange of framed application packets
  close()        -> Gracefully tears down connection
```

---

## 9. TCP/IP Explanation & Packet Framing Protocol
TCP guarantees **reliable, in-order byte delivery**, but is an **unstructured byte-stream protocol**. If client sends 100 bytes followed by 200 bytes:
- The receiver might receive one 300-byte chunk (**coalescence / sticky packets**).
- Or three chunks of 100 bytes each (**stream fragmentation**).

### Our Length-Prefixed Framing Solution:
Every message transmitted over NetworkChat begins with a **4-byte unsigned integer** formatted in Network Byte Order (Big-Endian):

```
+---------------------------------------+-------------------------------------------------+
|  Payload Length (4 Bytes, Big-Endian) |      Application Payload (JSON / Binary)        |
|  struct.pack('!I', length)            |      data.encode('utf-8')                       |
+---------------------------------------+-------------------------------------------------+
```

#### Protocol Receiving Algorithm:
```python
def receive_packet(sock):
    # 1. Read exactly 4 bytes to determine payload size
    header = receive_exact(sock, 4)
    (length,) = struct.unpack('!I', header)
    
    # 2. Read exactly `length` bytes from the stream buffer
    payload = receive_exact(sock, length)
    return payload
```
This guarantees 100% boundary integrity for messages and binary files regardless of network latency or MTU fragmentation.

---

## 10. Multithreading Explanation
- **Master Server Thread:** Runs a continuous `accept()` loop waiting for new TCP connections.
- **Client Handler Threads (`ClientHandler`):** Each connected client runs on its own daemon thread. It performs blocking `recv()` calls without freezing other clients or the server.
- **Synchronization (`threading.Lock`):** Mutex locks protect shared resources:
  - `clients_lock`: Prevents race conditions when inserting or deleting users in `online_clients`.
  - SQLite database queries are serialized to prevent multi-threaded database corruption.
- **Client GUI Threading:** The Tkinter GUI runs on the main thread, while a background thread listens on the client TCP socket. Cross-thread UI updates are dispatched safely using `tk_widget.after(0, callback)`.

---

## 11. File Transfer Mechanism
NetworkChat supports sending files up to **25 MB** (PDF, DOCX, TXT, PNG, JPG, ZIP).

1. **Sender Selection:** User clicks "Attach File" -> selects document (e.g. `report.pdf`).
2. **Encoding & Framing:** The file is read as binary bytes and encoded to Base64 within a structured JSON packet:
   ```json
   {
     "type": "FILE_TRANSFER",
     "receiver": "ALL",
     "file_name": "report.pdf",
     "file_size": 48210,
     "file_type": "pdf",
     "data_b64": "JVBERi0xLjQK..."
   }
   ```
3. **Server Ingestion:** The server receives the framed packet, verifies the extension against `ALLOWED_EXTENSIONS`, generates a unique 8-character UUID (`uuid.uuid4()[:8]`), and writes the file into `server/uploads/`.
4. **Metadata Broadcast:** The server writes a record into the `files` SQLite table and broadcasts file metadata to the chat.
5. **Download on Demand:** Receivers see a custom file badge with a **Download** button. Clicking it issues a `FILE_REQUEST` to the server, which reads the file and delivers it via `FILE_RESPONSE`.

---

## 12. Database Design (SQLite)

Located at `database/network_chat.db`:

### `users` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique user identifier |
| `username` | TEXT | UNIQUE NOT NULL | User handle (alphanumeric) |
| `password_hash` | TEXT | NOT NULL | Salted PBKDF2-HMAC-SHA256 hash |
| `created_at` | TEXT | NOT NULL | ISO registration timestamp |

### `messages` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Message identifier |
| `sender` | TEXT | NOT NULL | Username of sender |
| `receiver` | TEXT | NOT NULL | Target username or 'ALL' |
| `message` | TEXT | NOT NULL | Text content or file indicator |
| `message_type` | TEXT | NOT NULL | 'TEXT', 'PRIVATE_TEXT', or 'FILE' |
| `timestamp` | TEXT | NOT NULL | Dispatch timestamp |

### `files` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | TEXT | PRIMARY KEY | 8-character unique file ID |
| `sender` | TEXT | NOT NULL | Username who uploaded file |
| `receiver` | TEXT | NOT NULL | Recipient or 'ALL' |
| `file_name` | TEXT | NOT NULL | Sanitized filename |
| `file_path` | TEXT | NOT NULL | Server disk storage path |
| `file_size` | INTEGER | NOT NULL | Size in bytes |
| `file_type` | TEXT | NOT NULL | Category (pdf, doc, image) |
| `timestamp` | TEXT | NOT NULL | Upload timestamp |

---

## 13. Features
- **Centralized TCP Socket Server:** Robust connection management, concurrent thread pooling.
- **Modern Dark-Mode Desktop GUI:** Discord-inspired layout with side navigation, active status dots, and bubble alignment.
- **Group & Private Messaging:** Seamless switching between public channels and 1-on-1 direct messaging.
- **Integrated Document Sharing:** Support for PDF, Word documents, text files, and images.
- **Length-Prefixed Framing:** Zero packet loss or stream corruption under stress.
- **Cryptographic Security:** Salted PBKDF2 password hashing; prevention of SQL injection via parameterized queries.
- **Live Terminal Server Monitor:** Colorized console logging of connections, messages, and disconnections.
- **Automated Integration Test Suite:** Verified end-to-end socket testing with `test_network_chat.py`.

---

## 14. Installation Instructions

### Prerequisites
- Python 3.8 or higher installed.
- (Optional) `customtkinter` and `Pillow` for enhanced UI widgets.

```bash
# Clone or extract the project folder
cd NetworkChat

# (Optional) Create and activate a Python virtual environment
python3 -m venv venv
source venv/bin/activate   # On Linux/macOS
venv\Scripts\activate      # On Windows

# Install optional dependencies
pip install -r requirements.txt
```

---

## 15. How to Run Server
To start the TCP socket server:

```bash
# Run server with default host (0.0.0.0) and port (8888)
python3 server/server.py

# Custom IP or port (e.g. port 9000)
python3 server/server.py --host 0.0.0.0 --port 9000
```

The server will display:
```
=================================================================
    NetworkChat - TCP Socket Server v1.0
    Computer Networks Laboratory Project
=================================================================
[INFO] Server bound to: 0.0.0.0:8888
[INFO] Max queued backlog: 50
[INFO] SQLite DB initialized: .../database/network_chat.db
[INFO] Uploads storage: .../server/uploads
[INFO] Ready to accept incoming client TCP connections...
```

---

## 16. How to Run Multiple Clients

### Running the Modern Desktop GUI
Open multiple separate terminal windows or run on separate machines connected to the same Wi-Fi/LAN:

```bash
# Terminal 1 (Client A - Alice):
python3 client/gui.py

# Terminal 2 (Client B - Bob):
python3 client/gui.py
```

1. In Client A: Connect to `127.0.0.1` (or the server's LAN IP, e.g., `192.168.1.50`), register username `Alice`, and click **Log In**.
2. In Client B: Connect to the same IP/Port, register username `Bob`, and click **Log In**.
3. Both clients will see each other in the **Online Users** sidebar!

### Headless / Terminal CLI Mode
If running on a remote Linux server without an X11 display:
```bash
python3 client/client.py --server 127.0.0.1 --port 8888 --cli
```

---

## 17. Screenshots Section Placeholders
```
+-------------------------------------------------------------------------+
| [SCREENSHOT 1: Server Console showing live TCP client connections]      |
+-------------------------------------------------------------------------+
| [SCREENSHOT 2: Client Connection & Dark-Mode Login/Register Screen]     |
+-------------------------------------------------------------------------+
| [SCREENSHOT 3: Main Chat Interface showing Group Chat & Active Users]   |
+-------------------------------------------------------------------------+
| [SCREENSHOT 4: Private 1-on-1 Direct Messaging between Alice and Bob]   |
+-------------------------------------------------------------------------+
| [SCREENSHOT 5: PDF Document Upload & Download Preview Badge in Chat]    |
+-------------------------------------------------------------------------+
```

---

## 18. Future Improvements
1. **TLS / SSL Encryption:** Wrap raw TCP stream sockets in `ssl.wrap_socket()` with X.509 certificates to provide transport layer security.
2. **Audio/Video Streaming:** Integrate UDP datagram sockets (`socket.SOCK_DGRAM`) for low-latency real-time voice packets.
3. **End-to-End Encryption (E2EE):** Implement Diffie-Hellman key exchange and AES-GCM for private messages so even the server cannot read private payloads.
4. **Read Receipts:** Add packet acknowledgment flags (`DELIVERED`, `SEEN`) for WhatsApp-style double blue ticks.

---

## 19. Conclusion
The **NetworkChat** project demonstrates the foundational principles of Computer Networks:
- The transition from raw TCP byte streams to structured application-layer messages through length-prefixed framing.
- The mechanics of non-blocking client concurrency using multithreading.
- Data encapsulation, packet serialization, and multi-tier network architecture.

This project delivers a robust, demonstrably functional system ready for evaluation in college laboratory sessions, university project vivas, and networking coursework.
