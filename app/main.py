"""
FastAPI application entry point.
"""

import logging
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.routes import router

settings = get_settings()

# ── Logging ──
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s | %(name)-12s | %(levelname)-5s | %(message)s",
    datefmt="%H:%M:%S",
)

# ── App ──
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="Hybrid LLM + GraphRAG Document Intelligence System with Agentic Workflows",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.llm.providers import LLMProviderManager

app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    pm = LLMProviderManager()
    # Fire and forget warmup
    asyncio.create_task(pm.warmup())


@app.get("/")
async def root():
    return {
        "system": settings.api_title,
        "version": settings.api_version,
        "endpoints": {
            "query": "/api/v1/query",
            "ingest": "/api/v1/ingest",
            "health": "/api/v1/health",
            "docs": "/docs",
        },
    }
