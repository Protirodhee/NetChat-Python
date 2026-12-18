export interface ChatMessage {
  id: string;
  sender: string;
  receiver: string; // 'ALL' or specific username
  content: string;
  timestamp: string;
  type: 'TEXT' | 'FILE' | 'SYSTEM' | 'PRIVATE_TEXT';
  fileMetadata?: {
    file_id: string;
    file_name: string;
    file_size: number;
    file_type: 'pdf' | 'doc' | 'image' | 'text' | 'archive' | 'other';
    file_data_url?: string;
    mime_type?: string;
  };
}

export interface UserAccount {
  id: number;
  username: string;
  passwordHash: string;
  createdAt: string;
  isOnline: boolean;
}

export interface ServerLogEntry {
  id: string;
  timestamp: string;
  level: 'INFO' | 'CHAT' | 'WARN' | 'ERROR';
  tag: string;
  message: string;
}

export interface CapturedTcpPacket {
  id: string;
  timestamp: string;
  source: string;
  destination: string;
  protocol: 'TCP';
  headerBytesHex: string; // 4-byte big endian framing
  payloadLength: number;
  messageType: string;
  rawJson: string;
  direction: 'CLIENT_TO_SERVER' | 'SERVER_TO_CLIENT';
}
