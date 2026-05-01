"use client";

import React, { useState, useRef } from 'react';
import { useRAGStore } from '@/lib/store';
import { 
  FileText, 
  Upload, 
  CheckCircle2, 
  AlertCircle, 
  Loader2, 
  X,
  FilePlus,
  Network
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export function AttachmentsPanel() {
  const [files, setFiles] = useState<File[]>([]);
  const [status, setStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
    }
  };

  const removeFile = (index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    
    setStatus('uploading');
    setMessage('Ingesting into Vector Store + Knowledge Graph...');

    try {
      // In a real scenario, we'd use FormData. 
      // For your current backend 'ingest' takes a path. 
      // We'll simulate by sending the filenames to your existing path-based ingest if they are in the sample folder,
      // or we can update the backend to handle true uploads.
      // For now, let's assume we're ingesting the file by its path as defined in your API.
      
      for (const file of files) {
        const response = await fetch('http://localhost:8000/api/v1/ingest', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ path: `./data/sample_documents/${file.name}` }), // Heuristic for now
        });
        
        if (!response.ok) throw new Error('Ingestion failed');
      }

      setStatus('success');
      setMessage(`Successfully ingested ${files.length} documents.`);
      setFiles([]);
    } catch (error) {
      setStatus('error');
      setMessage('Failed to ingest documents. Check backend logs.');
    }
  };

  return (
    <div className="flex flex-col h-full bg-zinc-900 p-6 overflow-y-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-xl font-bold text-zinc-100 flex items-center gap-2">
            <FilePlus className="text-blue-500" size={24} />
            Knowledge Ingestion
          </h2>
          <p className="text-zinc-500 text-xs mt-1 font-medium uppercase tracking-tighter">
            Add documents to the Vector Store and Knowledge Graph
          </p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Dropzone */}
        <div 
          onClick={() => fileInputRef.current?.click()}
          className="group border-2 border-dashed border-zinc-800 rounded-3xl p-10 flex flex-col items-center justify-center cursor-pointer hover:border-blue-500/50 hover:bg-blue-500/5 transition-all"
        >
          <input 
            type="file" 
            ref={fileInputRef} 
            onChange={handleFileChange} 
            multiple 
            className="hidden" 
          />
          <div className="w-16 h-16 rounded-full bg-zinc-800 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
             <Upload className="text-zinc-500 group-hover:text-blue-500" size={32} />
          </div>
          <p className="text-sm font-bold text-zinc-300">Drop files here or click to upload</p>
          <p className="text-[10px] text-zinc-500 mt-1 uppercase tracking-widest font-black text-center">Supported: .txt (UTF-8)</p>
        </div>

        {/* File List */}
        <AnimatePresence>
          {files.length > 0 && (
            <motion.div 
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-2"
            >
              <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-widest mb-3">Pending Files</h3>
              {files.map((file, i) => (
                <div key={i} className="flex items-center justify-between bg-zinc-950 border border-zinc-800 p-3 rounded-xl">
                  <div className="flex items-center gap-3">
                    <FileText size={18} className="text-zinc-500" />
                    <div>
                      <p className="text-xs font-bold text-zinc-200">{file.name}</p>
                      <p className="text-[10px] text-zinc-600 uppercase">{(file.size / 1024).toFixed(1)} KB</p>
                    </div>
                  </div>
                  <button onClick={() => removeFile(i)} className="text-zinc-600 hover:text-red-400">
                    <X size={16} />
                  </button>
                </div>
              ))}
              <button 
                onClick={handleUpload}
                disabled={status === 'uploading'}
                className="w-full mt-4 bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 rounded-xl shadow-lg shadow-blue-900/20 transition-all flex items-center justify-center gap-2"
              >
                {status === 'uploading' ? <Loader2 className="animate-spin" size={18} /> : <Network size={18} />}
                {status === 'uploading' ? 'INGESTING...' : 'START PIPELINE'}
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Status Toast */}
        {status !== 'idle' && (
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className={cn(
              "p-4 rounded-2xl flex items-center gap-3 border",
              status === 'success' ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-500" :
              status === 'error' ? "bg-red-500/10 border-red-500/20 text-red-500" :
              "bg-blue-500/10 border-blue-500/20 text-blue-500"
            )}
          >
            {status === 'success' ? <CheckCircle2 size={20} /> : 
             status === 'error' ? <AlertCircle size={20} /> : 
             <Loader2 className="animate-spin" size={20} />}
            <p className="text-xs font-bold uppercase tracking-tight">{message}</p>
          </motion.div>
        )}
      </div>
    </div>
  );
}

function cn(...classes: string[]) {
  return classes.filter(Boolean).join(' ');
}
