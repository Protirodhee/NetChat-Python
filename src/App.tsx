/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { Header, ActiveTab } from './components/Header';
import { ComputerLabDemo } from './components/ComputerLabDemo';
import { PacketInspector } from './components/PacketInspector';
import { VivaGuide } from './components/VivaGuide';
import { TestResultsView } from './components/TestResultsView';
import { CapturedTcpPacket } from './types';

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('lab');
  const [capturedPackets, setCapturedPackets] = useState<CapturedTcpPacket[]>([
    {
      id: 'init-1',
      timestamp: '10:00:01',
      source: 'Client A (192.168.1.101)',
      destination: 'Server (192.168.1.50)',
      protocol: 'TCP',
      headerBytesHex: '00 00 00 3C',
      payloadLength: 60,
      messageType: 'LOGIN',
      rawJson: JSON.stringify({ type: 'LOGIN', username: 'Alice', password: '***' }),
      direction: 'CLIENT_TO_SERVER'
    },
    {
      id: 'init-2',
      timestamp: '10:00:02',
      source: 'Server (192.168.1.50)',
      destination: 'Client A (192.168.1.101)',
      protocol: 'TCP',
      headerBytesHex: '00 00 00 48',
      payloadLength: 72,
      messageType: 'LOGIN_SUCCESS',
      rawJson: JSON.stringify({ type: 'LOGIN_SUCCESS', username: 'Alice', online_users: ['Alice'] }),
      direction: 'SERVER_TO_CLIENT'
    },
    {
      id: 'init-3',
      timestamp: '10:00:05',
      source: 'Client A (192.168.1.101)',
      destination: 'Server (192.168.1.50)',
      protocol: 'TCP',
      headerBytesHex: '00 00 00 5E',
      payloadLength: 94,
      messageType: 'CHAT_MESSAGE',
      rawJson: JSON.stringify({ type: 'CHAT_MESSAGE', sender: 'Alice', receiver: 'ALL', content: 'Hello everyone!' }),
      direction: 'CLIENT_TO_SERVER'
    }
  ]);

  const handlePacketCaptured = (packet: CapturedTcpPacket) => {
    setCapturedPackets(prev => [packet, ...prev]);
  };

  return (
    <div id="networkchat-app-root" className="min-h-screen bg-[#111214] text-[#dbdee1] flex flex-col font-sans antialiased select-none">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        serverRunning={true}
        onlineCount={2}
      />

      <main className="flex-1 overflow-hidden">
        {activeTab === 'lab' && (
          <ComputerLabDemo onPacketCaptured={handlePacketCaptured} />
        )}
        {activeTab === 'packets' && (
          <PacketInspector packets={capturedPackets} />
        )}
        {activeTab === 'viva' && (
          <VivaGuide />
        )}
        {activeTab === 'tests' && (
          <TestResultsView />
        )}
      </main>
    </div>
  );
}
