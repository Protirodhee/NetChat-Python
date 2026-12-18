# NetworkChat: Technical Documentation & Computer Networks Report

## Academic Project Report
**Department of Computer Science & Engineering / Information Technology**  
**Course:** Computer Networks & Distributed Systems  
**Project:** NetworkChat – Client-Server Chat & File Sharing Application  

---

## Abstract
This project presents **NetworkChat**, a multi-client, full-duplex communication and document-sharing system built over the TCP/IP protocol suite using Python's low-level Berkeley Socket API. The report explores fundamental networking mechanisms including connection establishment, TCP stream framing, thread-based multi-client concurrency, application-layer serialization, and relational persistence using SQLite. An evaluation using an automated test suite verifies zero packet corruption and seamless concurrent client performance.

---

## 1. Network Architecture & Protocol Layering

NetworkChat maps directly to the standard 4-layer TCP/IP stack and 7-layer OSI model:

```
+---------------------------+-----------------------------------+-------------------------------------+
| OSI Model Layer           | TCP/IP Model Layer                | NetworkChat Implementation          |
+---------------------------+-----------------------------------+-------------------------------------+
| 7. Application Layer      | Application Layer                 | JSON Message Protocol, Framing      |
| 6. Presentation Layer     |                                   | UTF-8 Encoding, Base64 File Payload |
| 5. Session Layer          |                                   | Client Registry, Authentication     |
+---------------------------+-----------------------------------+-------------------------------------+
| 4. Transport Layer        | Transport Layer (Host-to-Host)    | TCP (Transmission Control Protocol) |
|                           |                                   | Stream Sockets (SOCK_STREAM)        |
+---------------------------+-----------------------------------+-------------------------------------+
| 3. Network Layer          | Internet Layer                    | IPv4 Addressing (AF_INET), Routing  |
+---------------------------+-----------------------------------+-------------------------------------+
| 2. Data Link Layer        | Network Access / Link Layer       | Ethernet / Wi-Fi Frames (802.3/802.11|
| 1. Physical Layer         |                                   | Copper Cable / Radio Frequency      |
+---------------------------+-----------------------------------+-------------------------------------+
```

---

## 2. TCP Socket Programming Lifecycle

### Server Socket Operations:
1. `socket(AF_INET, SOCK_STREAM)`: Allocates an endpoint for IPv4 stream communication.
2. `setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)`: Instructs the operating system kernel to allow immediate reuse of the local address/port, avoiding the 2-minute `TIME_WAIT` socket state after restarts.
3. `bind((HOST, PORT))`: Associates the socket with a specific network interface (e.g., `0.0.0.0` for all interfaces) and port number (e.g., `8888`).
4. `listen(BACKLOG)`: Transitions the socket from active to passive listening mode, specifying the length of the pending SYN connection queue (backlog = 50).
5. `accept()`: Extracts the first connection request on the queue, creating a **new, dedicated client socket descriptor** for that specific client, freeing the listening socket to accept more connections.
6. `recv(buffer_size)` / `sendall(data)`: Performs full-duplex data transfer.
7. `close()`: Initiates TCP connection termination.

### Client Socket Operations:
1. `socket(AF_INET, SOCK_STREAM)`: Creates local socket endpoint.
2. `connect((SERVER_IP, PORT))`: Initiates the TCP 3-Way Handshake with the server.
3. `sendall()` & `recv()`: Transmits framed JSON and binary packets.
4. `close()`: Closes the socket descriptor and issues TCP `FIN`.

---

## 3. TCP Message Boundary & Framing Protocol

### The Problem of Stream Fragmentation:
TCP is an unstructured byte-stream protocol. The kernel TCP stack breaks application data into Maximum Segment Size (MSS) packets based on the Maximum Transmission Unit (MTU, typically 1500 bytes on Ethernet).
- **Coalescence (Sticky Packets):** Two distinct application calls to `send()` can be merged by the Nagle algorithm into a single TCP packet.
- **Fragmentation:** A single application message can be fragmented across multiple TCP packets.

### The NetworkChat Solution:
NetworkChat implements a strict **Length-Prefixed Framing Protocol**:

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|               Payload Length in Bytes (32-bit uint)           |
|                     Network Byte Order (Big-Endian)           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                                                               |
|             Application Payload (JSON string / bytes)         |
|                     Length = Defined in Header                |
|                                                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

Using Python's `struct` library:
```python
# Encoding
header = struct.pack("!I", len(payload))
sock.sendall(header + payload)

# Decoding
raw_header = receive_exact(sock, 4)
(payload_length,) = struct.unpack("!I", raw_header)
payload = receive_exact(sock, payload_length)
```

The `receive_exact(sock, N)` utility guarantees that `recv()` is called in a loop until all `N` bytes are buffered, completely eliminating fragmentation anomalies.

---

## 4. Multi-Client Concurrency Architecture

### Thread-per-Client Model:
NetworkChat uses Python's standard `threading` module:
- The main thread executes `server.start()` and blocks on `accept()`.
- For each incoming connection, a new `ClientHandler(threading.Thread)` instance is instantiated and started as a daemon thread.
- This allows 100+ simultaneous clients to interact with zero latency interference.

### Synchronization & Thread Safety:
Because multiple threads read and modify shared data structures concurrently:
1. `clients_lock = threading.Lock()`: Prevents race conditions when adding, looking up, or removing client connections from `online_clients`.
2. Database operations are serialized through a dedicated lock to ensure ACID transactional integrity in SQLite.
3. Client GUI updates use Tkinter's `after(0, callback)` method to route events safely from background socket threads to the main GUI rendering thread.

---

## 5. College Viva Questions & Answers

**Q1: Why did you choose TCP instead of UDP for this project?**  
*Answer:* TCP provides reliable, in-order, error-checked delivery of byte streams through sequence numbers, acknowledgments, and retransmissions. Chat messages and documents cannot tolerate packet loss or out-of-order delivery, which UDP does not guarantee.

**Q2: What is the purpose of `SO_REUSEADDR` in socket programming?**  
*Answer:* When a TCP server closes, the local port enters the `TIME_WAIT` state (typically 1 to 2 minutes) to ensure any lingering duplicate packets in the network expire. Setting `SO_REUSEADDR` allows the server to immediately rebind to the port without waiting for `TIME_WAIT` to clear.

**Q3: How does your application prevent TCP packet sticking (coalescence)?**  
*Answer:* We implemented a 4-byte length-prefixed framing protocol using big-endian format (`!I`). The receiver reads the 4-byte header first, extracts the exact payload length, and reads that exact number of bytes before parsing the payload.

**Q4: What is the difference between `send()` and `sendall()` in Python?**  
*Answer:* `send()` may transmit only a portion of the byte buffer if the kernel buffer fills up, returning the number of bytes actually sent. `sendall()` continues sending data until either all bytes are transmitted or an error occurs, guaranteeing complete packet transmission.

**Q5: How are passwords stored securely?**  
*Answer:* We use PBKDF2-HMAC-SHA256 with 100,000 iterations and a cryptographically secure 16-byte random salt (`os.urandom(16)`). Passwords are never stored in plaintext. Constant-time verification (`hmac.compare_digest`) prevents timing attack vulnerabilities.

---

## 6. Conclusion
The implementation of **NetworkChat** successfully satisfies all curriculum objectives for undergraduate Computer Networks laboratory curricula. The project bridges networking theory (OSI model, TCP flow control, byte ordering) with applied software engineering (multithreading, GUI programming, cryptographic security, and database design).
