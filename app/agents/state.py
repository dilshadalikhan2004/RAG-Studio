"""
LangGraph state definition — the single source of truth flowing through the agent graph.
"""

from typing import TypedDict, Optional


class AgentState(TypedDict):
    """State that flows through all LangGraph nodes."""
    # ── Input ──
    query: str
    history: Optional[list[dict[str, str]]] = []  # List of {"role": "user/assistant", "content": "..."}

    # ── Routing (set by Planner) ──
    query_type: str           # "simple" | "relational" | "complex"
    retrieval_mode: str       # "vector" | "graph" | "hybrid"
    llm_provider: str         # "local" | "cloud"
    routing_confidence: float

    # ── Retrieved Context (set by Retriever) ──
    vector_context: list[dict]
    graph_context: str
    combined_context: str

    # ── Response (set by Generator) ──
    response: str
    llm_metadata: dict

    # ── Evaluation (set by Evaluator) ──
    evaluation: dict

    # ── Metrics ──
    metrics: dict
