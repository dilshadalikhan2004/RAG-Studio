"""
Circuit Breaker and Smart LLM Router for production-grade resilience.
Manages the race between NVIDIA NIM (Cloud) and Ollama (Local).
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional, Callable
from app.llm.providers import LLMProviderManager

logger = logging.getLogger("llm_router")

class CircuitBreaker:
    def __init__(self, cooldown: int = 60):
        self.cooldown = cooldown
        self.is_open = False
        self.last_failure_time = 0.0

    def trip(self):
        self.is_open = True
        self.last_failure_time = time.time()
        logger.warning(f"Circuit Breaker TRIPPED. Cooldown: {self.cooldown}s")

    def check(self) -> bool:
        """Returns True if NVIDIA is available, False if we should skip."""
        if not self.is_open:
            return True
        
        if time.time() - self.last_failure_time > self.cooldown:
            self.is_open = False
            logger.info("Circuit Breaker CLOSED. Retrying NVIDIA.")
            return True
        
        return False

class LLMRouter:
    def __init__(self, provider_manager: LLMProviderManager):
        self.pm = provider_manager
        self.breaker = CircuitBreaker()

    async def generate_resilient(self, prompt: str, query_type: str) -> Dict[str, Any]:
        """Orchestrates LLM calls: Simple -> Ollama, Complex -> NVIDIA (w/ fallback)."""
        
        # 1. Simple queries go directly to local Ollama
        if query_type == "simple":
            logger.info("Simple query detected: Routing directly to Ollama.")
            return await self.pm.generate_local(prompt)

        # 2. Complex/Relational queries attempt NVIDIA first
        if self.breaker.check():
            try:
                logger.info(f"{query_type.capitalize()} query: Attempting NVIDIA NIM...")
                # 60s timeout for complex reasoning tasks (405B models need more time)
                return await asyncio.wait_for(self.pm.generate_nvidia(prompt), timeout=60.0)
            except (asyncio.TimeoutError, Exception) as e:
                logger.error(f"NVIDIA failed or timed out: {e}")
                self.breaker.trip()
                # Fallback to Ollama
                return await self.pm.generate_local(prompt)
        else:
            logger.info("Circuit breaker active: Routing directly to Ollama fallback.")
            return await self.pm.generate_local(prompt)

    async def _run_parallel_race(self, prompt: str) -> Dict[str, Any]:
        """Runs both providers and returns the first one to finish."""
        tasks = [
            asyncio.create_task(self.pm.generate_nvidia(prompt)),
            asyncio.create_task(self.pm.generate_local(prompt))
        ]
        
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        
        # Clean up pending tasks
        for task in pending:
            task.cancel()
            
        # Get the winner
        winner = list(done)[0]
        try:
            result = winner.result()
            logger.info(f"Race winner: {result['provider']}")
            return result
        except Exception as e:
            # If the winner failed, try the other one
            logger.error(f"Race winner failed: {e}")
            if len(pending) > 0:
                # This is a bit simplified, in production we'd wait for the other task
                return await self.pm.generate_local(prompt)
            raise e
