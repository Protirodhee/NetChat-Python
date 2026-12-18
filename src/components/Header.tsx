import React from 'react';
import { 
  Network, 
  Terminal, 
  Binary, 
  GraduationCap, 
  CheckCircle2, 
  Download, 
  ExternalLink 
} from 'lucide-react';

export type ActiveTab = 'lab' | 'packets' | 'viva' | 'tests';

interface HeaderProps {
  activeTab: ActiveTab;
  setActiveTab: (tab: ActiveTab) => void;
  serverRunning: boolean;
  onlineCount: number;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  setActiveTab,
  serverRunning,
  onlineCount,
}) => {
  return (
    <header className="bg-[#1e1f22] border-b border-[#313338] text-white px-4 py-3 select-none">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-3">
        {/* Project Branding */}
        <div className="flex items-center space-x-3 w-full md:w-auto justify-between md:justify-start">
          <div className="flex items-center space-x-2.5">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#5865f2] to-[#4752c4] flex items-center justify-center shadow-md shadow-[#5865f2]/20">
              <Network className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="font-bold text-base md:text-lg tracking-tight text-[#f2f3f5]">NetworkChat</h1>
                <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-[#5865f2]/20 text-[#5865f2] border border-[#5865f2]/40">
                  TCP/IP Socket Project
                </span>
              </div>
              <p className="text-xs text-[#949ba4]">Computer Networks Subject • Python 3 Client–Server System</p>
            </div>
          </div>

          {/* Quick status indicator */}
          <div className="flex items-center space-x-2 text-xs md:hidden">
            <span className={`w-2.5 h-2.5 rounded-full ${serverRunning ? 'bg-[#57f287] animate-pulse' : 'bg-[#ed4245]'}`} />
            <span className="text-[#dbdee1]">{serverRunning ? `Active (${onlineCount})` : 'Offline'}</span>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="flex items-center space-x-1 bg-[#111214] p-1 rounded-xl border border-[#313338] overflow-x-auto max-w-full">
          <button
            onClick={() => setActiveTab('lab')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
              activeTab === 'lab'
                ? 'bg-[#5865f2] text-white shadow-sm'
                : 'text-[#949ba4] hover:text-[#dbdee1] hover:bg-[#2b2d31]'
            }`}
          >
            <Terminal className="w-3.5 h-3.5" />
            <span>Multi-Client Lab</span>
          </button>

          <button
            onClick={() => setActiveTab('packets')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
              activeTab === 'packets'
                ? 'bg-[#5865f2] text-white shadow-sm'
                : 'text-[#949ba4] hover:text-[#dbdee1] hover:bg-[#2b2d31]'
            }`}
          >
            <Binary className="w-3.5 h-3.5" />
            <span>Packet Inspector</span>
          </button>

          <button
            onClick={() => setActiveTab('viva')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
              activeTab === 'viva'
                ? 'bg-[#5865f2] text-white shadow-sm'
                : 'text-[#949ba4] hover:text-[#dbdee1] hover:bg-[#2b2d31]'
            }`}
          >
            <GraduationCap className="w-3.5 h-3.5" />
            <span>Viva & Theory</span>
          </button>

          <button
            onClick={() => setActiveTab('tests')}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
              activeTab === 'tests'
                ? 'bg-[#248046] text-white shadow-sm'
                : 'text-[#949ba4] hover:text-[#dbdee1] hover:bg-[#2b2d31]'
            }`}
          >
            <CheckCircle2 className="w-3.5 h-3.5 text-[#57f287]" />
            <span>7/7 Verified</span>
          </button>
        </div>

        {/* Project ZIP Download */}
        <div className="hidden md:flex items-center space-x-2.5">
          <a
            href="/NetworkChat.zip"
            download="NetworkChat.zip"
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-[#248046] hover:bg-[#1a6334] text-white transition-colors shadow-sm"
            title="Download full project ZIP archive to run on physical computers"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Download ZIP</span>
          </a>
        </div>
      </div>
    </header>
  );
};
