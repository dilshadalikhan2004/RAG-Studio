"use client";

import React from 'react';
import { useRAGStore } from '@/lib/store';
import { Activity, Terminal, Code2, Braces } from 'lucide-react';

export function DebugPanel() {
  const { lastResponse } = useRAGStore();

  return (
    <div className="flex flex-col h-full bg-zinc-900 p-6 overflow-y-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-xl font-bold text-zinc-100 flex items-center gap-2">
            <Activity className="text-purple-500" size={24} />
            Pipeline Trace
          </h2>
          <p className="text-zinc-500 text-xs mt-1 font-medium uppercase tracking-tighter">
            Raw JSON metadata from the latest query execution
          </p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Step Visualization */}
        <section className="bg-zinc-950 border border-zinc-800 rounded-2xl p-6">
          <h3 className="text-xs font-bold text-zinc-400 mb-6 uppercase tracking-widest flex items-center gap-2">
            <Terminal size={14} /> Execution Path
          </h3>
          <div className="flex items-center justify-between relative px-4">
             {/* Connectors */}
             <div className="absolute top-1/2 left-0 right-0 h-0.5 bg-zinc-800 -translate-y-1/2 z-0" />
             
             {[
               { name: 'PLAN', active: !!lastResponse?.query_type },
               { name: 'RETRIEVE', active: !!lastResponse?.vector_context },
               { name: 'GENERATE', active: !!lastResponse?.response },
               { name: 'EVALUATE', active: !!lastResponse?.evaluation }
             ].map((step, i) => (
               <div key={i} className="relative z-10 flex flex-col items-center gap-2">
                 <div className={`w-10 h-10 rounded-full border-2 flex items-center justify-center transition-all ${
                   step.active ? "bg-zinc-100 border-zinc-100 text-zinc-900 shadow-[0_0_15px_rgba(255,255,255,0.2)]" : "bg-zinc-900 border-zinc-800 text-zinc-700"
                 }`}>
                    {i + 1}
                 </div>
                 <span className={`text-[9px] font-black tracking-tighter ${step.active ? "text-zinc-100" : "text-zinc-700"}`}>{step.name}</span>
               </div>
             ))}
          </div>
        </section>

        {/* Raw JSON */}
        <section className="bg-zinc-950 border border-zinc-800 rounded-2xl overflow-hidden">
          <div className="px-4 py-3 border-b border-zinc-800 bg-zinc-900/50 flex items-center justify-between">
             <div className="flex items-center gap-2">
               <Braces size={14} className="text-zinc-500" />
               <span className="text-[10px] font-bold text-zinc-300">RAW_RESPONSE.JSON</span>
             </div>
             <button 
              onClick={() => navigator.clipboard.writeText(JSON.stringify(lastResponse, null, 2))}
              className="text-[9px] font-bold text-zinc-500 hover:text-zinc-200 transition-colors uppercase"
             >
               Copy JSON
             </button>
          </div>
          <div className="p-4">
            <pre className="text-[11px] font-mono text-zinc-400 leading-relaxed overflow-x-auto">
              {lastResponse ? JSON.stringify(lastResponse, null, 2) : "// No trace available. Run a query first."}
            </pre>
          </div>
        </section>
      </div>
    </div>
  );
}
