import asyncio
import time
import logging
from app.llm.providers import LLMProviderManager
from app.llm.llm_router import LLMRouter

logging.basicConfig(level=logging.INFO)

async def test_resilience():
    pm = LLMProviderManager()
    router = LLMRouter(pm)
    
    prompt = "Explain machine learning in one sentence."
    
    print("\n--- TEST 1: Normal Operation (Complex Query -> Parallel Race) ---")
    start = time.time()
    result = await router.generate_resilient(prompt, "complex")
    print(f"Winner: {result['provider']} in {time.time()-start:.2f}s")
    
    print("\n--- TEST 2: Circuit Breaker Simulation (Simple Query) ---")
    # Trip the breaker manually
    router.breaker.trip()
    print("Circuit breaker is now OPEN.")
    
    start = time.time()
    result = await router.generate_resilient(prompt, "simple")
    print(f"Provider: {result['provider']} (Should be 'ollama' immediately)")
    print(f"Latency: {time.time()-start:.2f}s")
    
    if result['provider'] == 'ollama':
        print("\n[SUCCESS] Circuit breaker correctly bypassed Gemini.")
    else:
        print("\n[FAILURE] Circuit breaker did not bypass Gemini.")

if __name__ == "__main__":
    asyncio.run(test_resilience())
