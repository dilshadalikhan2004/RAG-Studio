"""
Semantic Router — Vector-based query classification (~50ms vs ~3s for LLM classification).
Pre-embeds route descriptions, then classifies incoming queries via cosine similarity.
"""

import numpy as np
import re
from chromadb.utils import embedding_functions

# ── Route Definitions ──
# Each route has example queries that define its semantic "centroid"
ROUTES = {
    "simple": [
        "What is the definition of",
        "Who is",
        "When was",
        "Where is",
        "Simple factual question",
        "Direct answer lookup",
        "What does this term mean",
        "Tell me about",
        "What is",
    ],
    "relational": [
        "How is X related to Y",
        "What is the connection between",
        "What entities are involved",
        "Show the relationship between",
        "How do these interact",
        "What connects",
        "What is the impact of X on Y",
        "How does X influence Y",
        "How is person related to topic",
        "What role did person play in event",
        "Who contributed to this field",
        "Describe the link between concept and technology",
        "What organizations are connected to this person",
    ],
    "complex": [
        "Compare and contrast",
        "Analyze the relationship between",
        "Explain the implications of",
        "Analyze the impact of",
        "What are the consequences",
        "Provide a detailed analysis",
        "Synthesize information about",
        "Multi-step reasoning",
        "What would happen if",
        "Why does this matter",
        "Evaluate the tradeoffs between",
        "What is the best way to combine",
    ],
}

# Keywords that strongly indicate relational intent
_RELATIONAL_KEYWORDS = {"related", "relationship", "connection", "between", "influence",
                        "connected", "impact on", "role in", "contributed", "link"}


class SemanticRouter:
    """Classifies queries into routes using fast regex + embedding similarity."""

    _SIMPLE_PREFIXES = re.compile(r"^(who|what|where|when|is|are|tell me|can you|does|list)\b", re.I)
    _RELATIONAL_KEYWORDS_RE = re.compile(r"\b(related|relationship|connection|between|link|influence|impact)\b", re.I)
    _COMPLEX_KEYWORDS_RE = re.compile(r"\b(compare|contrast|analyze|analyze the impact|implications|consequences|tradeoffs|synthesize)\b", re.I)

    def __init__(self):
        self.ef = embedding_functions.DefaultEmbeddingFunction()
        self.route_centroids: dict[str, np.ndarray] = {}
        self._build_routes()

    def _build_routes(self):
        """Pre-compute centroid embedding for each route."""
        for route_name, descriptions in ROUTES.items():
            embeddings = self.ef(descriptions)
            self.route_centroids[route_name] = np.mean(embeddings, axis=0)

    def classify(self, query: str) -> dict:
        """Classify a query and return routing decision."""
        query_lower = query.lower().strip()

        # ── FAST TRACK 1: Simple Regex ──
        # EXCEPTION: "Who is" queries about a person should be treated as relational to find document data.
        is_who_is_person = query_lower.startswith("who is") and len(query_lower.split()) < 6
        
        if self._SIMPLE_PREFIXES.match(query_lower) and not is_who_is_person and len(query_lower.split()) < 15:
            return {
                "query_type": "simple",
                "confidence": 1.0,
                "retrieval_mode": "fast",
                "llm_provider": "local",
                "method": "fast_track_regex"
            }

        # ── FAST TRACK 2: Relational Keywords ──
        if self._RELATIONAL_KEYWORDS_RE.search(query_lower):
            return {
                "query_type": "relational",
                "confidence": 0.9,
                "retrieval_mode": "fast",
                "llm_provider": "local",
                "method": "fast_track_keyword_relational"
            }

        # ── FAST TRACK 3: Complex Keywords ──
        if self._COMPLEX_KEYWORDS_RE.search(query_lower):
            return {
                "query_type": "complex",
                "confidence": 0.9,
                "retrieval_mode": "deep",
                "llm_provider": "cloud",
                "method": "fast_track_keyword_complex"
            }

        # ── FALLBACK: Semantic Embedding (The 1s operation) ──
        query_embedding = np.array(self.ef([query])[0])

        scores = {}
        for route_name, centroid in self.route_centroids.items():
            similarity = float(
                np.dot(query_embedding, centroid)
                / (np.linalg.norm(query_embedding) * np.linalg.norm(centroid))
            )
            scores[route_name] = round(similarity, 4)

        # ── Keyword boost for relational queries ──
        if any(kw in query_lower for kw in _RELATIONAL_KEYWORDS):
            scores["relational"] = round(scores.get("relational", 0) + 0.05, 4)

        best_route = max(scores, key=scores.get)

        # ── Routing Logic (Performance Optimized) ──
        if best_route == "complex":
            retrieval_mode = "deep"
            llm_provider = "cloud"
        else:
            # Both 'simple' and 'relational' use precomputed Fast Mode
            retrieval_mode = "fast"
            llm_provider = "local"

        return {
            "query_type": best_route,
            "confidence": scores[best_route],
            "all_scores": scores,
            "retrieval_mode": retrieval_mode,
            "llm_provider": llm_provider,
        }
