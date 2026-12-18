import React, { useState, useEffect, useRef } from 'react';
import { 
  Server, 
  Monitor, 
  Send, 
  Paperclip, 
  Download, 
  Smile, 
  Hash, 
  User, 
  Check, 
  Power, 
  FileText, 
  Image as ImageIcon, 
  File,
  X,
  Play, 
  Layers
} from 'lucide-react';
import { ChatMessage, ServerLogEntry, CapturedTcpPacket } from '../types';

interface ComputerLabDemoProps {
  onPacketCaptured: (packet: CapturedTcpPacket) => void;
}

interface StagedDeviceFile {
  name: string;
  size: number;
  type: 'pdf' | 'doc' | 'image' | 'text' | 'other';
  dataUrl?: string;
  previewUrl?: string;
}

const getFileCategory = (fileName: string, mimeType?: string): 'pdf' | 'doc' | 'image' | 'text' | 'other' => {
  const lower = fileName.toLowerCase();
  if (lower.endsWith('.pdf') || mimeType === 'application/pdf') return 'pdf';
  if (
    lower.endsWith('.doc') ||
    lower.endsWith('.docx') ||
    mimeType === 'application/msword' ||
    mimeType === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  ) return 'doc';
  if (
    lower.endsWith('.txt') ||
    mimeType === 'text/plain'
  ) return 'text';
  if (
    lower.endsWith('.png') ||
    lower.endsWith('.jpg') ||
    lower.endsWith('.jpeg') ||
    (mimeType && mimeType.startsWith('image/'))
  ) return 'image';
  return 'other';
};

const formatBytes = (bytes: number): string => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
};

const renderFileIcon = (fileType: string) => {
  switch (fileType) {
    case 'pdf':
      return <FileText className="w-5 h-5 text-[#ed4245]" />;
    case 'doc':
      return <FileText className="w-5 h-5 text-[#5865f2]" />;
    case 'text':
      return <FileText className="w-5 h-5 text-[#949ba4]" />;
    case 'image':
      return <ImageIcon className="w-5 h-5 text-[#57f287]" />;
    default:
      return <File className="w-5 h-5 text-[#dbdee1]" />;
  }
};

export const ComputerLabDemo: React.FC<ComputerLabDemoProps> = ({ onPacketCaptured }) => {
  // Active layout view: 'all' | 'c1' | 'c2' | 'c3'
  const [viewMode, setViewMode] = useState<'all' | 'c1' | 'c2' | 'c3'>('all');

  // Server state
  const [serverActive, setServerActive] = useState(true);
  const [serverLogs, setServerLogs] = useState<ServerLogEntry[]>([
    { id: '1', timestamp: '10:00:00', level: 'INFO', tag: 'SOCKET', message: 'Master TCP socket created (AF_INET, SOCK_STREAM)' },
    { id: '2', timestamp: '10:00:00', level: 'INFO', tag: 'BIND', message: 'Bound to interface 0.0.0.0:8888 with SO_REUSEADDR' },
    { id: '3', timestamp: '10:00:00', level: 'INFO', tag: 'LISTEN', message: 'Listening with backlog queue depth = 50' },
    { id: '4', timestamp: '10:00:01', level: 'INFO', tag: 'ACCEPT', message: 'TCP 3-way handshake established from 192.168.1.101:54210' },
    { id: '5', timestamp: '10:00:01', level: 'INFO', tag: 'AUTH', message: 'User "Alice" authenticated via PBKDF2 salt-hash' },
    { id: '6', timestamp: '10:00:02', level: 'INFO', tag: 'ACCEPT', message: 'TCP 3-way handshake established from 192.168.1.102:54212' },
    { id: '7', timestamp: '10:00:02', level: 'INFO', tag: 'AUTH', message: 'User "Bob" authenticated via PBKDF2 salt-hash' },
  ]);

  // Client A (Alice) state
  const [aliceConnected, setAliceConnected] = useState(true);
  const [aliceTarget, setAliceTarget] = useState<'ALL' | 'Bob'>('ALL');
  const [aliceInput, setAliceInput] = useState('');
  const [aliceStagedFile, setAliceStagedFile] = useState<StagedDeviceFile | null>(null);
  const aliceFileInputRef = useRef<HTMLInputElement>(null);

  // Client B (Bob) state
  const [bobConnected, setBobConnected] = useState(true);
  const [bobTarget, setBobTarget] = useState<'ALL' | 'Alice'>('ALL');
  const [bobInput, setBobInput] = useState('');
  const [bobStagedFile, setBobStagedFile] = useState<StagedDeviceFile | null>(null);
  const bobFileInputRef = useRef<HTMLInputElement>(null);

  // Download notification toast
  const [downloadNotice, setDownloadNotice] = useState<string | null>(null);

  // Global Chat messages synchronized through the central server
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'm1',
      sender: 'Alice',
      receiver: 'ALL',
      content: 'Hello everyone! Client A is connected to the TCP Socket server.',
      timestamp: '10:00:05',
      type: 'TEXT'
    },
    {
      id: 'm2',
      sender: 'Bob',
      receiver: 'ALL',
      content: 'Hey Alice! Client B is online as well. Networking protocol verified.',
      timestamp: '10:00:08',
      type: 'TEXT'
    }
  ]);

  const logEndRef = useRef<HTMLDivElement>(null);
  const aliceChatEndRef = useRef<HTMLDivElement>(null);
  const bobChatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [serverLogs]);

  useEffect(() => {
    aliceChatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    bobChatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const addLog = (level: 'INFO' | 'CHAT' | 'WARN' | 'ERROR', tag: string, message: string) => {
    const time = new Date().toTimeString().split(' ')[0];
    setServerLogs(prev => [...prev, { id: Math.random().toString(), timestamp: time, level, tag, message }]);
  };

  const capturePacket = (
    source: string,
    destination: string,
    messageType: string,
    payloadObj: any,
    direction: 'CLIENT_TO_SERVER' | 'SERVER_TO_CLIENT'
  ) => {
    const jsonStr = JSON.stringify(payloadObj);
    const byteLength = new TextEncoder().encode(jsonStr).length;
    // 4-byte big endian hex representation
    const hex = byteLength.toString(16).padStart(8, '0').match(/../g)?.join(' ') || '00 00 00 00';

    onPacketCaptured({
      id: Math.random().toString(),
      timestamp: new Date().toTimeString().split(' ')[0],
      source,
      destination,
      protocol: 'TCP',
      headerBytesHex: hex.toUpperCase(),
      payloadLength: byteLength,
      messageType,
      rawJson: jsonStr,
      direction
    });
  };

  // Real Device File Selection Handler for Alice
  const handleAliceFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const fileType = getFileCategory(file.name, file.type);
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result as string;
      setAliceStagedFile({
        name: file.name,
        size: file.size,
        type: fileType,
        dataUrl,
        previewUrl: fileType === 'image' ? dataUrl : undefined
      });
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  // Real Device File Selection Handler for Bob
  const handleBobFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const fileType = getFileCategory(file.name, file.type);
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result as string;
      setBobStagedFile({
        name: file.name,
        size: file.size,
        type: fileType,
        dataUrl,
        previewUrl: fileType === 'image' ? dataUrl : undefined
      });
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  // Alice sends message or real file
  const handleAliceSend = () => {
    if (!aliceConnected || !serverActive) return;

    if (aliceStagedFile) {
      const fileId = Math.random().toString(36).substring(2, 9);
      const newMsg: ChatMessage = {
        id: Math.random().toString(),
        sender: 'Alice',
        receiver: aliceTarget,
        content: `[FILE:${fileId}:${aliceStagedFile.name}:${aliceStagedFile.size}:${aliceStagedFile.type}]`,
        timestamp: new Date().toTimeString().split(' ')[0],
        type: 'FILE',
        fileMetadata: {
          file_id: fileId,
          file_name: aliceStagedFile.name,
          file_size: aliceStagedFile.size,
          file_type: aliceStagedFile.type,
          file_data_url: aliceStagedFile.dataUrl
        }
      };

      setMessages(prev => [...prev, newMsg]);
      addLog('INFO', 'FILE_UPLOAD', `Alice uploaded "${aliceStagedFile.name}" (${formatBytes(aliceStagedFile.size)}) from device storage -> Saved to server/uploads/${fileId}_${aliceStagedFile.name}`);
      
      capturePacket('Alice (192.168.1.101)', 'Server (192.168.1.50)', 'FILE_TRANSFER', {
        type: 'FILE_TRANSFER',
        sender: 'Alice',
        receiver: aliceTarget,
        file_name: aliceStagedFile.name,
        file_size: aliceStagedFile.size,
        file_type: aliceStagedFile.type,
        file_id: fileId
      }, 'CLIENT_TO_SERVER');

      setAliceStagedFile(null);
      return;
    }

    if (!aliceInput.trim()) return;

    const newMsg: ChatMessage = {
      id: Math.random().toString(),
      sender: 'Alice',
      receiver: aliceTarget,
      content: aliceInput.trim(),
      timestamp: new Date().toTimeString().split(' ')[0],
      type: aliceTarget === 'ALL' ? 'TEXT' : 'PRIVATE_TEXT'
    };

    setMessages(prev => [...prev, newMsg]);
    setAliceInput('');

    addLog('CHAT', aliceTarget === 'ALL' ? 'GROUP' : 'PRIVATE', `[Alice -> ${aliceTarget}]: ${newMsg.content}`);
    
    capturePacket('Alice (192.168.1.101)', 'Server (192.168.1.50)', aliceTarget === 'ALL' ? 'CHAT_MESSAGE' : 'PRIVATE_MESSAGE', {
      type: aliceTarget === 'ALL' ? 'CHAT_MESSAGE' : 'PRIVATE_MESSAGE',
      sender: 'Alice',
      receiver: aliceTarget,
      content: newMsg.content
    }, 'CLIENT_TO_SERVER');
  };

  // Bob sends message or real file
  const handleBobSend = () => {
    if (!bobConnected || !serverActive) return;

    if (bobStagedFile) {
      const fileId = Math.random().toString(36).substring(2, 9);
      const newMsg: ChatMessage = {
        id: Math.random().toString(),
        sender: 'Bob',
        receiver: bobTarget,
        content: `[FILE:${fileId}:${bobStagedFile.name}:${bobStagedFile.size}:${bobStagedFile.type}]`,
        timestamp: new Date().toTimeString().split(' ')[0],
        type: 'FILE',
        fileMetadata: {
          file_id: fileId,
          file_name: bobStagedFile.name,
          file_size: bobStagedFile.size,
          file_type: bobStagedFile.type,
          file_data_url: bobStagedFile.dataUrl
        }
      };

      setMessages(prev => [...prev, newMsg]);
      addLog('INFO', 'FILE_UPLOAD', `Bob uploaded "${bobStagedFile.name}" (${formatBytes(bobStagedFile.size)}) from device storage -> Saved to server/uploads/${fileId}_${bobStagedFile.name}`);
      
      capturePacket('Bob (192.168.1.102)', 'Server (192.168.1.50)', 'FILE_TRANSFER', {
        type: 'FILE_TRANSFER',
        sender: 'Bob',
        receiver: bobTarget,
        file_name: bobStagedFile.name,
        file_size: bobStagedFile.size,
        file_type: bobStagedFile.type,
        file_id: fileId
      }, 'CLIENT_TO_SERVER');

      setBobStagedFile(null);
      return;
    }

    if (!bobInput.trim()) return;

    const newMsg: ChatMessage = {
      id: Math.random().toString(),
      sender: 'Bob',
      receiver: bobTarget,
      content: bobInput.trim(),
      timestamp: new Date().toTimeString().split(' ')[0],
      type: bobTarget === 'ALL' ? 'TEXT' : 'PRIVATE_TEXT'
    };

    setMessages(prev => [...prev, newMsg]);
    setBobInput('');

    addLog('CHAT', bobTarget === 'ALL' ? 'GROUP' : 'PRIVATE', `[Bob -> ${bobTarget}]: ${newMsg.content}`);

    capturePacket('Bob (192.168.1.102)', 'Server (192.168.1.50)', bobTarget === 'ALL' ? 'CHAT_MESSAGE' : 'PRIVATE_MESSAGE', {
      type: bobTarget === 'ALL' ? 'CHAT_MESSAGE' : 'PRIVATE_MESSAGE',
      sender: 'Bob',
      receiver: bobTarget,
      content: newMsg.content
    }, 'CLIENT_TO_SERVER');
  };

  // Download real uploaded file
  const handleDownload = (msg: ChatMessage, clientName: string) => {
    if (!msg.fileMetadata) return;
    const { file_name, file_data_url } = msg.fileMetadata;

    if (file_data_url) {
      const link = document.createElement('a');
      link.href = file_data_url;
      link.download = file_name;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }

    addLog('INFO', 'FILE_SERVE', `Delivered binary file "${file_name}" via TCP stream to ${clientName}`);
    setDownloadNotice(`${clientName} downloaded "${file_name}" successfully!`);
    setTimeout(() => setDownloadNotice(null), 3000);
  };

  const triggerStepDemo = async () => {
    addLog('INFO', 'DEMO', '>>> Starting College Presentation Demonstration Sequence <<<');
    
    // Step 1: Alice sends group greeting
    setAliceInput('Good morning professor! Demonstrating Computer Networks TCP Chat.');
    setTimeout(() => {
      const msg1: ChatMessage = {
        id: Math.random().toString(),
        sender: 'Alice',
        receiver: 'ALL',
        content: 'Good morning professor! Demonstrating Computer Networks TCP Chat.',
        timestamp: new Date().toTimeString().split(' ')[0],
        type: 'TEXT'
      };
      setMessages(prev => [...prev, msg1]);
      setAliceInput('');
      addLog('CHAT', 'GROUP', '[Alice -> ALL]: Good morning professor! Demonstrating Computer Networks TCP Chat.');

      // Step 2: Bob sends private message to Alice
      setTimeout(() => {
        const msg2: ChatMessage = {
          id: Math.random().toString(),
          sender: 'Bob',
          receiver: 'Alice',
          content: 'TCP socket connection acknowledged across client descriptor fd#4.',
          timestamp: new Date().toTimeString().split(' ')[0],
          type: 'PRIVATE_TEXT'
        };
        setMessages(prev => [...prev, msg2]);
        addLog('CHAT', 'PRIVATE', '[Bob -> Alice] (PRIVATE): TCP socket connection acknowledged across client descriptor fd#4.');

        // Step 3: Alice prompts real file upload
        setTimeout(() => {
          const promptMsg: ChatMessage = {
            id: Math.random().toString(),
            sender: 'Alice',
            receiver: 'ALL',
            content: 'Ready for live file transfer! Click the "Attach File" paperclip button to choose any real PDF, Word doc, TXT, or image directly from your device storage.',
            timestamp: new Date().toTimeString().split(' ')[0],
            type: 'TEXT'
          };
          setMessages(prev => [...prev, promptMsg]);
          addLog('INFO', 'DEMO', 'File transfer ready: Select any real device file using the Attach button.');
        }, 1200);
      }, 1200);
    }, 800);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-65px)] bg-[#111214] text-[#dbdee1] select-none overflow-hidden">
      {/* Top Controls Toolbar */}
      <div className="bg-[#1e1f22] border-b border-[#313338] px-4 py-2 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center space-x-2">
          <span className="font-bold text-[#f2f3f5] flex items-center space-x-1.5">
            <Layers className="w-4 h-4 text-[#5865f2]" />
            <span>Multi-Machine Demonstration Environment</span>
          </span>
          <span className="text-[#80848e] hidden sm:inline">|</span>
          <span className="text-[#949ba4] hidden sm:inline">Simulating 3 Independent Hardware Nodes communicating via TCP/IP</span>
        </div>

        <div className="flex items-center space-x-2">
          {/* Quick Demo Script Button */}
          <button
            onClick={triggerStepDemo}
            className="flex items-center space-x-1.5 px-2.5 py-1 rounded bg-[#5865f2] hover:bg-[#4752c4] text-white font-medium transition-colors shadow-sm"
            title="Auto-run full viva demonstration sequence"
          >
            <Play className="w-3 h-3 fill-current" />
            <span>Auto Viva Demo</span>
          </button>

          {/* View Mode Switcher */}
          <div className="flex items-center bg-[#2b2d31] p-0.5 rounded-lg border border-[#383a40]">
            <button
              onClick={() => setViewMode('all')}
              className={`px-2 py-0.5 rounded font-medium ${viewMode === 'all' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:text-[#dbdee1]'}`}
              title="Show all 3 nodes side-by-side"
            >
              All 3 Nodes
            </button>
            <button
              onClick={() => setViewMode('c1')}
              className={`px-2 py-0.5 rounded font-medium ${viewMode === 'c1' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:text-[#dbdee1]'}`}
              title="Focus Computer 1 (Server)"
            >
              Comp 1: Server
            </button>
            <button
              onClick={() => setViewMode('c2')}
              className={`px-2 py-0.5 rounded font-medium ${viewMode === 'c2' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:text-[#dbdee1]'}`}
              title="Focus Computer 2 (Client A: Alice)"
            >
              Comp 2: Alice
            </button>
            <button
              onClick={() => setViewMode('c3')}
              className={`px-2 py-0.5 rounded font-medium ${viewMode === 'c3' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:text-[#dbdee1]'}`}
              title="Focus Computer 3 (Client B: Bob)"
            >
              Comp 3: Bob
            </button>
          </div>
        </div>
      </div>

      {/* Download Notification Toast */}
      {downloadNotice && (
        <div className="absolute top-16 right-6 z-50 bg-[#248046] text-white px-4 py-2.5 rounded-xl shadow-xl flex items-center space-x-2 text-xs font-semibold animate-in fade-in slide-in-from-top-4">
          <Check className="w-4 h-4 text-white" />
          <span>{downloadNotice}</span>
        </div>
      )}

      {/* Main Multi-Node Stage */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-12 gap-2 p-2 overflow-hidden">
        {/* =========================================================================
            COMPUTER 1: CENTRAL TCP SERVER CONSOLE
           ========================================================================= */}
        {(viewMode === 'all' || viewMode === 'c1') && (
          <div className={`${viewMode === 'all' ? 'col-span-12 md:col-span-4' : 'col-span-12'} flex flex-col bg-[#1e1f22] rounded-xl border border-[#313338] overflow-hidden shadow-sm`}>
            {/* Header */}
            <div className="bg-[#2b2d31] px-3 py-2 border-b border-[#383a40] flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <div className="w-2.5 h-2.5 rounded-full bg-[#57f287] animate-pulse" />
                <div className="flex items-center space-x-1.5">
                  <Server className="w-4 h-4 text-[#57f287]" />
                  <span className="font-bold text-xs text-[#f2f3f5]">Computer 1: TCP Server</span>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <span className="text-[10px] px-2 py-0.5 rounded bg-[#1e1f22] text-[#57f287] font-mono border border-[#383a40]">
                  0.0.0.0:8888
                </span>
                <button
                  onClick={() => setServerActive(!serverActive)}
                  className={`p-1 rounded transition-colors ${serverActive ? 'text-[#57f287] hover:bg-[#35373c]' : 'text-[#ed4245] hover:bg-[#35373c]'}`}
                  title={serverActive ? 'Server listening' : 'Server paused'}
                >
                  <Power className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Server Metrics Bar */}
            <div className="bg-[#18191c] px-3 py-1.5 border-b border-[#313338] flex items-center justify-between text-[10px] text-[#949ba4]">
              <span>Backlog: <strong className="text-[#f2f3f5]">50</strong></span>
              <span>Active Threads: <strong className="text-[#57f287]">{aliceConnected && bobConnected ? 3 : 2}</strong></span>
              <span>Clients: <strong className="text-[#f2f3f5]">{[aliceConnected && 'Alice', bobConnected && 'Bob'].filter(Boolean).length}</strong></span>
              <span>DB: <strong className="text-[#f2f3f5]">SQLite3</strong></span>
            </div>

            {/* Live Terminal Log Stream */}
            <div className="flex-1 p-2 font-mono text-[11px] overflow-y-auto space-y-1.5 bg-[#111214]">
              {serverLogs.map((log) => (
                <div key={log.id} className="leading-tight flex items-start space-x-1.5">
                  <span className="text-[#6d6f78] shrink-0">[{log.timestamp}]</span>
                  <span
                    className={`font-bold px-1 rounded text-[9px] shrink-0 ${
                      log.level === 'INFO'
                        ? 'text-[#57f287] bg-[#57f287]/10'
                        : log.level === 'CHAT'
                        ? 'text-[#00b0f4] bg-[#00b0f4]/10'
                        : log.level === 'WARN'
                        ? 'text-[#fee75c] bg-[#fee75c]/10'
                        : 'text-[#ed4245] bg-[#ed4245]/10'
                    }`}
                  >
                    {log.tag}
                  </span>
                  <span className="text-[#dbdee1] break-all">{log.message}</span>
                </div>
              ))}
              <div ref={logEndRef} />
            </div>

            {/* Server Footer: Connected Sockets Registry */}
            <div className="bg-[#2b2d31] p-2 border-t border-[#313338] text-[10px]">
              <div className="text-[#949ba4] font-semibold mb-1 flex items-center justify-between">
                <span>ACTIVE CLIENT SOCKET DESCRIPTORS</span>
                <span className="text-[#57f287]">Thread-per-Client Model</span>
              </div>
              <div className="space-y-1 font-mono">
                {aliceConnected && (
                  <div className="flex items-center justify-between bg-[#1e1f22] px-2 py-1 rounded border border-[#383a40]">
                    <span className="text-[#5865f2] font-bold">fd#3: Alice</span>
                    <span className="text-[#949ba4]">192.168.1.101:54210</span>
                    <span className="text-[#57f287]">CONNECTED</span>
                  </div>
                )}
                {bobConnected && (
                  <div className="flex items-center justify-between bg-[#1e1f22] px-2 py-1 rounded border border-[#383a40]">
                    <span className="text-[#5865f2] font-bold">fd#4: Bob</span>
                    <span className="text-[#949ba4]">192.168.1.102:54212</span>
                    <span className="text-[#57f287]">CONNECTED</span>
                  </div>
                )}
                {!aliceConnected && !bobConnected && (
                  <div className="text-center text-[#80848e] py-1">No active client sockets connected</div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* =========================================================================
            COMPUTER 2: CLIENT A (ALICE)
           ========================================================================= */}
        {(viewMode === 'all' || viewMode === 'c2') && (
          <div className={`${viewMode === 'all' ? 'col-span-12 md:col-span-4' : 'col-span-12'} flex flex-col bg-[#1e1f22] rounded-xl border border-[#313338] overflow-hidden shadow-sm`}>
            {/* Header */}
            <div className="bg-[#2b2d31] px-3 py-2 border-b border-[#383a40] flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Monitor className="w-4 h-4 text-[#5865f2]" />
                <span className="font-bold text-xs text-[#f2f3f5]">Computer 2: Client A (Alice)</span>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setAliceConnected(!aliceConnected)}
                  className={`text-[10px] px-2 py-0.5 rounded font-medium border transition-colors ${
                    aliceConnected
                      ? 'bg-[#248046]/20 text-[#57f287] border-[#248046]/40'
                      : 'bg-[#ed4245]/20 text-[#ed4245] border-[#ed4245]/40'
                  }`}
                >
                  {aliceConnected ? 'TCP Connected' : 'Disconnected'}
                </button>
              </div>
            </div>

            {/* Alice Navigation & Target Switcher */}
            <div className="bg-[#232428] px-3 py-1.5 border-b border-[#313338] flex items-center justify-between text-xs">
              <div className="flex items-center space-x-1">
                <button
                  onClick={() => setAliceTarget('ALL')}
                  className={`px-2 py-0.5 rounded flex items-center space-x-1 font-semibold text-[11px] ${
                    aliceTarget === 'ALL' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:bg-[#2b2d31]'
                  }`}
                >
                  <Hash className="w-3 h-3" />
                  <span>Group Chat</span>
                </button>

                <button
                  onClick={() => setAliceTarget('Bob')}
                  className={`px-2 py-0.5 rounded flex items-center space-x-1 font-semibold text-[11px] ${
                    aliceTarget === 'Bob' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:bg-[#2b2d31]'
                  }`}
                >
                  <User className="w-3 h-3" />
                  <span>@Bob</span>
                </button>
              </div>

              <span className="text-[10px] text-[#80848e]">User: <strong className="text-[#f2f3f5]">Alice</strong></span>
            </div>

            {/* Alice Messages Scroll Area */}
            <div className="flex-1 p-3 overflow-y-auto space-y-3 bg-[#313338]">
              {messages
                .filter(m => (aliceTarget === 'ALL' && m.receiver === 'ALL') || (aliceTarget === 'Bob' && (m.receiver === 'Bob' || (m.sender === 'Bob' && m.receiver === 'Alice'))))
                .map(msg => {
                  const isMe = msg.sender === 'Alice';
                  return (
                    <div key={msg.id} className={`flex flex-col ${isMe ? 'items-end' : 'items-start'}`}>
                      <div className="flex items-center space-x-1.5 text-[10px] text-[#949ba4] mb-0.5">
                        <span className={`font-bold ${isMe ? 'text-[#57f287]' : 'text-[#5865f2]'}`}>{isMe ? 'You (Alice)' : msg.sender}</span>
                        <span>{msg.timestamp}</span>
                      </div>

                      {msg.type === 'FILE' && msg.fileMetadata ? (
                        <div className="bg-[#1e1f22] p-2.5 rounded-lg border border-[#383a40] max-w-[85%] flex items-center space-x-2.5 shadow-sm">
                          <div className="p-2 rounded bg-[#2b2d31] shrink-0">
                            {renderFileIcon(msg.fileMetadata.file_type)}
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-bold text-[#f2f3f5] truncate">{msg.fileMetadata.file_name}</p>
                            <p className="text-[10px] text-[#949ba4]">{formatBytes(msg.fileMetadata.file_size)} • {msg.fileMetadata.file_type.toUpperCase()}</p>
                          </div>
                          <button
                            onClick={() => handleDownload(msg, 'Alice')}
                            className="p-1.5 rounded bg-[#5865f2] hover:bg-[#4752c4] text-white transition-colors shrink-0"
                            title={`Download ${msg.fileMetadata.file_name}`}
                            aria-label="Download uploaded file"
                          >
                            <Download className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      ) : (
                        <div className={`px-3 py-1.5 rounded-xl text-xs max-w-[85%] leading-relaxed ${isMe ? 'bg-[#248046] text-white rounded-tr-none' : 'bg-[#2b2d31] text-[#f2f3f5] rounded-tl-none border border-[#383a40]'}`}>
                          {msg.content}
                        </div>
                      )}
                    </div>
                  );
                })}
              <div ref={aliceChatEndRef} />
            </div>

            {/* Alice Staged File Banner (Real Device File) */}
            {aliceStagedFile && (
              <div className="bg-[#232428] px-3 py-2 border-t border-[#313338] flex items-center justify-between text-xs animate-in fade-in">
                <div className="flex items-center space-x-2.5 min-w-0">
                  <div className="p-1.5 rounded bg-[#2b2d31] shrink-0">
                    {renderFileIcon(aliceStagedFile.type)}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-[#f2f3f5] truncate max-w-[180px] sm:max-w-[240px]">
                      {aliceStagedFile.name}
                    </p>
                    <p className="text-[10px] text-[#949ba4]">
                      {formatBytes(aliceStagedFile.size)} • Ready to send
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setAliceStagedFile(null)}
                  className="p-1 rounded text-[#949ba4] hover:text-[#ed4245] hover:bg-[#35373c] transition-colors"
                  title="Remove selected file"
                  aria-label="Remove attached file"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}

            {/* Alice Input Controls with Real Device File Input */}
            <div className="bg-[#2b2d31] p-2 border-t border-[#383a40] flex items-center space-x-1.5">
              {/* Real device native file picker */}
              <input
                type="file"
                ref={aliceFileInputRef}
                onChange={handleAliceFileSelect}
                accept=".pdf,.doc,.docx,.txt,.jpg,.jpeg,.png,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,image/jpeg,image/png"
                className="hidden"
                id="alice-device-file-input"
              />

              <button
                type="button"
                onClick={() => aliceFileInputRef.current?.click()}
                disabled={!aliceConnected}
                className="p-2 rounded text-[#949ba4] hover:text-[#f2f3f5] hover:bg-[#35373c] disabled:opacity-40 transition-colors flex items-center space-x-1 min-h-[36px] min-w-[36px] touch-manipulation"
                title="Choose File from your device (PDF, DOC, DOCX, TXT, JPG, PNG)"
                aria-label="Attach File from device"
              >
                <Paperclip className="w-4 h-4" />
                <span className="text-[11px] font-medium hidden sm:inline">Attach</span>
              </button>

              <button
                type="button"
                onClick={() => setAliceInput(prev => prev + ' 🚀')}
                disabled={!aliceConnected}
                className="p-2 rounded text-[#949ba4] hover:text-[#f2f3f5] hover:bg-[#35373c] disabled:opacity-40 transition-colors min-h-[36px] min-w-[36px] touch-manipulation"
                title="Add Emoji"
              >
                <Smile className="w-4 h-4" />
              </button>

              <input
                type="text"
                value={aliceInput}
                onChange={e => setAliceInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleAliceSend()}
                placeholder={aliceStagedFile ? `Click Send to upload "${aliceStagedFile.name}"...` : `Message ${aliceTarget === 'ALL' ? '#Group Chat' : '@Bob'}...`}
                disabled={!aliceConnected}
                className="flex-1 bg-[#383a40] text-xs text-[#f2f3f5] px-2.5 py-1.5 rounded-lg border-0 focus:outline-none focus:ring-1 focus:ring-[#5865f2] placeholder-[#80848e] min-h-[36px]"
              />

              <button
                type="button"
                onClick={handleAliceSend}
                disabled={!aliceConnected || (!aliceInput.trim() && !aliceStagedFile)}
                className="p-2 rounded bg-[#5865f2] hover:bg-[#4752c4] disabled:opacity-40 text-white transition-colors min-h-[36px] min-w-[36px] flex items-center justify-center touch-manipulation"
                title={aliceStagedFile ? "Send attached file" : "Send message"}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* =========================================================================
            COMPUTER 3: CLIENT B (BOB)
           ========================================================================= */}
        {(viewMode === 'all' || viewMode === 'c3') && (
          <div className={`${viewMode === 'all' ? 'col-span-12 md:col-span-4' : 'col-span-12'} flex flex-col bg-[#1e1f22] rounded-xl border border-[#313338] overflow-hidden shadow-sm`}>
            {/* Header */}
            <div className="bg-[#2b2d31] px-3 py-2 border-b border-[#383a40] flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Monitor className="w-4 h-4 text-[#5865f2]" />
                <span className="font-bold text-xs text-[#f2f3f5]">Computer 3: Client B (Bob)</span>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setBobConnected(!bobConnected)}
                  className={`text-[10px] px-2 py-0.5 rounded font-medium border transition-colors ${
                    bobConnected
                      ? 'bg-[#248046]/20 text-[#57f287] border-[#248046]/40'
                      : 'bg-[#ed4245]/20 text-[#ed4245] border-[#ed4245]/40'
                  }`}
                >
                  {bobConnected ? 'TCP Connected' : 'Disconnected'}
                </button>
              </div>
            </div>

            {/* Bob Navigation & Target Switcher */}
            <div className="bg-[#232428] px-3 py-1.5 border-b border-[#313338] flex items-center justify-between text-xs">
              <div className="flex items-center space-x-1">
                <button
                  onClick={() => setBobTarget('ALL')}
                  className={`px-2 py-0.5 rounded flex items-center space-x-1 font-semibold text-[11px] ${
                    bobTarget === 'ALL' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:bg-[#2b2d31]'
                  }`}
                >
                  <Hash className="w-3 h-3" />
                  <span>Group Chat</span>
                </button>

                <button
                  onClick={() => setBobTarget('Alice')}
                  className={`px-2 py-0.5 rounded flex items-center space-x-1 font-semibold text-[11px] ${
                    bobTarget === 'Alice' ? 'bg-[#5865f2] text-white' : 'text-[#949ba4] hover:bg-[#2b2d31]'
                  }`}
                >
                  <User className="w-3 h-3" />
                  <span>@Alice</span>
                </button>
              </div>

              <span className="text-[10px] text-[#80848e]">User: <strong className="text-[#f2f3f5]">Bob</strong></span>
            </div>

            {/* Bob Messages Scroll Area */}
            <div className="flex-1 p-3 overflow-y-auto space-y-3 bg-[#313338]">
              {messages
                .filter(m => (bobTarget === 'ALL' && m.receiver === 'ALL') || (bobTarget === 'Alice' && (m.receiver === 'Alice' || (m.sender === 'Alice' && m.receiver === 'Bob'))))
                .map(msg => {
                  const isMe = msg.sender === 'Bob';
                  return (
                    <div key={msg.id} className={`flex flex-col ${isMe ? 'items-end' : 'items-start'}`}>
                      <div className="flex items-center space-x-1.5 text-[10px] text-[#949ba4] mb-0.5">
                        <span className={`font-bold ${isMe ? 'text-[#57f287]' : 'text-[#5865f2]'}`}>{isMe ? 'You (Bob)' : msg.sender}</span>
                        <span>{msg.timestamp}</span>
                      </div>

                      {msg.type === 'FILE' && msg.fileMetadata ? (
                        <div className="bg-[#1e1f22] p-2.5 rounded-lg border border-[#383a40] max-w-[85%] flex items-center space-x-2.5 shadow-sm">
                          <div className="p-2 rounded bg-[#2b2d31] shrink-0">
                            {renderFileIcon(msg.fileMetadata.file_type)}
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-bold text-[#f2f3f5] truncate">{msg.fileMetadata.file_name}</p>
                            <p className="text-[10px] text-[#949ba4]">{formatBytes(msg.fileMetadata.file_size)} • {msg.fileMetadata.file_type.toUpperCase()}</p>
                          </div>
                          <button
                            onClick={() => handleDownload(msg, 'Bob')}
                            className="p-1.5 rounded bg-[#5865f2] hover:bg-[#4752c4] text-white transition-colors shrink-0"
                            title={`Download ${msg.fileMetadata.file_name}`}
                            aria-label="Download uploaded file"
                          >
                            <Download className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      ) : (
                        <div className={`px-3 py-1.5 rounded-xl text-xs max-w-[85%] leading-relaxed ${isMe ? 'bg-[#248046] text-white rounded-tr-none' : 'bg-[#2b2d31] text-[#f2f3f5] rounded-tl-none border border-[#383a40]'}`}>
                          {msg.content}
                        </div>
                      )}
                    </div>
                  );
                })}
              <div ref={bobChatEndRef} />
            </div>

            {/* Bob Staged File Banner (Real Device File) */}
            {bobStagedFile && (
              <div className="bg-[#232428] px-3 py-2 border-t border-[#313338] flex items-center justify-between text-xs animate-in fade-in">
                <div className="flex items-center space-x-2.5 min-w-0">
                  <div className="p-1.5 rounded bg-[#2b2d31] shrink-0">
                    {renderFileIcon(bobStagedFile.type)}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-[#f2f3f5] truncate max-w-[180px] sm:max-w-[240px]">
                      {bobStagedFile.name}
                    </p>
                    <p className="text-[10px] text-[#949ba4]">
                      {formatBytes(bobStagedFile.size)} • Ready to send
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setBobStagedFile(null)}
                  className="p-1 rounded text-[#949ba4] hover:text-[#ed4245] hover:bg-[#35373c] transition-colors"
                  title="Remove selected file"
                  aria-label="Remove attached file"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}

            {/* Bob Input Controls with Real Device File Input */}
            <div className="bg-[#2b2d31] p-2 border-t border-[#383a40] flex items-center space-x-1.5">
              {/* Real device native file picker */}
              <input
                type="file"
                ref={bobFileInputRef}
                onChange={handleBobFileSelect}
                accept=".pdf,.doc,.docx,.txt,.jpg,.jpeg,.png,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,image/jpeg,image/png"
                className="hidden"
                id="bob-device-file-input"
              />

              <button
                type="button"
                onClick={() => bobFileInputRef.current?.click()}
                disabled={!bobConnected}
                className="p-2 rounded text-[#949ba4] hover:text-[#f2f3f5] hover:bg-[#35373c] disabled:opacity-40 transition-colors flex items-center space-x-1 min-h-[36px] min-w-[36px] touch-manipulation"
                title="Choose File from your device (PDF, DOC, DOCX, TXT, JPG, PNG)"
                aria-label="Attach File from device"
              >
                <Paperclip className="w-4 h-4" />
                <span className="text-[11px] font-medium hidden sm:inline">Attach</span>
              </button>

              <button
                type="button"
                onClick={() => setBobInput(prev => prev + ' 👍')}
                disabled={!bobConnected}
                className="p-2 rounded text-[#949ba4] hover:text-[#f2f3f5] hover:bg-[#35373c] disabled:opacity-40 transition-colors min-h-[36px] min-w-[36px] touch-manipulation"
                title="Add Emoji"
              >
                <Smile className="w-4 h-4" />
              </button>

              <input
                type="text"
                value={bobInput}
                onChange={e => setBobInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleBobSend()}
                placeholder={bobStagedFile ? `Click Send to upload "${bobStagedFile.name}"...` : `Message ${bobTarget === 'ALL' ? '#Group Chat' : '@Alice'}...`}
                disabled={!bobConnected}
                className="flex-1 bg-[#383a40] text-xs text-[#f2f3f5] px-2.5 py-1.5 rounded-lg border-0 focus:outline-none focus:ring-1 focus:ring-[#5865f2] placeholder-[#80848e] min-h-[36px]"
              />

              <button
                type="button"
                onClick={handleBobSend}
                disabled={!bobConnected || (!bobInput.trim() && !bobStagedFile)}
                className="p-2 rounded bg-[#5865f2] hover:bg-[#4752c4] disabled:opacity-40 text-white transition-colors min-h-[36px] min-w-[36px] flex items-center justify-center touch-manipulation"
                title={bobStagedFile ? "Send attached file" : "Send message"}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
