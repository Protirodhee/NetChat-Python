import React, { useState } from 'react';
import { Binary, ArrowDownUp, CheckCircle, Shield, FileCode, Layers, Info } from 'lucide-react';
import { CapturedTcpPacket } from '../types';

interface PacketInspectorProps {
  packets: CapturedTcpPacket[];
}

export const PacketInspector: React.FC<PacketInspectorProps> = ({ packets }) => {
  const [selectedPacket, setSelectedPacket] = useState<CapturedTcpPacket | null>(
    packets.length > 0 ? packets[0] : null
  );

  return (
    <div className="flex flex-col h-[calc(100vh-65px)] bg-[#111214] text-[#dbdee1] select-none p-3 gap-3 overflow-hidden">
      {/* Title Bar & Framing Theory Banner */}
      <div className="bg-[#1e1f22] p-3 rounded-xl border border-[#313338] flex flex-col md:flex-row items-start md:items-center justify-between gap-2 text-xs">
        <div className="flex items-center space-x-2.5">
          <div className="p-2 rounded-lg bg-[#5865f2]/20 text-[#5865f2]">
            <Binary className="w-5 h-5" />
          </div>
          <div>
            <h2 className="font-bold text-sm text-[#f2f3f5]">TCP Packet Framing & Protocol Inspector</h2>
            <p className="text-[#949ba4]">
              Visualizing the 4-byte Big-Endian Length Prefix (<code className="text-[#57f287]">!I</code> struct framing) preventing TCP stream coalescence.
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-2 bg-[#2b2d31] px-3 py-1.5 rounded-lg border border-[#383a40]">
          <span className="text-[#949ba4]">Packets Captured:</span>
          <span className="font-mono font-bold text-[#57f287]">{packets.length}</span>
        </div>
      </div>

      {/* Main Split Grid: Packet List on Left, Packet Dissection on Right */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-12 gap-3 overflow-hidden">
        {/* Left Column: Packet Stream Table */}
        <div className="col-span-12 md:col-span-7 bg-[#1e1f22] rounded-xl border border-[#313338] flex flex-col overflow-hidden">
          <div className="bg-[#2b2d31] px-3 py-2 border-b border-[#383a40] text-xs font-bold text-[#f2f3f5] flex items-center justify-between">
            <span>Captured TCP Stream Frames</span>
            <span className="text-[10px] text-[#949ba4]">Click to dissect frame</span>
          </div>

          <div className="flex-1 overflow-y-auto">
            <table className="w-full text-left border-collapse text-xs font-mono">
              <thead className="bg-[#232428] text-[#949ba4] sticky top-0 border-b border-[#313338]">
                <tr>
                  <th className="p-2">Time</th>
                  <th className="p-2">Source → Target</th>
                  <th className="p-2">Type</th>
                  <th className="p-2">Framing Header</th>
                  <th className="p-2">Length</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#2b2d31]">
                {packets.map((pkt) => {
                  const isSelected = selectedPacket?.id === pkt.id;
                  return (
                    <tr
                      key={pkt.id}
                      onClick={() => setSelectedPacket(pkt)}
                      className={`cursor-pointer transition-colors ${
                        isSelected
                          ? 'bg-[#5865f2]/20 text-white'
                          : 'hover:bg-[#2b2d31] text-[#dbdee1]'
                      }`}
                    >
                      <td className="p-2 text-[#80848e]">{pkt.timestamp}</td>
                      <td className="p-2 font-medium">
                        <span className="text-[#5865f2]">{pkt.source}</span> → <span className="text-[#57f287]">{pkt.destination}</span>
                      </td>
                      <td className="p-2">
                        <span className="px-1.5 py-0.5 rounded text-[10px] bg-[#35373c] text-[#f2f3f5] font-bold">
                          {pkt.messageType}
                        </span>
                      </td>
                      <td className="p-2 text-[#fee75c] font-bold">
                        {pkt.headerBytesHex}
                      </td>
                      <td className="p-2 text-[#949ba4]">
                        {pkt.payloadLength} B
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column: Deep Packet Dissection View */}
        <div className="col-span-12 md:col-span-5 bg-[#1e1f22] rounded-xl border border-[#313338] flex flex-col overflow-hidden">
          <div className="bg-[#2b2d31] px-3 py-2 border-b border-[#383a40] text-xs font-bold text-[#f2f3f5] flex items-center space-x-2">
            <Layers className="w-4 h-4 text-[#5865f2]" />
            <span>Packet Dissection & Layer Breakdown</span>
          </div>

          {selectedPacket ? (
            <div className="flex-1 p-3 overflow-y-auto space-y-4 text-xs">
              {/* Layer 4: Transport Layer */}
              <div className="bg-[#232428] p-3 rounded-lg border border-[#383a40] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#57f287] text-[11px] flex items-center space-x-1.5">
                    <Shield className="w-3.5 h-3.5" />
                    <span>Layer 4: TCP Segment</span>
                  </span>
                  <span className="text-[10px] bg-[#57f287]/20 text-[#57f287] px-1.5 py-0.5 rounded font-mono">
                    SOCK_STREAM
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px] font-mono text-[#949ba4]">
                  <div>Source: <span className="text-[#dbdee1]">{selectedPacket.source}</span></div>
                  <div>Destination: <span className="text-[#dbdee1]">{selectedPacket.destination}</span></div>
                  <div>Protocol: <span className="text-[#dbdee1]">TCP (IPv4)</span></div>
                  <div>Flags: <span className="text-[#57f287]">PSH, ACK</span></div>
                </div>
              </div>

              {/* Layer 7: Application Framing Header */}
              <div className="bg-[#232428] p-3 rounded-lg border border-[#383a40] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#fee75c] text-[11px] flex items-center space-x-1.5">
                    <Binary className="w-3.5 h-3.5" />
                    <span>Application Framing Header (4 Bytes)</span>
                  </span>
                  <span className="text-[10px] bg-[#fee75c]/20 text-[#fee75c] px-1.5 py-0.5 rounded font-mono">
                    struct.pack('!I', {selectedPacket.payloadLength})
                  </span>
                </div>
                <div className="p-2 bg-[#18191c] rounded font-mono text-center text-[#fee75c] tracking-widest text-sm font-bold border border-[#313338]">
                  {selectedPacket.headerBytesHex}
                </div>
                <p className="text-[11px] text-[#949ba4] leading-normal">
                  Network Byte Order (Big-Endian) 32-bit unsigned integer stating the incoming payload is exactly <strong className="text-[#f2f3f5]">{selectedPacket.payloadLength} bytes</strong>.
                </p>
              </div>

              {/* Decoded Application JSON */}
              <div className="bg-[#232428] p-3 rounded-lg border border-[#383a40] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#00b0f4] text-[11px] flex items-center space-x-1.5">
                    <FileCode className="w-3.5 h-3.5" />
                    <span>Decoded Application Payload (JSON)</span>
                  </span>
                  <span className="text-[10px] text-[#949ba4]">UTF-8 String</span>
                </div>
                <pre className="p-2.5 bg-[#111214] text-[#dbdee1] rounded font-mono text-[11px] overflow-x-auto max-h-48 border border-[#313338]">
                  {JSON.stringify(JSON.parse(selectedPacket.rawJson), null, 2)}
                </pre>
              </div>
            </div>
          ) : (
            <div className="flex-1 flex items-center justify-center text-[#80848e] text-xs">
              Select a captured packet to view frame dissection
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
