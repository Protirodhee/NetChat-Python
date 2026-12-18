import React, { useState } from 'react';
import { GraduationCap, BookOpen, HelpCircle, CheckCircle2, Network, Shield, ChevronDown, ChevronUp } from 'lucide-react';

interface VivaQuestion {
  q: string;
  a: string;
  topic: string;
}

const VIVA_QUESTIONS: VivaQuestion[] = [
  {
    topic: 'Transport Layer',
    q: 'Why did you choose TCP instead of UDP for this project?',
    a: 'TCP provides reliable, in-order, error-checked delivery of byte streams via sequence numbers, checksums, and retransmissions. Chat messages, authentication credentials, and binary files (PDF/DOCX) cannot tolerate packet loss or corrupt byte reordering, making connection-oriented TCP the mandatory transport protocol.'
  },
  {
    topic: 'Socket API',
    q: 'What is the exact purpose of setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)?',
    a: 'When a TCP server terminates, the operating system kernel holds the bound port in the TIME_WAIT state (typically 1 to 2 minutes) to guarantee lingering duplicate packets drain from the network. Setting SO_REUSEADDR instructs the kernel to allow an immediate rebind to the same port when the server restarts.'
  },
  {
    topic: 'TCP Framing',
    q: 'What is the TCP packet boundary problem (sticky packets) and how did you solve it?',
    a: 'TCP is an unstructured byte stream protocol with no inherent message boundaries. Two send() calls can coalesce into a single packet, or one large message can fragment across packets. We solved this by implementing a 4-byte Big-Endian Length-Prefixed Framing Protocol (struct.pack("!I", length)). The receiver reads exactly 4 bytes first to discover payload size, then reads that exact byte count.'
  },
  {
    topic: 'Socket API',
    q: 'What is the difference between send() and sendall() in Python socket programming?',
    a: 'send() transmits as much data as fits in the kernel socket buffer and returns the number of bytes actually sent (which may be less than the total buffer). sendall() automatically loops in C under the hood, continuing to transmit chunks until the entire byte string is sent or an exception occurs.'
  },
  {
    topic: 'Concurrency',
    q: 'Explain your server concurrency model. Why multithreading?',
    a: 'We use a Thread-per-Client architecture (ClientHandler subclassing threading.Thread). The main thread blocks on server_socket.accept(), and when a new client connects, a dedicated worker thread is spawned. This allows each client to perform blocking recv() calls independently without freezing other clients or the server.'
  },
  {
    topic: 'Synchronization',
    q: 'How do you prevent race conditions when multiple clients send messages simultaneously?',
    a: 'We use threading.Lock() mutexes. The server protects the online_clients dictionary using clients_lock so concurrent logins, logouts, or lookups do not corrupt memory. Similarly, database write transactions in SQLite are serialized with a lock.'
  },
  {
    topic: 'File Transfer',
    q: 'How does your application transfer binary documents (PDF, DOCX) without corrupting text messages?',
    a: 'Binary files are read into memory and encoded as Base64 strings inside an application-layer JSON frame containing file_name, file_size, and file_type metadata. The 4-byte framing protocol ensures the full file payload is received and reconstructed before being written to server/uploads/.'
  },
  {
    topic: 'Security',
    q: 'How are passwords stored and verified securely?',
    a: 'Passwords are never stored in plaintext. We use PBKDF2-HMAC-SHA256 with 100,000 iterations and a cryptographically secure 16-byte random salt (os.urandom(16)). Password attempts are verified using constant-time comparison (hmac.compare_digest) to eliminate timing attacks.'
  },
  {
    topic: 'Socket API',
    q: 'What does the backlog parameter in server_socket.listen(50) mean?',
    a: 'The backlog parameter specifies the maximum number of pending, unaccepted TCP connections the operating system kernel will queue up while waiting for the application to invoke accept(). If the queue fills up, new connection attempts receive Connection Refused.'
  },
  {
    topic: 'GUI Architecture',
    q: 'How does the desktop GUI remain responsive while continuously listening on the socket?',
    a: 'The GUI event loop (Tkinter mainloop) runs on the main thread, while the network listener runs on a background daemon thread. When the socket thread receives a packet, it schedules GUI updates on the main thread using root.after(0, callback), ensuring thread safety in Tkinter.'
  }
];

export const VivaGuide: React.FC = () => {
  const [openIdx, setOpenIdx] = useState<number | null>(0);

  return (
    <div className="flex flex-col h-[calc(100vh-65px)] bg-[#111214] text-[#dbdee1] select-none p-3 gap-3 overflow-y-auto">
      {/* Header Banner */}
      <div className="bg-[#1e1f22] p-3 rounded-xl border border-[#313338] flex items-center space-x-3 text-xs">
        <div className="p-2 rounded-lg bg-[#5865f2]/20 text-[#5865f2]">
          <GraduationCap className="w-5 h-5" />
        </div>
        <div>
          <h2 className="font-bold text-sm text-[#f2f3f5]">Computer Networks Viva Preparation & Theory Guide</h2>
          <p className="text-[#949ba4]">
            Comprehensive technical reference for oral defense, lab evaluations, and project demonstrations.
          </p>
        </div>
      </div>

      {/* Grid: Socket Lifecycle & Layer Comparison */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {/* Socket API System Call Lifecycle */}
        <div className="bg-[#1e1f22] p-4 rounded-xl border border-[#313338] space-y-3">
          <div className="flex items-center space-x-2 text-[#57f287] font-bold text-xs">
            <Network className="w-4 h-4" />
            <span>TCP Socket API Lifecycle Flow</span>
          </div>

          <div className="space-y-2 text-xs font-mono">
            <div className="bg-[#2b2d31] p-2 rounded border border-[#383a40]">
              <strong className="text-[#5865f2]">1. socket(AF_INET, SOCK_STREAM)</strong>
              <p className="text-[11px] text-[#949ba4] font-sans">Creates IPv4 endpoint descriptor in kernel socket table.</p>
            </div>
            <div className="bg-[#2b2d31] p-2 rounded border border-[#383a40]">
              <strong className="text-[#5865f2]">2. setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)</strong>
              <p className="text-[11px] text-[#949ba4] font-sans">Permits instant rebind, bypassing TIME_WAIT 120s timer.</p>
            </div>
            <div className="bg-[#2b2d31] p-2 rounded border border-[#383a40]">
              <strong className="text-[#5865f2]">3. bind((HOST, PORT)) & listen(BACKLOG)</strong>
              <p className="text-[11px] text-[#949ba4] font-sans">Associates socket with IP/Port and opens connection queue.</p>
            </div>
            <div className="bg-[#2b2d31] p-2 rounded border border-[#383a40]">
              <strong className="text-[#5865f2]">4. accept() [Blocking]</strong>
              <p className="text-[11px] text-[#949ba4] font-sans">Completes 3-way handshake; returns brand new client socket fd.</p>
            </div>
            <div className="bg-[#2b2d31] p-2 rounded border border-[#383a40]">
              <strong className="text-[#5865f2]">5. sendall() / recv() with 4-Byte Framing</strong>
              <p className="text-[11px] text-[#949ba4] font-sans">Full-duplex structured packet exchange over reliable TCP stream.</p>
            </div>
            <div className="bg-[#2b2d31] p-2 rounded border border-[#383a40]">
              <strong className="text-[#5865f2]">6. close() [TCP 4-Way FIN Handshake]</strong>
              <p className="text-[11px] text-[#949ba4] font-sans">Graceful socket teardown and client registry removal.</p>
            </div>
          </div>
        </div>

        {/* Physical 3-Computer College Demo Checklist */}
        <div className="bg-[#1e1f22] p-4 rounded-xl border border-[#313338] space-y-3">
          <div className="flex items-center space-x-2 text-[#00b0f4] font-bold text-xs">
            <CheckCircle2 className="w-4 h-4" />
            <span>Physical Multi-Computer Demo Checklist</span>
          </div>

          <div className="space-y-2 text-xs">
            <div className="p-2.5 rounded bg-[#232428] border border-[#383a40]">
              <span className="font-bold text-[#f2f3f5]">Step 1: Check IP Address on Server Machine</span>
              <p className="text-[#949ba4] text-[11px] font-mono mt-0.5">ipconfig (Windows) or ifconfig / ip a (Linux/Mac) → e.g. 192.168.1.50</p>
            </div>
            <div className="p-2.5 rounded bg-[#232428] border border-[#383a40]">
              <span className="font-bold text-[#f2f3f5]">Step 2: Start Server on Computer 1</span>
              <p className="text-[#949ba4] text-[11px] font-mono mt-0.5">python3 server/server.py --host 0.0.0.0 --port 8888</p>
            </div>
            <div className="p-2.5 rounded bg-[#232428] border border-[#383a40]">
              <span className="font-bold text-[#f2f3f5]">Step 3: Connect Client A on Computer 2</span>
              <p className="text-[#949ba4] text-[11px] font-mono mt-0.5">python3 client/gui.py → Server IP: 192.168.1.50, Port: 8888, User: Alice</p>
            </div>
            <div className="p-2.5 rounded bg-[#232428] border border-[#383a40]">
              <span className="font-bold text-[#f2f3f5]">Step 4: Connect Client B on Computer 3</span>
              <p className="text-[#949ba4] text-[11px] font-mono mt-0.5">python3 client/gui.py → Server IP: 192.168.1.50, Port: 8888, User: Bob</p>
            </div>
            <div className="p-2.5 rounded bg-[#232428] border border-[#383a40]">
              <span className="font-bold text-[#f2f3f5]">Step 5: Demonstrate Chat & PDF File Download</span>
              <p className="text-[#949ba4] text-[11px]">Send group message, send private message, attach sample.pdf, and click Download on Client B.</p>
            </div>
          </div>
        </div>
      </div>

      {/* Frequently Asked Viva Questions Accordion */}
      <div className="bg-[#1e1f22] p-4 rounded-xl border border-[#313338] space-y-3">
        <div className="flex items-center space-x-2 text-[#fee75c] font-bold text-xs">
          <HelpCircle className="w-4 h-4" />
          <span>Top 10 Computer Networks Viva Questions & Model Answers</span>
        </div>

        <div className="space-y-2">
          {VIVA_QUESTIONS.map((item, idx) => {
            const isOpen = openIdx === idx;
            return (
              <div key={idx} className="bg-[#2b2d31] rounded-lg border border-[#383a40] overflow-hidden text-xs">
                <button
                  onClick={() => setOpenIdx(isOpen ? null : idx)}
                  className="w-full px-3 py-2.5 text-left font-bold flex items-center justify-between text-[#f2f3f5] hover:bg-[#35373c] transition-colors"
                >
                  <div className="flex items-center space-x-2">
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#5865f2]/20 text-[#5865f2] uppercase font-mono">
                      {item.topic}
                    </span>
                    <span>Q{idx + 1}: {item.q}</span>
                  </div>
                  {isOpen ? <ChevronUp className="w-4 h-4 text-[#949ba4]" /> : <ChevronDown className="w-4 h-4 text-[#949ba4]" />}
                </button>
                {isOpen && (
                  <div className="px-3 pb-3 pt-1 text-[#dbdee1] border-t border-[#383a40]/60 leading-relaxed font-sans bg-[#232428]">
                    <strong className="text-[#57f287]">Answer: </strong>
                    {item.a}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
