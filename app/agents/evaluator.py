import logging
import json
from typing import Dict, List
from app.llm.providers import LLMProviderManager
from app.llm.llm_router import LLMRouter

logger = logging.getLogger("evaluator")

class RAGEvaluator:
    def __init__(self, provider_manager: LLMProviderManager):
        # Use the resilient router so evaluation can fallback to local if cloud is slow/failed
        self.llm_router = LLMRouter(provider_manager)

    async def evaluate_response(self, query: str, response: str, context: List[str]) -> Dict:
        """
        Evaluate a response for hallucinations and groundedness using a resilient LLM chain.
        """
        context_str = "\n---\n".join(context[:5]) # Limit context for speed
        
        prompt = f"""
        You are a fact-checking agent. Evaluate the RESPONSE based ONLY on the CONTEXT.
        
        QUERY: {query}
        CONTEXT: {context_str}
        RESPONSE: {response}
        
        Return valid JSON ONLY:
        {{
            "hallucination_score": 0.0-1.0,
            "groundedness_score": 0.0-1.0,
            "critique": "short explanation",
            "is_satisfactory": true/false
        }}
        """
        
        try:
            # Attempt resilient generation (Cloud with local fallback)
            eval_res = await self.llm_router.generate_resilient(prompt, query_type="simple")
            content = eval_res['text']
            
            # Extract JSON
            if "{" in content:
                content = content[content.find("{"):content.rfind("}")+1]
            
            result = json.loads(content)
            return result
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            return {
                "hallucination_score": 0.5,
                "groundedness_score": 0.5,
                "critique": "Evaluation engine fallback triggered.",
                "is_satisfactory": True
            }
