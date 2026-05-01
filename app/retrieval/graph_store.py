"""
NetworkX-based knowledge graph with Neo4j-portable schema.
Supports multi-hop traversal, entity lookup, and path finding.
"""

import json
import logging
import networkx as nx
from typing import List, Dict, Optional
from pathlib import Path
from app.core.config import get_settings

logger = logging.getLogger("graph_store")


class GraphStore:
    """
    Knowledge graph using NetworkX with a clean abstraction layer.
    Schema is designed so a Neo4j backend can be swapped in without changing the API.

    Nodes: {display_name, type, description}
    Edges: {relation, description, source_chunk}
    """

    def __init__(self):
        settings = get_settings()
        self.persist_path = settings.graph_persist_path
        self.graph = nx.DiGraph()
        self._load()

    # ── Write Operations ──

    def add_entity(self, name: str, entity_type: str, description: str = ""):
        """Add or merge an entity node."""
        key = name.lower().strip()
        if self.graph.has_node(key):
            existing_desc = self.graph.nodes[key].get("description", "")
            if description and description not in existing_desc:
                self.graph.nodes[key]["description"] = f"{existing_desc} {description}".strip()
        else:
            self.graph.add_node(key, display_name=name, type=entity_type, description=description)

    def add_relationship(self, source: str, target: str, relation: str, description: str = "", source_chunk: str = ""):
        """Add a directed edge between entities."""
        src = source.lower().strip()
        tgt = target.lower().strip()
        if not self.graph.has_node(src):
            self.add_entity(source, "UNKNOWN")
        if not self.graph.has_node(tgt):
            self.add_entity(target, "UNKNOWN")
        self.graph.add_edge(src, tgt, relation=relation, description=description, source_chunk=source_chunk)

    # ── Read Operations ──

    def query_entity(self, entity: str, hops: int = 2) -> Dict:
        """BFS traversal from an entity up to N hops."""
        key = entity.lower().strip()
        if not self.graph.has_node(key):
            key = self._fuzzy_find(entity)
            if not key:
                return {"entity": entity, "found": False, "neighbors": []}

        visited = set()
        queue = [(key, 0)]
        neighbors = []

        while queue:
            node, depth = queue.pop(0)
            if node in visited or depth > hops:
                continue
            visited.add(node)

            # Outgoing edges
            for succ in self.graph.successors(node):
                edge = self.graph[node][succ]
                neighbors.append({
                    "from": self.graph.nodes[node].get("display_name", node),
                    "to": self.graph.nodes[succ].get("display_name", succ),
                    "relation": edge.get("relation", ""),
                    "description": edge.get("description", ""),
                    "depth": depth + 1,
                })
                if depth + 1 < hops:
                    queue.append((succ, depth + 1))

            # Incoming edges
            for pred in self.graph.predecessors(node):
                edge = self.graph[pred][node]
                neighbors.append({
                    "from": self.graph.nodes[pred].get("display_name", pred),
                    "to": self.graph.nodes[node].get("display_name", node),
                    "relation": edge.get("relation", ""),
                    "description": edge.get("description", ""),
                    "depth": depth + 1,
                })
                if depth + 1 < hops:
                    queue.append((pred, depth + 1))

        return {
            "entity": entity,
            "found": True,
            "node_data": dict(self.graph.nodes[key]),
            "neighbors": neighbors,
            "total_relationships": len(neighbors),
        }

    def query_paths(self, source: str, target: str) -> List[List[Dict]]:
        """Find all simple paths between two entities (cutoff=4)."""
        src = self._fuzzy_find(source) or source.lower().strip()
        tgt = self._fuzzy_find(target) or target.lower().strip()
        paths = []
        try:
            for path in nx.all_simple_paths(self.graph, src, tgt, cutoff=4):
                steps = []
                for i in range(len(path) - 1):
                    edge = self.graph[path[i]][path[i + 1]]
                    steps.append({
                        "from": self.graph.nodes[path[i]].get("display_name", path[i]),
                        "to": self.graph.nodes[path[i + 1]].get("display_name", path[i + 1]),
                        "relation": edge.get("relation", ""),
                    })
                paths.append(steps)
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            pass
        return paths

    def get_context_for_entities(self, entities: List[str], hops: int = 2) -> str:
        """Build a text context block from graph relationships for given entities."""
        parts = []
        for entity in entities:
            result = self.query_entity(entity, hops=hops)
            if result["found"]:
                node = result.get("node_data", {})
                parts.append(f"Entity: {entity} (Type: {node.get('type', 'N/A')})")
                parts.append(f"  Description: {node.get('description', 'N/A')}")
                for n in result["neighbors"][:10]:
                    parts.append(f"  {n['from']} --[{n['relation']}]--> {n['to']}: {n['description']}")
        return "\n".join(parts)

    # ── Persistence ──

    def save(self):
        Path(self.persist_path).parent.mkdir(parents=True, exist_ok=True)
        data = nx.node_link_data(self.graph)
        with open(self.persist_path, "w") as f:
            json.dump(data, f, indent=2)

    def _load(self):
        if Path(self.persist_path).exists():
            with open(self.persist_path, "r") as f:
                data = json.load(f)
            self.graph = nx.node_link_graph(data)

    # ── Utilities ──

    def _fuzzy_find(self, name: str) -> Optional[str]:
        target = name.lower().strip()
        for node in self.graph.nodes:
            if target in node or node in target:
                return node
        return None

    def stats(self) -> Dict:
        types = set(self.graph.nodes[n].get("type", "UNKNOWN") for n in self.graph.nodes)
        return {"nodes": self.graph.number_of_nodes(), "edges": self.graph.number_of_edges(), "entity_types": list(types)}

    def delete_source(self, source_name: str):
        """Removes all edges associated with a source and cleans up isolated nodes."""
        logger.info(f"Deleting source from graph: {source_name}")
        
        # 1. Identify and remove edges
        edges_to_remove = []
        for u, v, data in self.graph.edges(data=True):
            source_chunk = data.get("source_chunk", "")
            if source_chunk.startswith(f"{source_name}_chunk_"):
                edges_to_remove.append((u, v))
        
        self.graph.remove_edges_from(edges_to_remove)
        
        # 2. Identify and remove isolated nodes (degree 0)
        isolated_nodes = [node for node, degree in dict(self.graph.degree()).items() if degree == 0]
        self.graph.remove_nodes_from(isolated_nodes)
        
        self.save()
        logger.info(f"Removed {len(edges_to_remove)} edges and {len(isolated_nodes)} isolated nodes.")

    def get_graph_data(self) -> Dict:
        """Export graph in D3-compatible format for visualization."""
        try:
            # node_link_data returns different keys depending on NetworkX version
            data = nx.node_link_data(self.graph)
            
            raw_nodes = data.get("nodes", [])
            raw_links = data.get("links") or data.get("edges") or []
            
            nodes = []
            for node in raw_nodes:
                node_id = node.get("id")
                nodes.append({
                    "id": node.get("display_name", node_id),
                    "type": node.get("type", "UNKNOWN"),
                    "val": 10 + self.graph.degree(node_id) if self.graph.has_node(node_id) else 10
                })
            
            links = []
            for link in raw_links:
                source = link["source"]
                target = link["target"]
                
                # Resolve source/target IDs (NetworkX might return indices)
                src_id = raw_nodes[source]["id"] if isinstance(source, int) else source
                tgt_id = raw_nodes[target]["id"] if isinstance(target, int) else target
                
                src_display = self.graph.nodes[src_id].get("display_name", src_id)
                tgt_display = self.graph.nodes[tgt_id].get("display_name", tgt_id)
                
                links.append({
                    "source": src_display,
                    "target": tgt_display,
                    "label": link.get("relation", "RELATED")
                })
                
            return {"nodes": nodes, "links": links}
        except Exception as e:
            logger.error(f"Error transforming graph data: {e}")
            return {"nodes": [], "links": []}
