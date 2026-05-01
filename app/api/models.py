"""
Pydantic models for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import Optional


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, description="The question to answer")
    top_k: int = Field(5, ge=1, le=20, description="Number of chunks to retrieve")
    retrieval_mode: Optional[str] = Field(None, description="Override retrieval mode (fast/deep)")
    history: Optional[list[dict[str, str]]] = []


class QueryResponse(BaseModel):
    query: str
    response: str
    query_type: str
    retrieval_mode: str
    llm_provider: str
    evaluation: dict
    metrics: dict
    vector_context: Optional[list] = []


class IngestRequest(BaseModel):
    path: str = Field(..., description="Path to a .txt file or directory of .txt files")


class IngestResponse(BaseModel):
    status: str
    details: dict


class HealthResponse(BaseModel):
    status: str
    vector_store_count: int
    graph_stats: dict
