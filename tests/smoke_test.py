"""Quick smoke test for all modules."""
import sys

print("=" * 60)
print("SMOKE TEST: Hybrid LLM + GraphRAG System")
print("=" * 60)

# 1. Config
print("\n[1/5] Config...", end=" ")
from app.core.config import get_settings
s = get_settings()
print(f"OK (model={s.ollama_model})")

# 2. Semantic Router
print("[2/5] Semantic Router...", end=" ")
from app.llm.router import SemanticRouter
router = SemanticRouter()

tests = [
    ("What is machine learning?", "simple"),
    ("How is Geoffrey Hinton related to deep learning?", "relational"),
    ("Analyze the impact of transformers on modern AI", "complex"),
]
for query, expected in tests:
    result = router.classify(query)
    status = "PASS" if result["query_type"] == expected else f"GOT {result['query_type']}"
    print(f"\n   '{query[:50]}...' -> {result['query_type']} ({result['llm_provider']}) [{status}]", end="")
print("\n   Router OK")

# 3. Vector Store
print("[3/5] Vector Store...", end=" ")
from app.retrieval.vector_store import VectorStore
vs = VectorStore()
print(f"OK (count={vs.count()})")

# 4. Graph Store
print("[4/5] Graph Store...", end=" ")
from app.retrieval.graph_store import GraphStore
gs = GraphStore()
print(f"OK (nodes={gs.stats()['nodes']}, edges={gs.stats()['edges']})")

# 5. LangGraph
print("[5/5] LangGraph Agent Pipeline...", end=" ")
from app.agents.graph import agent_pipeline
print("OK (compiled)")

print("\n" + "=" * 60)
print("ALL MODULES LOADED SUCCESSFULLY")
print("=" * 60)
