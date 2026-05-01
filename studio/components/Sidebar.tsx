"use client";

import React from 'react';
import { 
  MessageSquare, 
  Database, 
  Share2, 
  FileText, 
  Cpu, 
  Terminal, 
  Search, 
  Activity, 
  List, 
  Paperclip,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { useRAGStore } from '@/lib/store';
import { cn } from '@/lib/utils';

const modules = [
  { id: 'Chat', icon: MessageSquare },
  { id: 'Context', icon: Database },
  { id: 'Graph', icon: Share2 },
  { id: 'Sources', icon: FileText },
  { id: 'Debug', icon: Activity },
];

export function Sidebar() {
  const { activeModule, setActiveModule } = useRAGStore();
  const [isCollapsed, setIsCollapsed] = React.useState(false);

  return (
    <aside className={cn(
      "h-screen bg-zinc-950 border-r border-zinc-800 transition-all duration-300 flex flex-col",
      isCollapsed ? "w-16" : "w-64"
    )}>
      <div className="p-4 flex items-center justify-between border-b border-zinc-800 h-16">
        {!isCollapsed && <span className="font-bold text-zinc-100 tracking-tight text-lg">RAG STUDIO</span>}
        <button 
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="p-1 hover:bg-zinc-800 rounded-md text-zinc-400"
        >
          {isCollapsed ? <ChevronRight size={18}/> : <ChevronLeft size={18}/>}
        </button>
      </div>

      <nav className="flex-1 py-4 px-2 space-y-1 overflow-y-auto">
        {modules.map((mod) => (
          <button
            key={mod.id}
            onClick={() => setActiveModule(mod.id)}
            className={cn(
              "w-full flex items-center gap-3 px-3 py-2 rounded-lg transition-colors",
              activeModule === mod.id 
                ? "bg-zinc-800 text-zinc-100" 
                : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
            )}
          >
            <mod.icon size={20} />
            {!isCollapsed && <span className="text-sm font-medium">{mod.id}</span>}
          </button>
        ))}
      </nav>

      <div className="p-4 border-t border-zinc-800">
        <div className={cn(
          "flex items-center gap-3",
          isCollapsed ? "justify-center" : ""
        )}>
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          {!isCollapsed && <span className="text-xs text-zinc-500 font-medium">SYSTEM ONLINE</span>}
        </div>
      </div>
    </aside>
  );
}
