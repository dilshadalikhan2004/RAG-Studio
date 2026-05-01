"""
FastAPI routes — /query, /ingest, /health
"""

import logging
import time
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File # Added UploadFile and File
from app.api.models import QueryRequest, QueryResponse, IngestRequest, IngestResponse, HealthResponse
from app.agents.graph import agent_pipeline
from app.retrieval.ingestion import IngestionPipeline
from app.retrieval.faiss_store import FAISSStore
from app.retrieval.graph_store import GraphStore

logger = logging.getLogger("api")
router = APIRouter()

@router.post("/query", response_model=QueryResponse)
async def query_documents(req: QueryRequest):
    """
    Main query endpoint — runs the full agent pipeline.
    """
    logger.info(f"Query received: {req.query[:80]}...")
    start = time.time()

    try:
        # Initialize state with optional mode override from Studio
        initial_state = {
            "query": req.query,
            "history": req.history or [],
            "query_type": "",
            "retrieval_mode": req.retrieval_mode or "", # Allow Studio override
            "llm_provider": "",
            "routing_confidence": 0.0,
            "vector_context": [],
            "graph_context": "",
            "combined_context": "",
            "response": "",
            "llm_metadata": {},
            "evaluation": {},
            "metrics": {},
        }

        result = await agent_pipeline.ainvoke(initial_state)

        total_ms = round((time.time() - start) * 1000)
        result["metrics"]["total_wall_ms"] = total_ms

        logger.info(f"Query completed in {total_ms}ms | type={result['query_type']} | mode={result['retrieval_mode']}")

        return QueryResponse(
            query=req.query,
            response=result["response"],
            query_type=result["query_type"],
            retrieval_mode=result["retrieval_mode"],
            llm_provider=result.get("llm_metadata", {}).get("provider", result["llm_provider"]),
            evaluation=result["evaluation"],
            metrics=result["metrics"],
            vector_context=result.get("vector_context", [])
        )

    except Exception as e:
        logger.error(f"Query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(file: UploadFile = File(...)):
    """Ingest uploaded documents directly into vector store + knowledge graph."""
    try:
        content = await file.read()
        pipeline = IngestionPipeline()
        result = await pipeline.ingest_bytes(content, file.filename)
        return IngestResponse(status="success", details=result)
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check — reports FAISS store stats."""
    try:
        vs = FAISSStore()
        gs = GraphStore()
        return HealthResponse(
            status="healthy",
            vector_store_count=vs.count(),
            graph_stats=gs.stats(),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@router.get("/graph")
async def get_graph():
    """Returns the full knowledge graph for visualization."""
    try:
        gs = GraphStore()
        return gs.get_graph_data()
    except Exception as e:
        logger.error(f"Failed to fetch graph: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents")
async def list_documents():
    """Returns a list of all unique documents currently in the store."""
    try:
        vs = FAISSStore()
        return {"documents": vs.list_sources()}
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/documents/{name}")
async def delete_document(name: str):
    """Deletes all data associated with a specific document."""
    try:
        vs = FAISSStore()
        gs = GraphStore()
        
        # Delete from both stores
        vector_deleted = vs.delete_source(name)
        gs.delete_source(name)
        
        if not vector_deleted:
            raise HTTPException(status_code=404, detail=f"Document '{name}' not found.")
            
        return {"status": "deleted", "document": name}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document: {e}")
        raise HTTPException(status_code=500, detail=str(e))
