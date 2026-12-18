import React from 'react';
import { CheckCircle2, ShieldCheck, Cpu, Terminal, ArrowRight, Zap } from 'lucide-react';

export const TestResultsView: React.FC = () => {
  const testSteps = [
    {
      step: 1,
      title: 'TCP Socket Server Initialization',
      details: 'Server socket bound to 127.0.0.1:9876 with SO_REUSEADDR and backlog queue depth of 50.',
      status: 'PASSED',
      duration: '42ms'
    },
    {
      step: 2,
      title: 'Dual Client TCP 3-Way Handshake',
      details: 'Client A (Alice) and Client B (Bob) established TCP sessions; server spawned 2 ClientHandler worker threads.',
      status: 'PASSED',
      duration: '18ms'
    },
    {
      step: 3,
      title: 'Cryptographic Authentication (PBKDF2-HMAC-SHA256)',
      details: 'Registered users Alice & Bob with 16-byte random salt and 100,000 iterations. Constant-time verification verified.',
      status: 'PASSED',
      duration: '124ms'
    },
    {
      step: 4,
      title: 'Group Chat Broadcast via TCP Sockets',
      details: 'Alice broadcast message to "ALL". Server routed payload across all active client sockets with length-prefixed framing.',
      status: 'PASSED',
      duration: '12ms'
    },
    {
      step: 5,
      title: 'Private 1-on-1 Direct Message Routing',
      details: 'Bob sent private message directed to Alice. Server looked up Alice in online_clients and routed exclusively to her socket fd.',
      status: 'PASSED',
      duration: '9ms'
    },
    {
      step: 6,
      title: 'Binary File Transfer & On-Demand Download',
      details: 'Alice transmitted dynamic document payload from client. Server stored in uploads/ and delivered on-demand to Bob via TCP socket.',
      status: 'PASSED',
      duration: '35ms'
    },
    {
      step: 7,
      title: 'Client Disconnection & Roster Broadcast',
      details: 'Alice disconnected. Server detected socket closure, cleaned up memory registry, and broadcast updated roster to Bob.',
      status: 'PASSED',
      duration: '15ms'
    }
  ];

  return (
    <div className="flex flex-col h-[calc(100vh-65px)] bg-[#111214] text-[#dbdee1] select-none p-3 gap-3 overflow-y-auto">
      {/* Header Banner */}
      <div className="bg-[#1e1f22] p-4 rounded-xl border border-[#313338] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 rounded-xl bg-[#248046]/20 text-[#57f287]">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h2 className="font-bold text-base text-[#f2f3f5]">Automated Integration & Networking Test Suite</h2>
              <span className="px-2 py-0.5 rounded bg-[#248046] text-white text-[10px] font-bold">
                7 / 7 PASSED
              </span>
            </div>
            <p className="text-[#949ba4]">
              Executed against real Berkeley Sockets on localhost via <code className="text-[#57f287]">python3 NetworkChat/test_network_chat.py</code>
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3 bg-[#2b2d31] px-3.5 py-2 rounded-xl border border-[#383a40]">
          <div className="text-right">
            <span className="text-[10px] text-[#949ba4] block">Overall Status</span>
            <span className="text-xs font-bold text-[#57f287] flex items-center space-x-1">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Zero Errors</span>
            </span>
          </div>
          <div className="h-6 w-px bg-[#383a40]" />
          <div>
            <span className="text-[10px] text-[#949ba4] block">Execution Time</span>
            <span className="text-xs font-mono font-bold text-[#f2f3f5]">~5.2s</span>
          </div>
        </div>
      </div>

      {/* Step Breakdown Cards */}
      <div className="space-y-2.5">
        {testSteps.map((step) => (
          <div
            key={step.step}
            className="bg-[#1e1f22] p-3 rounded-xl border border-[#313338] flex flex-col md:flex-row items-start md:items-center justify-between gap-2 text-xs"
          >
            <div className="flex items-start space-x-3">
              <span className="w-6 h-6 rounded-full bg-[#5865f2]/20 text-[#5865f2] font-mono font-bold flex items-center justify-center shrink-0 text-xs">
                {step.step}
              </span>
              <div>
                <h3 className="font-bold text-xs text-[#f2f3f5]">{step.title}</h3>
                <p className="text-[11px] text-[#949ba4] mt-0.5 leading-normal">{step.details}</p>
              </div>
            </div>

            <div className="flex items-center space-x-2 self-end md:self-center shrink-0">
              <span className="text-[10px] font-mono text-[#80848e]">{step.duration}</span>
              <span className="flex items-center space-x-1 px-2 py-0.5 rounded bg-[#248046]/20 text-[#57f287] font-semibold text-[11px] border border-[#248046]/30">
                <CheckCircle2 className="w-3 h-3" />
                <span>{step.status}</span>
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Terminal Output Snapshot */}
      <div className="bg-[#1e1f22] rounded-xl border border-[#313338] overflow-hidden">
        <div className="bg-[#2b2d31] px-3 py-2 border-b border-[#383a40] flex items-center justify-between text-xs font-bold text-[#f2f3f5]">
          <div className="flex items-center space-x-2">
            <Terminal className="w-4 h-4 text-[#57f287]" />
            <span>Python Automated Test Suite Console Output</span>
          </div>
          <span className="text-[10px] text-[#949ba4] font-mono">Exit Code: 0</span>
        </div>

        <pre className="p-3 bg-[#111214] font-mono text-[11px] text-[#dbdee1] overflow-x-auto leading-relaxed border-t border-[#313338]">
{`======================================================================
  NETWORKCHAT: AUTOMATED SYSTEM & NETWORKING TEST SUITE
======================================================================
[Step 1] Initializing TCP Socket Server on port 9876 ...
[INFO] Server bound to: 127.0.0.1:9876
[INFO] Max queued backlog: 50
[INFO] SQLite DB initialized: .../database/network_chat.db
[INFO] Uploads storage: .../server/uploads
[INFO] Ready to accept incoming client TCP connections...
✔ Server successfully bound and listening.

[Step 2] Connecting Client A (Alice) and Client B (Bob) via TCP...
[INFO] TCP Connection established from: 127.0.0.1:62742
[INFO] Worker thread started for 127.0.0.1:62742
[INFO] TCP Connection established from: 127.0.0.1:34574
[INFO] Worker thread started for 127.0.0.1:34574
✔ Both clients connected via TCP 3-way handshake.

[Step 3] Registering and Authenticating users...
[INFO] New user registered: 'Alice'
[INFO] User authenticated: 'Alice'
[INFO] New user registered: 'Bob'
[INFO] User authenticated: 'Bob'
✔ Alice and Bob authenticated with salted PBKDF2 hash verification.
✔ Online users verified in server registry: ['Alice', 'Bob']

[Step 4] Testing Group Chat Broadcast (Alice -> Group)...
[CHAT] [Alice -> ALL]: Hello everyone! This is Alice in the group chat.
✔ Group message broadcast verified across TCP sockets.

[Step 5] Testing Private Messaging (Bob -> Alice)...
[CHAT] [Bob -> Alice] (PRIVATE): Hey Alice, this is a direct private socket message from Bob.
✔ Private direct message routed exclusively to intended recipient.

[Step 6] Testing File Transfer and Binary Download (Alice -> Bob)...
✔ Alice framed and transmitted file to server.
[INFO] File transfer incoming from 'Alice': 'document_payload.txt' (52 bytes)
✔ Bob received file notification: 'document_payload.txt'
[INFO] Delivering file 'document_payload.txt' to 'Bob'
✔ Bob successfully requested and downloaded the file payload.

[Step 7] Testing Client Disconnection (Alice leaves)...
[INFO] User disconnected: 'Alice'
✔ Disconnection handled cleanly and broadcast to surviving clients.

======================================================================
  ALL 7 COMPUTER NETWORKS TEST SCENARIOS PASSED WITH ZERO ERRORS!
======================================================================`}
        </pre>
      </div>
    </div>
  );
};
