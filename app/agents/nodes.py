"""
Optimized Agent nodes with Resilient LLM Routing.
Sub-50ms target for retrieval, Parallel Race for complex LLM tasks.
"""

import time
import asyncio
import logging
from app.llm.router import SemanticRouter
from app.llm.providers import LLMProviderManager
from app.llm.llm_router import LLMRouter
from app.llm.prompts import GROUNDED_QA_PROMPT, CHAIN_OF_THOUGHT_PROMPT
from app.retrieval.faiss_store import FAISSStore
from app.agents.state import AgentState

from app.tools.search import SearchTool
from app.agents.evaluator import RAGEvaluator
from app.agents.crew_handler import collaborative_generator

logger = logging.getLogger("nodes")

# ── Shared instances ──
_router = SemanticRouter()
_pm = LLMProviderManager()
_llm_router = LLMRouter(_pm)
_vector_store = FAISSStore()
_search_tool = SearchTool()
_evaluator = RAGEvaluator(_pm)

async def planner_node(state: AgentState) -> dict:
    """Classify query intent."""
    start = time.time()
    route = _router.classify(state["query"])
    latency = round((time.time() - start) * 1000)

    return {
        "query_type": route["query_type"],
        "retrieval_mode": route["retrieval_mode"],
        "routing_confidence": route["confidence"],
        "metrics": {"planning_ms": latency},
    }

async def retriever_node(state: AgentState) -> dict:
    """Fast retrieval with Intent-Aware prioritization."""
    start = time.time()
    query = state["query"].lower()
    
    # 1. Expand search if query is vague
    search_query = state["query"]
    if any(word in query for word in ["this", "image", "screenshot", "picture", "it"]):
        search_query = f"IMAGE ANALYSIS {state['query']}"
        logger.info(f"Vague query detected, expanding to image search: {search_query}")

    results = await _vector_store.search(search_query, top_k=12)
    
    # 2. Prioritize IMAGE ANALYSIS and WEB RESEARCH results in the context
    context_parts = []
    for r in results:
        source = r.get("metadata", {}).get("source", "Unknown Source")
        text = r['text']
        # Give visual and research results a priority label
        if "IMAGE ANALYSIS" in text:
            context_parts.insert(0, f"[URGENT - IMAGE CONTENT]:\n{text}")
        elif "WEB RESEARCH" in text:
            context_parts.insert(0, f"[EXTERNAL RESEARCH]:\n{text}")
        else:
            context_parts.append(f"[SOURCE: {source}]\n{text}")
    
    combined_context = "\n\n---\n\n".join(context_parts)
    latency = round((time.time() - start) * 1000)

    return {
        "vector_context": results,
        "combined_context": combined_context,
        "metrics": {**state.get("metrics", {}), "retrieval_ms": latency}
    }

async def researcher_node(state: AgentState) -> dict:
    """Autonomous Web Search for missing information."""
    query = state["query"]
    logger.info(f"Researching: {query}")
    
    search_results = await _search_tool.search(query)
    
    # Merge with existing context
    current_context = state.get("combined_context", "")
    new_context = f"{current_context}\n\n[WEB RESEARCH RESULTS]:\n{search_results}"
    
    return {
        "combined_context": new_context,
        "metrics": {**state.get("metrics", {}), "research_ms": 1000} # Mock latency
    }

async def generator_node(state: AgentState) -> dict:
    """Resilient generation using Circuit Breaker and Parallel Races."""
    context = state.get("combined_context", "")
    query = state["query"]
    query_type = state["query_type"]
    history_list = state.get("history", [])
    
    history_str = ""
    if history_list:
        formatted_history = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in history_list[-5:]])
        history_str = f"CONVERSATION HISTORY:\n{formatted_history}\n"

    if state["retrieval_mode"] == "deep":
        prompt = CHAIN_OF_THOUGHT_PROMPT.format(context=context, question=query, history=history_str)
    else:
        prompt = GROUNDED_QA_PROMPT.format(context=context, question=query, history=history_str)

    if not context.strip():
        context = "[SYSTEM NOTE]: No specific context found in your documents."

    # ── CrewAI Trigger for Complex Queries ──
    if query_type == "complex":
        logger.info("Complex query detected: Routing to CrewAI Multi-Agent Pipeline.")
        result = await asyncio.to_thread(collaborative_generator.run, state)
        return {
            "response": result["response"],
            "llm_metadata": {"provider": result["provider"], "model": result["model"]},
            "metrics": {**state.get("metrics", {}), "generation_ms": 0}, # CrewAI latency is harder to measure here
        }

    # Standard resilient generation for simple/relational queries
    result = await _llm_router.generate_resilient(prompt, query_type)

    return {
        "response": result["text"],
        "llm_metadata": {"provider": result["provider"], "model": result["model"]},
        "metrics": {**state.get("metrics", {}), "generation_ms": result["latency_ms"]},
    }

async def evaluator_node(state: AgentState) -> dict:
    """Advanced Hallucination Guardrails."""
    query = state["query"]
    response = state.get("response", "")
    context = [r['text'] for r in state.get("vector_context", [])]
    
    # Perform Fact-Check
    evaluation = await _evaluator.evaluate_response(query, response, context)
    
    metrics = state.get("metrics", {})
    total_ms = sum(v for k, v in metrics.items() if isinstance(v, (int, float)))
    
    return {
        "evaluation": evaluation,
        "metrics": {**metrics, "total_pipeline_ms": total_ms},
    }
