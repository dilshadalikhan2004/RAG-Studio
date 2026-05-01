"use client";

import React, { useState, useRef, useEffect } from 'react';
import { useRAGStore } from '@/lib/store';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Plus, 
  Globe, 
  Cpu, 
  ChevronRight, 
  FileText,
  X,
  Loader2,
  Zap,
  BrainCircuit,
  Image as ImageIcon,
  Monitor,
  CheckCircle2,
  Paperclip
} from 'lucide-react';
import { cn } from '@/lib/utils';

const MessageSkeleton = () => (
  <div className="flex w-full max-w-3xl mx-auto justify-start animate-in fade-in slide-in-from-bottom-2 duration-500">
    <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl rounded-tl-none p-5 w-[85%] space-y-4">
      <div className="flex items-center gap-2 mb-2">
        <Loader2 size={14} className="animate-spin text-emerald-500" />
        <span className="text-[10px] font-black text-emerald-500 uppercase tracking-[0.2em]">NVIDIA is thinking...</span>
      </div>
      <div className="space-y-3">
        <div className="h-4 w-full skeleton" />
        <div className="h-4 w-[90%] skeleton" />
        <div className="h-4 w-[40%] skeleton" />
      </div>
      <div className="pt-2 flex gap-2">
        <div className="h-2 w-16 skeleton rounded-full" />
        <div className="h-2 w-24 skeleton rounded-full" />
      </div>
    </div>
  </div>
);

export function ChatPanel() {
  const { 
    messages, 
    isTyping, 
    isIngesting, 
    retrievalMode, 
    setRetrievalMode,
    submitQuery 
  } = useRAGStore();
  
  const [input, setInput] = useState('');
  const [attachedFiles, setAttachedFiles] = useState<File[]>([]);
  const [showMenu, setShowMenu] = useState(false);
  
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [input]);

  const scrollToBottom = () => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files);
      setAttachedFiles(prev => [...prev, ...newFiles]);
    }
  };

  const removeAttachment = (index: number) => {
    setAttachedFiles(prev => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if ((!input.trim() && attachedFiles.length === 0) || isTyping) return;

    const query = input.trim() || `Ingested ${attachedFiles.length} files.`;
    const files = [...attachedFiles];
    
    setInput('');
    setAttachedFiles([]);
    
    // Call Global Action
    await submitQuery(query, files);
  };

  return (
    <div className="flex flex-col h-full bg-black relative">
      {/* Header */}
      <div className="h-16 border-b border-zinc-800 flex items-center justify-between px-6 bg-black/50 backdrop-blur-md z-10">
        <div className="flex items-center gap-3">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-xs font-bold uppercase tracking-widest text-zinc-400">Workspace / Live Session</span>
        </div>
        <div className="flex bg-zinc-900 p-1 rounded-lg border border-zinc-800">
          <button 
            onClick={() => setRetrievalMode('FAST')}
            className={cn(
              "px-3 py-1 rounded-md text-[10px] font-black transition-all flex items-center gap-1.5",
              retrievalMode === 'FAST' ? "bg-zinc-100 text-black shadow-lg" : "text-zinc-500 hover:text-zinc-300"
            )}
          >
            <Zap size={12} /> FAST
          </button>
          <button 
            onClick={() => setRetrievalMode('DEEP')}
            className={cn(
              "px-3 py-1 rounded-md text-[10px] font-black transition-all flex items-center gap-1.5",
              retrievalMode === 'DEEP' ? "bg-zinc-100 text-black shadow-lg" : "text-zinc-500 hover:text-zinc-300"
            )}
          >
            <BrainCircuit size={12} /> DEEP
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-8 custom-scrollbar">
        {messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center space-y-4 opacity-50">
            <div className="p-4 rounded-full bg-zinc-900 border border-zinc-800">
               <Cpu size={32} className="text-zinc-400" />
            </div>
            <div className="space-y-1">
              <h3 className="text-sm font-bold text-zinc-100">RAG Studio Ready</h3>
              <p className="text-xs text-zinc-500 max-w-xs">Ask a question to see the hybrid retrieval and graph context in action.</p>
            </div>
          </div>
        )}

        <AnimatePresence initial={false}>
          {messages.map((m, i) => (
            <motion.div 
              key={i}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={cn(
                "flex w-full max-w-3xl mx-auto",
                m.role === 'user' ? "justify-end" : "justify-start"
              )}
            >
              <div className={cn(
                "group relative max-w-[85%] px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-2xl",
                m.role === 'user' 
                  ? "bg-zinc-100 text-black font-medium rounded-tr-none" 
                  : "bg-zinc-900 text-zinc-200 border border-zinc-800 rounded-tl-none"
              )}>
                {m.content}
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
        
        {isTyping && <MessageSkeleton />}
        
        {isIngesting && (
          <div className="flex w-full max-w-3xl mx-auto justify-start">
             <div className="bg-zinc-900 px-4 py-3 rounded-2xl rounded-tl-none border border-zinc-800 flex items-center gap-3">
                <Loader2 size={16} className="animate-spin text-zinc-500" />
                <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                  Parsing Knowledge Graph...
                </span>
             </div>
          </div>
        )}
        <div ref={scrollRef} />
      </div>

      {/* Modern AI Input Bar */}
      <div className="p-6 pt-0 bg-gradient-to-t from-black via-black to-transparent">
        <form 
          onSubmit={handleSubmit}
          className="max-w-3xl mx-auto group relative"
        >
          {/* Attachment Preview Row */}
          <AnimatePresence>
            {attachedFiles.length > 0 && (
              <motion.div 
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 5 }}
                className="flex flex-wrap gap-2 mb-3 px-2"
              >
                {attachedFiles.map((file, i) => (
                  <div key={i} className="flex items-center gap-2 bg-zinc-900 border border-zinc-800 px-3 py-1.5 rounded-xl group/file">
                    <FileText size={14} className="text-blue-500" />
                    <span className="text-[10px] font-bold text-zinc-300 truncate max-w-[120px]">{file.name}</span>
                    <button 
                      type="button" 
                      onClick={() => removeAttachment(i)}
                      className="text-zinc-600 hover:text-red-400 ml-1 transition-colors"
                    >
                      <X size={12} />
                    </button>
                  </div>
                ))}
              </motion.div>
            )}
          </AnimatePresence>

          <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-2 focus-within:border-zinc-600 transition-all shadow-2xl relative">
            
            {/* ACTION MENU DROPDOWN */}
            <AnimatePresence>
              {showMenu && (
                <motion.div 
                  ref={menuRef}
                  initial={{ opacity: 0, y: 10, scale: 0.95 }}
                  animate={{ opacity: 1, y: -8, scale: 1 }}
                  exit={{ opacity: 0, y: 10, scale: 0.95 }}
                  className="absolute bottom-full left-0 mb-2 w-56 bg-zinc-900 border border-zinc-800 rounded-xl shadow-2xl overflow-hidden z-50 p-1"
                >
                  <button 
                    type="button"
                    onClick={(e) => {
                      e.preventDefault();
                      e.stopPropagation();
                      fileInputRef.current?.click();
                    }}
                    className="w-full flex items-center gap-3 px-3 py-2.5 hover:bg-zinc-800 rounded-lg text-left transition-colors group/item"
                  >
                    <div className="w-8 h-8 rounded-lg bg-zinc-800 flex items-center justify-center text-zinc-400 group-hover/item:bg-zinc-700 group-hover/item:text-zinc-100">
                      <ImageIcon size={16} />
                    </div>
                    <span className="text-xs font-medium text-zinc-300">Add photos or files</span>
                  </button>
                  <button 
                    type="button"
                    className="w-full flex items-center gap-3 px-3 py-2.5 hover:bg-zinc-800 rounded-lg text-left transition-colors group/item"
                  >
                    <div className="w-8 h-8 rounded-lg bg-zinc-800 flex items-center justify-center text-zinc-400 group-hover/item:bg-zinc-700 group-hover/item:text-zinc-100">
                      <Monitor size={16} />
                    </div>
                    <span className="text-xs font-medium text-zinc-300">Take screenshot</span>
                  </button>
                </motion.div>
              )}
            </AnimatePresence>

            <textarea
              ref={textareaRef}
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit(e);
                }
              }}
              placeholder="What would you like to know?"
              className="w-full bg-transparent border-none focus:ring-0 text-sm text-zinc-100 py-3 px-4 resize-none min-h-[44px] max-h-48 custom-scrollbar placeholder:text-zinc-600"
            />
            
            <div className="flex items-center justify-between px-2 pb-1">
                <div className="flex items-center gap-1">
                  <input 
                    type="file" 
                    ref={fileInputRef} 
                    onChange={handleFileChange} 
                    className="hidden" 
                    multiple 
                  />
                  <button 
                    type="button" 
                    onClick={() => fileInputRef.current?.click()}
                    className="p-2 rounded-lg text-zinc-500 hover:text-blue-400 hover:bg-blue-500/10 transition-all"
                    title="Upload Documents"
                  >
                    <Paperclip size={18} />
                  </button>
                  <button 
                    type="button" 
                    onClick={() => setRetrievalMode(retrievalMode === 'FAST' ? 'DEEP' : 'FAST')}
                    className={cn(
                      "flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-bold transition-all ml-1",
                      retrievalMode === 'FAST' 
                        ? "text-zinc-500 hover:text-zinc-300" 
                        : "bg-emerald-500/10 text-emerald-500 border border-emerald-500/20"
                    )}
                  >
                    <Globe size={14} />
                    <span>{retrievalMode === 'FAST' ? 'FAST' : 'DEEP'}</span>
                  </button>
                  <div className="h-4 w-[1px] bg-zinc-800 mx-2" />
                  <div className="flex items-center gap-1.5 px-2 py-1 text-zinc-500 text-[10px]">
                    <Cpu size={14} />
                    <span className="font-black uppercase tracking-tighter">Hybrid RAG</span>
                  </div>
               </div>
               
               <button 
                type="submit"
                disabled={(!input.trim() && attachedFiles.length === 0) || isTyping || isIngesting}
                className={cn(
                  "p-2.5 rounded-xl transition-all",
                  (input.trim() || attachedFiles.length > 0) && !isTyping && !isIngesting
                    ? "bg-zinc-100 text-black shadow-[0_0_15px_rgba(255,255,255,0.3)]" 
                    : "bg-zinc-800 text-zinc-600 opacity-50 cursor-not-allowed"
                )}
               >
                 {(isTyping || isIngesting) ? <Loader2 size={18} className="animate-spin" /> : <ChevronRight size={18} />}
               </button>
            </div>
          </div>
          
          <div className="mt-3 flex items-center justify-center gap-4">
             <p className="text-[10px] text-zinc-700 font-medium uppercase tracking-[0.2em]">Press <span className="text-zinc-500">Enter</span> to send · <span className="text-zinc-500">Shift+Enter</span> for new line</p>
          </div>
        </form>
      </div>
    </div>
  );
}
