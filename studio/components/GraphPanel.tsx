"use client";

import React, { useEffect, useState, useRef } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { useRAGStore } from '@/lib/store';
import { 
  Network, 
  ZoomIn, 
  ZoomOut, 
  RotateCcw,
  Layers,
  Database,
  X,
  RefreshCw,
  Loader2,
  ChevronRight
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export function GraphPanel() {
  const { lastResponse } = useRAGStore();
  const containerRef = useRef<HTMLDivElement>(null);
  const graphRef = useRef<any>();
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });
  const [selectedNode, setSelectedNode] = useState<any>(null);
  const [hoverNode, setHoverNode] = useState<any>(null);
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [isLoading, setIsLoading] = useState(true);
  const hasAutoCentered = useRef(false);

  const fetchGraph = async () => {
    setIsLoading(true);
    hasAutoCentered.current = false; // Reset on manual refresh
    try {
      const response = await fetch('http://127.0.0.1:8000/api/v1/graph');
      const data = await response.json();
      setGraphData(data || { nodes: [], links: [] });
    } catch (error) {
      console.error("Failed to fetch graph data", error);
      setGraphData({ nodes: [], links: [] });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchGraph();
    if (containerRef.current) {
      setDimensions({
        width: containerRef.current.clientWidth,
        height: containerRef.current.clientHeight
      });
    }
  }, []);

  useEffect(() => {
    if (lastResponse) fetchGraph();
  }, [lastResponse]);

  const getNodeColor = (type: string) => {
    const t = (type || 'CONCEPT').toUpperCase();
    if (t === 'PERSON') return '#3b82f6';
    if (t === 'TECH' || t === 'TECHNOLOGY') return '#10b981';
    if (t === 'ORG' || t === 'ORGANIZATION') return '#f59e0b';
    if (t === 'CONCEPT' || t === 'EVENT') return '#a855f7';
    return '#6b7280';
  };

  const safeNodes = graphData?.nodes || [];
  const safeLinks = graphData?.links || [];

  return (
    <div ref={containerRef} className="flex-1 bg-black relative overflow-hidden flex">
      <div className="absolute top-6 left-6 z-10 flex flex-col gap-3">
        <div className="p-4 bg-zinc-900/80 backdrop-blur-md border border-zinc-800 rounded-2xl shadow-2xl min-w-[180px]">
          <div className="flex items-center gap-3 mb-2">
            <Network className="text-emerald-500" size={20} />
            <h2 className="text-sm font-bold text-zinc-100 uppercase tracking-widest">Knowledge Atlas</h2>
          </div>
          <div className="flex items-center justify-between">
            <p className="text-[10px] text-zinc-500 font-medium uppercase tracking-tighter">
              {safeNodes.length} entities • {safeLinks.length} relations
            </p>
            <button 
              onClick={fetchGraph}
              className="ml-4 p-1 hover:bg-zinc-800 rounded-md transition-colors"
            >
              <RefreshCw size={12} className={cn("text-zinc-500", isLoading && "animate-spin")} />
            </button>
          </div>
        </div>

        <div className="flex bg-zinc-900/80 backdrop-blur-md border border-zinc-800 rounded-xl p-1 shadow-xl">
           <button 
            onClick={() => graphRef.current?.zoom(2, 1000)} 
            className="p-2 text-zinc-400 hover:text-white transition-colors"
            title="Zoom In"
           >
             <ZoomIn size={16} />
           </button>
           <button 
            onClick={() => graphRef.current?.zoom(0.5, 1000)} 
            className="p-2 text-zinc-400 hover:text-white transition-colors"
            title="Zoom Out"
           >
             <ZoomOut size={16} />
           </button>
           <button 
            onClick={() => {
              graphRef.current?.zoomToFit(1000);
              graphRef.current?.centerAt(0, 0, 1000);
            }} 
            className="p-2 text-zinc-400 hover:text-white transition-colors"
            title="Reset View"
           >
             <RotateCcw size={16} />
           </button>
        </div>
      </div>

      <div className="flex-1">
        {isLoading && safeNodes.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center space-y-4">
             <Loader2 size={32} className="animate-spin text-zinc-800" />
             <span className="text-[10px] font-black text-zinc-700 uppercase tracking-widest">Hydrating Graph Data...</span>
          </div>
        ) : (
          <ForceGraph2D
            ref={graphRef}
            width={dimensions.width}
            height={dimensions.height}
            graphData={{ nodes: safeNodes, links: safeLinks }}
            nodeLabel={(node: any) => `${node.id} [${node.type}]`}
            nodeColor={(node: any) => getNodeColor(node.type)}
            nodeRelSize={6}
            
            // Physics Stabilization
            d3AlphaDecay={0.05} // Settle faster
            d3VelocityDecay={0.3} // More friction
            cooldownTicks={100} // Stop simulating after 100 ticks
            
            linkDirectionalParticles={2}
            linkDirectionalParticleSpeed={0.005}
            linkColor={() => '#27272a'}
            linkWidth={1.5}
            onNodeClick={(node) => setSelectedNode(node)}
            onNodeHover={(node) => setHoverNode(node)}
            onEngineStop={() => {
              if (!hasAutoCentered.current && safeNodes.length > 0) {
                graphRef.current?.zoomToFit(1000);
                hasAutoCentered.current = true;
              }
            }}
            nodeCanvasObject={(node: any, ctx, globalScale) => {
              const label = node.id;
              const fontSize = 12 / globalScale;
              ctx.font = `${fontSize}px Inter`;
              const textWidth = ctx.measureText(label).width;
              const bckgDimensions = [textWidth, fontSize].map(n => n + fontSize * 0.2);

              ctx.shadowColor = getNodeColor(node.type);
              ctx.shadowBlur = node === hoverNode || node === selectedNode ? 15 : 0;

              ctx.fillStyle = getNodeColor(node.type);
              ctx.beginPath();
              ctx.arc(node.x, node.y, 4, 0, 2 * Math.PI, false);
              ctx.fill();

              if (globalScale > 1.5 || node === hoverNode) {
                ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
                ctx.fillRect(node.x - bckgDimensions[0] / 2, node.y - bckgDimensions[1] - 8, bckgDimensions[0], bckgDimensions[1]);
                
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillStyle = '#fff';
                ctx.fillText(label, node.x, node.y - bckgDimensions[1] - 3);
              }
            }}
          />
        )}
      </div>

      <AnimatePresence>
        {selectedNode && (
          <motion.div 
            initial={{ x: 400 }}
            animate={{ x: 0 }}
            exit={{ x: 400 }}
            className="w-96 bg-zinc-950 border-l border-zinc-800 p-6 shadow-[-20px_0_40px_rgba(0,0,0,0.5)] z-20 flex flex-col"
          >
            <div className="flex items-center justify-between mb-8">
              <div className="px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-widest" style={{ color: getNodeColor(selectedNode.type), backgroundColor: `${getNodeColor(selectedNode.type)}20` }}>
                {selectedNode.type || 'CONCEPT'}
              </div>
              <button onClick={() => setSelectedNode(null)} className="p-1 hover:bg-zinc-800 rounded-md transition-colors">
                <X size={18} className="text-zinc-500" />
              </button>
            </div>

            <div className="space-y-6">
              <div>
                <h1 className="text-2xl font-bold text-zinc-100 mb-2">{selectedNode.id}</h1>
                <p className="text-sm text-zinc-500 leading-relaxed italic">{selectedNode.description || "Dynamic node synchronized from Knowledge Graph Store."}</p>
              </div>

              <div className="h-px bg-zinc-800" />

              <div className="space-y-4">
                <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-widest flex items-center gap-2">
                  <Layers size={14} /> Local Topology
                </h3>
                <div className="space-y-2">
                  {safeLinks
                    .filter(l => (l.source?.id || l.source) === selectedNode.id || (l.target?.id || l.target) === selectedNode.id)
                    .map((link, i) => {
                      const targetName = (link.source?.id || link.source) === selectedNode.id 
                        ? (link.target?.id || link.target) 
                        : (link.source?.id || link.source);
                      return (
                        <div key={i} className="bg-zinc-900 border border-zinc-800 p-3 rounded-xl flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="text-[10px] font-bold text-zinc-500">{link.label}</span>
                            <ChevronRight size={10} className="text-zinc-700" />
                            <span className="text-xs font-bold text-zinc-200">{targetName}</span>
                          </div>
                        </div>
                      );
                    })}
                </div>
              </div>

              <div className="space-y-4 pt-4">
                 <h3 className="text-[10px] font-black text-zinc-600 uppercase tracking-widest flex items-center gap-2">
                  <Database size={14} /> Provenance
                </h3>
                <div className="p-3 bg-zinc-900/50 border border-zinc-800 border-dashed rounded-xl text-[10px] text-zinc-500 font-mono">
                  State: PERSISTED
                  <br />
                  Degree: {safeLinks.filter(l => (l.source?.id || l.source) === selectedNode.id || (l.target?.id || l.target) === selectedNode.id).length}
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function cn(...classes: any[]) {
  return classes.filter(Boolean).join(' ');
}
