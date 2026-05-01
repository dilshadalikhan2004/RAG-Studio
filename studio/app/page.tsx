"use client";

import React from 'react';
import dynamic from 'next/dynamic';
import { Sidebar } from '@/components/Sidebar';
import { ChatPanel } from '@/components/ChatPanel';
import { ContextPanel } from '@/components/ContextPanel';
import { DebugPanel } from '@/components/DebugPanel';
import { AttachmentsPanel } from '@/components/AttachmentsPanel';
import { SourcesPanel } from '@/components/SourcesPanel';
import { useRAGStore } from '@/lib/store';
import { cn } from '@/lib/utils';
import { 
  Database, 
  Cpu, 
  Activity, 
  ExternalLink,
  Info,
  Loader2
} from 'lucide-react';

// DYNAMICALLY IMPORT GRAPH PANEL (Client-side only)
const GraphPanel = dynamic(
  () => import('@/components/GraphPanel').then((mod) => mod.GraphPanel),
  { 
    ssr: false,
    loading: () => (
      <div className="flex-1 flex flex-col items-center justify-center bg-black">
        <Loader2 className="animate-spin text-zinc-800" size={32} />
        <span className="text-[10px] font-black text-zinc-700 uppercase tracking-widest mt-4">Initializing Canvas...</span>
      </div>
    )
  }
);

export default function Home() {
  const { activeModule, lastResponse, setActiveModule } = useRAGStore();
  const [backendStatus, setBackendStatus] = React.useState<'online' | 'offline'>('offline');

  // Backend Health Polling
  React.useEffect(() => {
    const checkStatus = async () => {
      try {
        const res = await fetch('http://127.0.0.1:8000/api/v1/health');
        if (res.ok) setBackendStatus('online');
        else setBackendStatus('offline');
      } catch {
        setBackendStatus('offline');
      }
    };
    checkStatus();
    const interval = setInterval(checkStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const renderModule = () => {
    switch (activeModule) {
      case 'Chat': return <ChatPanel />;
      case 'Context': return <ContextPanel />;
      case 'Debug': return <DebugPanel />;
      case 'Attachments': return <AttachmentsPanel />;
      case 'Sources': return <SourcesPanel />;
      case 'Graph': return <GraphPanel />;
      default:
        return (
          <div className="flex-1 flex items-center justify-center text-zinc-500 bg-zinc-900">
            <div className="text-center space-y-4">
              <div className="inline-flex p-4 rounded-full bg-zinc-800 animate-pulse">
                <Info size={32} />
              </div>
              <p className="text-sm font-medium uppercase tracking-widest">{activeModule} View Under Construction</p>
            </div>
          </div>
        );
    }
  };

  return (
    <main className="flex h-screen bg-black text-zinc-100 font-sans selection:bg-zinc-100 selection:text-black overflow-hidden">
      <Sidebar />
      
      {/* Central Workspace */}
      <div className="flex-1 flex flex-col min-w-0 relative">
        {renderModule()}
      </div>

      {/* Right Inspector Panel */}
      {activeModule !== 'Graph' && (
        <aside className="w-80 bg-zinc-950 border-l border-zinc-800 flex flex-col">
          <div className="p-4 border-b border-zinc-800 h-16 flex items-center justify-between">
            <div className="flex items-center">
              <Activity size={18} className={cn("mr-2", backendStatus === 'online' ? "text-emerald-500" : "text-red-500")} />
              <span className="text-xs font-bold uppercase tracking-widest text-zinc-400">Live Inspector</span>
            </div>
            <div className={cn(
              "px-2 py-0.5 rounded text-[8px] font-black uppercase tracking-widest border",
              backendStatus === 'online' ? "bg-emerald-500/10 text-emerald-500 border-emerald-500/20" : "bg-red-500/10 text-red-500 border-red-500/20"
            )}>
              {backendStatus}
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-6">
            <section className="space-y-3">
              <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-tighter">System Health</h3>
              <div className="grid grid-cols-2 gap-2">
                <div className="bg-zinc-900 border border-zinc-800 p-3 rounded-lg">
                  <p className="text-[10px] text-zinc-500 mb-1">Retrieval</p>
                  <p className="text-lg font-mono font-bold text-zinc-100">{lastResponse?.metrics?.retrieval_ms || 0}<span className="text-[10px] ml-1 text-zinc-500">ms</span></p>
                </div>
                <div className="bg-zinc-900 border border-zinc-800 p-3 rounded-lg">
                  <p className="text-[10px] text-zinc-500 mb-1">Planning</p>
                  <p className="text-lg font-mono font-bold text-zinc-100">{lastResponse?.metrics?.planning_ms || 0}<span className="text-[10px] ml-1 text-zinc-500">ms</span></p>
                </div>
              </div>
            </section>

            <section className="space-y-3">
              <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-tighter">Active Model</h3>
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden">
                <div className="p-3 border-b border-zinc-800 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Cpu size={14} className="text-zinc-500" />
                    <span className="text-xs font-medium text-zinc-300">{lastResponse?.llm_provider?.toUpperCase() || 'IDLE'}</span>
                  </div>
                  <div className={cn(
                    "w-2 h-2 rounded-full",
                    lastResponse ? "bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" : "bg-zinc-700"
                  )} />
                </div>
                <div className="p-3 bg-black/20">
                  <p className="text-[10px] text-zinc-500 mb-1 font-mono">Mode: {lastResponse?.retrieval_mode || 'none'}</p>
                  <p className="text-[10px] text-zinc-500 font-mono">Type: {lastResponse?.query_type || 'none'}</p>
                </div>
              </div>
            </section>

            <section className="space-y-3">
              <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-tighter">Guardrails (Self-RAG)</h3>
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-3 space-y-3">
                 <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-[10px] text-zinc-500 uppercase">Groundedness</span>
                      <span className={cn(
                        "text-[10px] font-black",
                        (lastResponse?.evaluation?.groundedness_score || 0) > 0.7 ? "text-emerald-500" : "text-amber-500"
                      )}>{((lastResponse?.evaluation?.groundedness_score || 0) * 100).toFixed(0)}%</span>
                    </div>
                    <div className="h-1 w-full bg-zinc-800 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-emerald-500 transition-all duration-1000" 
                        style={{ width: `${(lastResponse?.evaluation?.groundedness_score || 0) * 100}%` }}
                      />
                    </div>
                 </div>
                 <div className="flex items-center justify-between">
                    <span className="text-[10px] text-zinc-500 uppercase">Fact-Check</span>
                    <span className="text-[10px] font-mono text-zinc-300">
                      Score: {lastResponse?.evaluation?.hallucination_score?.toFixed(2) || '0.00'}
                    </span>
                 </div>
              </div>
            </section>

            <section className="space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-tighter">Retrieved Context</h3>
                <button onClick={() => setActiveModule('Context')}>
                  <Database size={12} className="text-zinc-600 hover:text-emerald-500 transition-colors" />
                </button>
              </div>
              <div className="space-y-2">
                {(lastResponse?.vector_context || []).slice(0, 2).map((ctx: any, i: number) => (
                  <div key={i} className="bg-zinc-900/50 border border-zinc-800/50 p-2 rounded-md text-[10px] leading-relaxed text-zinc-400 group cursor-default hover:border-zinc-700 transition-colors">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-zinc-500 font-bold uppercase tracking-tighter">Chunk {i+1}</span>
                      <span className="text-emerald-500/80 font-mono">{(ctx.score || 0).toFixed(4)}</span>
                    </div>
                    <p className="line-clamp-3">{ctx.text}</p>
                  </div>
                ))}
                {!lastResponse && <p className="text-center text-[10px] text-zinc-700 py-4 italic">No context retrieved yet</p>}
              </div>
            </section>
          </div>

          <div className="p-4 bg-zinc-900/50 border-t border-zinc-800">
             <button 
              onClick={() => setActiveModule('Debug')}
              className="w-full flex items-center justify-between group"
             >
               <span className="text-[10px] font-bold text-zinc-500 group-hover:text-zinc-300 transition-colors uppercase">Open Raw Trace</span>
               <ExternalLink size={12} className="text-zinc-600 group-hover:text-zinc-300 transition-colors" />
             </button>
          </div>
        </aside>
      )}
    </main>
  );
}
