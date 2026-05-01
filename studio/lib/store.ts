import { create } from 'zustand';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  metadata?: any;
}

interface RAGState {
  activeModule: string;
  messages: Message[];
  lastResponse: any | null;
  isStreaming: boolean;
  isTyping: boolean;
  isIngesting: boolean;
  retrievalMode: 'FAST' | 'DEEP';
  
  // Actions
  setActiveModule: (module: string) => void;
  addMessage: (msg: Message) => void;
  setLastResponse: (res: any) => void;
  setIsStreaming: (val: boolean) => void;
  setIsTyping: (val: boolean) => void;
  setIsIngesting: (val: boolean) => void;
  setRetrievalMode: (mode: 'FAST' | 'DEEP') => void;
  clearMessages: () => void;
  submitQuery: (query: string, files?: File[]) => Promise<void>;
}

export const useRAGStore = create<RAGState>((set, get) => ({
  activeModule: 'Chat',
  messages: [],
  lastResponse: null,
  isStreaming: false,
  isTyping: false,
  isIngesting: false,
  retrievalMode: 'FAST',

  setActiveModule: (module) => set({ activeModule: module }),
  addMessage: (msg) => set((state) => ({ messages: [...state.messages, msg] })),
  setLastResponse: (res) => set({ lastResponse: res }),
  setIsStreaming: (val) => set({ isStreaming: val }),
  setIsTyping: (val) => set({ isTyping: val }),
  setIsIngesting: (val) => set({ isIngesting: val }),
  setRetrievalMode: (mode) => set({ retrievalMode: mode }),
  clearMessages: () => set({ messages: [] }),

  submitQuery: async (query, files) => {
    const state = get();
    if (state.isTyping) return;

    set({ isTyping: true });
    state.addMessage({ role: 'user', content: query });

    try {
      // 1. Handle File Ingestion
      if (files && files.length > 0) {
        set({ isIngesting: true });
        for (const file of files) {
          const formData = new FormData();
          formData.append('file', file);
          await fetch('http://127.0.0.1:8000/api/v1/ingest', { method: 'POST', body: formData });
        }
        set({ isIngesting: false });
      }

      // 2. Run Query
      const response = await fetch('http://127.0.0.1:8000/api/v1/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          query: query,
          history: get().messages.map(m => ({ role: m.role, content: m.content })),
          retrieval_mode: get().retrievalMode.toLowerCase() 
        }),
      });

      const data = await response.json();
      set({ lastResponse: data });
      get().addMessage({ role: 'assistant', content: data.response });
    } catch (error) {
      console.error("Query failed:", error);
      get().addMessage({ role: 'assistant', content: "Connection Error: Check if backend is running on port 8000." });
    } finally {
      set({ isTyping: false, isIngesting: false });
    }
  }
}));
