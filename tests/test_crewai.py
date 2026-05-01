"""
Test script to verify the CrewAI Multi-Agent collaboration pipeline.
This simulates a complex query and ensures the Research Analyst and Synthesizer can communicate.
"""

import os
import sys
import logging
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from app.agents.crew_handler import collaborative_generator
from app.agents.state import AgentState

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("test_crewai")

def test_complex_query():
    logger.info("🧪 Starting CrewAI Integration Test...")
    
    # 1. Mock the Agent State for a Complex Query
    mock_state: AgentState = {
        "query": "Analyze the relationship between Vector RAG and GraphRAG and explain when to use each.",
        "combined_context": (
            "Vector RAG uses high-dimensional embeddings to find semantically similar chunks. "
            "It is excellent for fact retrieval and answering 'what' questions. "
            "GraphRAG uses knowledge graphs (nodes and edges) to represent complex relationships. "
            "It is superior for multi-hop reasoning and answering 'how' or 'why' questions across large datasets."
        ),
        "query_type": "complex",
        "history": [],
        "vector_context": [],
        "metrics": {}
    }

    try:
        # 2. Run the CrewAI Pipeline
        logger.info("🚀 Triggering Multi-Agent Crew...")
        result = collaborative_generator.run(mock_state)

        # 3. Print Results
        print("\n" + "="*50)
        print("🤖 CREWAI RESPONSE SUMMARY")
        print("="*50)
        print(f"Provider: {result['provider']}")
        print(f"Model:    {result['model']}")
        print("\n--- FINAL ANSWER ---\n")
        print(result['response'])
        print("="*50 + "\n")
        
        logger.info("✅ Test Completed Successfully!")

    except Exception as e:
        logger.error(f"❌ Test Failed: {e}", exc_info=True)

if __name__ == "__main__":
    if not os.getenv("NVIDIA_API_KEY"):
        print("⚠️  Warning: NVIDIA_API_KEY not found in .env. Test will likely fail.")
    
    test_complex_query()
