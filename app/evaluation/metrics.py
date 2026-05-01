"""
Evaluation metrics — latency tracking, retrieval relevance, hallucination detection.
"""

from typing import List


class PipelineMetrics:
    """Collects and summarizes metrics across multiple queries."""

    def __init__(self):
        self.query_logs: List[dict] = []

    def log_query(self, query: str, metrics: dict, evaluation: dict):
        self.query_logs.append({
            "query": query,
            "metrics": metrics,
            "evaluation": evaluation,
        })

    def summary(self) -> dict:
        if not self.query_logs:
            return {"total_queries": 0}

        total = len(self.query_logs)
        latencies = [q["metrics"].get("total_wall_ms", 0) for q in self.query_logs]
        grounding_scores = [q["evaluation"].get("context_grounding_score", 0) for q in self.query_logs]
        quality_counts = {"good": 0, "review": 0}
        for q in self.query_logs:
            quality = q["evaluation"].get("quality", "review")
            quality_counts[quality] = quality_counts.get(quality, 0) + 1

        return {
            "total_queries": total,
            "latency": {
                "avg_ms": round(sum(latencies) / total),
                "min_ms": min(latencies),
                "max_ms": max(latencies),
                "p50_ms": sorted(latencies)[total // 2],
            },
            "grounding": {
                "avg_score": round(sum(grounding_scores) / total, 3),
                "min_score": round(min(grounding_scores), 3),
            },
            "quality_distribution": quality_counts,
        }


def evaluate_retrieval_relevance(query: str, retrieved_chunks: List[dict]) -> dict:
    """Simple keyword overlap relevance scoring for retrieved chunks."""
    query_words = set(query.lower().split())
    scores = []
    for chunk in retrieved_chunks:
        chunk_words = set(chunk["text"].lower().split())
        overlap = len(query_words & chunk_words) / max(len(query_words), 1)
        scores.append({"chunk_id": chunk["id"], "relevance": round(overlap, 3)})

    scores.sort(key=lambda x: x["relevance"], reverse=True)
    avg = sum(s["relevance"] for s in scores) / max(len(scores), 1)

    return {"per_chunk": scores, "avg_relevance": round(avg, 3), "top_k_count": len(scores)}
