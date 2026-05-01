"use client";

import React from 'react';
import { useRAGStore } from '@/lib/store';
import { Database, Tag, Hash, FileText } from 'lucide-react';

export function ContextPanel() {
  const { lastResponse } = useRAGStore();
  const context = lastResponse?.vector_context || [];

  return (
    <div className="flex flex-col h-full bg-zinc-900 p-6 overflow-y-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-xl font-bold text-zinc-100 flex items-center gap-2">
            <Database className="text-emerald-500" size={24} />
            Retrieved Context
          </h2>
          <p className="text-zinc-500 text-xs mt-1 font-medium uppercase tracking-tighter">
            Chunks used to generate the final response
          </p>
        </div>
        <div className="bg-zinc-800 px-3 py-1 rounded-full border border-zinc-700">
          <span className="text-[10px] font-bold text-zinc-300">{context.length} CHUNKS</span>
        </div>
      </div>

      <div className="space-y-4">
        {context.length === 0 && (
          <div className="py-20 text-center border-2 border-dashed border-zinc-800 rounded-3xl">
             <FileText className="mx-auto text-zinc-700 mb-2" size={32} />
             <p className="text-zinc-600 text-sm italic">No data retrieved yet. Send a query to see the context.</p>
          </div>
        )}
        
        {context.map((ctx: any, i: number) => (
          <div key={i} className="group bg-zinc-950 border border-zinc-800 rounded-2xl overflow-hidden hover:border-zinc-700 transition-all">
            <div className="p-4 border-b border-zinc-800 bg-zinc-900/30 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-6 h-6 rounded-md bg-emerald-500/10 flex items-center justify-center text-[10px] font-bold text-emerald-500 border border-emerald-500/20">
                  {i + 1}
                </div>
                <div className="flex items-center gap-2">
                  <Tag size={12} className="text-zinc-600" />
                  <span className="text-[10px] font-bold text-zinc-400 uppercase tracking-tight">
                    {ctx.metadata?.source || 'CHUNK SOURCE'}
                  </span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-mono text-emerald-500 bg-emerald-500/5 px-2 py-0.5 rounded border border-emerald-500/10">
                  SCORE: {(ctx.score || 0).toFixed(6)}
                </span>
              </div>
            </div>
            <div className="p-4">
              <p className="text-sm text-zinc-300 leading-relaxed font-sans whitespace-pre-wrap">
                {ctx.text}
              </p>
            </div>
            {ctx.metadata?.entities && (
              <div className="px-4 pb-4 flex flex-wrap gap-1.5">
                {ctx.metadata.entities.split(',').map((ent: string, j: number) => (
                  <span key={j} className="text-[9px] bg-zinc-800 text-zinc-500 px-2 py-0.5 rounded-full border border-zinc-700 uppercase font-black">
                    {ent}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
