"""
Centralized configuration via pydantic-settings.
All secrets loaded from .env — never hardcoded.
"""

import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # ── LLM Providers ──
    nvidia_api_key: str = ""
    nvidia_model: str = "meta/llama-3.1-405b-instruct"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    
    # ── Hugging Face & Tools ──
    hf_token: str = ""
    tavily_api_key: str = ""

    # ── Storage ──
    chroma_persist_dir: str = "./data/chroma_db"
    graph_persist_path: str = "./data/knowledge_graph.json"

    # ── App ──
    log_level: str = "INFO"
    api_title: str = "Hybrid LLM + GraphRAG API"
    api_version: str = "1.0.0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    
    # ── Export Hugging Face Tokens to Environment ──
    if settings.hf_token:
        os.environ["HF_TOKEN"] = settings.hf_token
        # Silence symlink warnings on Windows
        os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
        
    return settings
