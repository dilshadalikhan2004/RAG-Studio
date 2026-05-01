"""
LangGraph workflow — compiles the agent graph.
Linear pipeline: Planner → Retriever → Generator → Evaluator
Intelligence is front-loaded in the Planner (fast semantic routing).
"""

from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.nodes import planner_node, retriever_node, generator_node, evaluator_node, researcher_node

def should_continue(state: AgentState):
    """Conditional edge to decide if research is needed."""
    eval_result = state.get("evaluation", {})
    # If the answer is hallucinated or incomplete, try researching once
    if not eval_result.get("is_satisfactory", True) and "WEB RESEARCH" not in state.get("combined_context", ""):
        return "research"
    return "end"

def build_agent_graph():
    """Build and compile the LangGraph agent workflow."""
    graph = StateGraph(AgentState)

    # ── Add nodes ──
    graph.add_node("planner", planner_node)
    graph.add_node("retriever", retriever_node)
    graph.add_node("researcher", researcher_node)
    graph.add_node("generator", generator_node)
    graph.add_node("evaluator", evaluator_node)

    # ── Define logic ──
    graph.set_entry_point("planner")
    graph.add_edge("planner", "retriever")
    graph.add_edge("retriever", "generator")
    graph.add_edge("generator", "evaluator")
    
    # Conditional Loop: Evaluator -> Researcher -> Generator -> Evaluator -> END
    graph.add_conditional_edges(
        "evaluator",
        should_continue,
        {
            "research": "researcher",
            "end": END
        }
    )
    graph.add_edge("researcher", "generator")

    return graph.compile()


# Singleton compiled graph
agent_pipeline = build_agent_graph()
