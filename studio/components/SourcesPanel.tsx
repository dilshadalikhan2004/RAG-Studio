"use client";

import React from 'react';
import { FileText, Trash2, RefreshCw, HardDrive, Info } from 'lucide-react';

export function SourcesPanel() {
  const [documents, setDocuments] = React.useState<string[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [deleting, setDeleting] = React.useState<string | null>(null);

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://127.0.0.1:8000/api/v1/documents');
      const data = await res.json();
      setDocuments(data.documents || []);
    } catch (error) {
      console.error("Failed to fetch documents:", error);
    } finally {
      setLoading(false);
    }
  };

  const deleteDocument = async (name: string) => {
    if (!confirm(`Are you sure you want to delete "${name}"? This will remove all associated vector data and graph nodes.`)) return;
    
    setDeleting(name);
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/v1/documents/${encodeURIComponent(name)}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        setDocuments(docs => docs.filter(d => d !== name));
      }
    } catch (error) {
      console.error("Failed to delete document:", error);
    } finally {
      setDeleting(null);
    }
  };

  React.useEffect(() => {
    fetchDocuments();
  }, []);

  return (
    <div className="flex-1 flex flex-col bg-zinc-950 p-8 overflow-y-auto">
      <div className="max-w-4xl mx-auto w-full">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-black text-zinc-100 flex items-center gap-3">
              <HardDrive className="text-emerald-500" size={32} />
              KNOWLEDGE REPOSITORY
            </h1>
            <p className="text-zinc-500 mt-2 font-medium">Manage the ground-truth documents driving your RAG engine.</p>
          </div>
          <button 
            onClick={fetchDocuments}
            disabled={loading}
            className="p-2 bg-zinc-900 border border-zinc-800 rounded-xl hover:bg-zinc-800 transition-all text-zinc-400 hover:text-zinc-100"
          >
            <RefreshCw size={20} className={loading ? "animate-spin" : ""} />
          </button>
        </div>

        {loading && documents.length === 0 ? (
          <div className="grid grid-cols-1 gap-4">
             {[1,2,3].map(i => (
               <div key={i} className="h-24 bg-zinc-900/50 border border-zinc-800 rounded-2xl animate-pulse" />
             ))}
          </div>
        ) : documents.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-32 bg-zinc-900/30 border-2 border-dashed border-zinc-800 rounded-3xl">
            <FileText size={48} className="text-zinc-800 mb-4" />
            <p className="text-zinc-500 font-medium">No documents indexed yet.</p>
            <p className="text-zinc-600 text-sm mt-1">Upload a file in the Attachments tab to get started.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4">
            {documents.sort().map((doc) => (
              <div 
                key={doc} 
                className="group flex items-center justify-between bg-zinc-900 border border-zinc-800 p-6 rounded-2xl hover:border-zinc-700 transition-all hover:bg-zinc-800/50"
              >
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-emerald-500/10 rounded-xl flex items-center justify-center text-emerald-500 border border-emerald-500/20">
                    <FileText size={24} />
                  </div>
                  <div>
                    <h3 className="font-bold text-zinc-100">{doc}</h3>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-[10px] font-black text-zinc-500 uppercase tracking-widest bg-zinc-950 px-2 py-0.5 rounded border border-zinc-800">
                        SOURCE
                      </span>
                    </div>
                  </div>
                </div>
                <button 
                  onClick={() => deleteDocument(doc)}
                  disabled={deleting === doc}
                  className="p-3 bg-red-500/10 text-red-500 rounded-xl opacity-0 group-hover:opacity-100 hover:bg-red-500 hover:text-white transition-all disabled:opacity-50"
                >
                  {deleting === doc ? <RefreshCw size={18} className="animate-spin" /> : <Trash2 size={18} />}
                </button>
              </div>
            ))}
          </div>
        )}

        <div className="mt-12 p-6 bg-emerald-500/5 border border-emerald-500/10 rounded-3xl flex gap-4">
          <div className="text-emerald-500 mt-1">
            <Info size={20} />
          </div>
          <div>
            <h4 className="text-sm font-bold text-emerald-400 uppercase tracking-tight">Management Protocol</h4>
            <p className="text-sm text-zinc-400 mt-1 leading-relaxed">
              Deleting a document triggers a full re-indexing of the FAISS store and pruning of the knowledge graph. 
              This ensures that removed information is never used for future grounding or entity extraction.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
