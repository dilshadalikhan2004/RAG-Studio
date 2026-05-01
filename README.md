# 🚀 RAG-Studio: Hybrid Multi-Agent GraphRAG Platform

[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA-NIM-green.svg)](https://build.nvidia.com/)
[![Ollama](https://img.shields.io/badge/Local-Ollama-blue.svg)](https://ollama.com/)
[![CrewAI](https://img.shields.io/badge/Orchestration-CrewAI-red.svg)](https://www.crewai.com/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Frontend-Next.js-black.svg)](https://nextjs.org/)

**RAG-Studio** is a production-grade, context-aware document intelligence system. It utilizes a **Hybrid Retrieval Engine** (Vector + Knowledge Graph) and a **Multi-Agent Orchestration Layer** to provide high-fidelity reasoning for complex queries.

---

## 🏛️ Architecture Overview

The system operates on a **Semantic Routing** logic that balances cost, latency, and reasoning power:

1.  **Semantic Router**: Analyzes query intent (Simple, Relational, or Complex).
2.  **Tiered Retrieval**:
    *   **Vector RAG**: ChromaDB/FAISS for fast semantic search.
    *   **GraphRAG**: NetworkX-based knowledge graph for multi-hop relationship reasoning.
3.  **Agentic Orchestration**:
    *   **Fast Track (Local)**: Simple queries are handled by **Ollama (Llama 3.2)** for sub-second responses.
    *   **Collaborative Track (Cloud)**: Complex/Analytical queries trigger a **CrewAI** multi-agent team (Research Analyst + Strategist) powered by **NVIDIA NIM (Llama 3.1 405B)**.
4.  **Resilient Evaluation**: Every response is evaluated for hallucinations by a dual-mode fact-checker (Cloud with sub-5s local fallback).

---

## ✨ Key Features

*   **Hybrid GraphRAG**: Combines the precision of Vector search with the relational depth of Knowledge Graphs.
*   **Multi-Agent Intelligence**: Integrated **CrewAI** for autonomous research and synthesis on difficult comparative queries.
*   **NVIDIA NIM Integration**: Leverages frontier models (Llama 3.1 405B) for high-reasoning tasks.
*   **Production Resilience**: Circuit breakers and automatic fallbacks to local LLMs ensure the system stays online even if cloud APIs fail.
*   **Interactive Studio**: A premium Next.js dashboard to visualize the knowledge graph and agentic reasoning steps.

---

## 🛠️ Tech Stack

*   **Backend**: Python 3.11, FastAPI, LangGraph, CrewAI.
*   **LLMs**: NVIDIA NIM (Cloud), Ollama (Local).
*   **Vector Store**: ChromaDB / FAISS.
*   **Graph Engine**: NetworkX.
*   **Frontend**: Next.js 15, Tailwind CSS, TypeScript.

---

## 🚀 Getting Started

### 1. Prerequisites
*   [Ollama](https://ollama.com/) installed and running (`ollama serve`).
*   NVIDIA NIM API Key from [NVIDIA Build](https://build.nvidia.com/).

### 2. Environment Setup
Create a `.env` file in the root directory:
```env
# LLM Config
NVIDIA_API_KEY=your_nvidia_key
NVIDIA_MODEL=meta/llama-3.1-405b-instruct
OLLAMA_MODEL=llama3.2

# Search Tool
TAVILY_API_KEY=your_tavily_key

# App Config
LOG_LEVEL=INFO
```

### 3. Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Pull local model
ollama pull llama3.2
```

### 4. Running the Project
```bash
# Start Backend
uvicorn app.main:app --reload --port 8000

# Start Frontend (Studio)
cd studio
npm install
npm run dev
```

---

## 📊 Evaluation Metrics
The system logs real-time performance data:
*   **Retrieval Latency**: <100ms for vector search.
*   **Pipeline Latency**: Sub-3s for simple queries, ~40s for complex multi-agent reasoning.
*   **Groundedness**: Target 0.95+ verified by the RAGEvaluator node.

---

## 📜 License
Internal Development / Proprietary
