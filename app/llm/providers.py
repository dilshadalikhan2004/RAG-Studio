"""
LLM Provider Manager — Ollama (local) + NVIDIA NIM (cloud).
Removed Gemini integration as per user request.
"""

import ollama
from openai import OpenAI
import asyncio
import time
import logging
from app.core.config import get_settings

logger = logging.getLogger("providers")

class LLMProviderManager:
    """Manages dual LLM providers (Local Ollama + NVIDIA NIM Cloud)."""

    def __init__(self):
        settings = get_settings()
        self.nvidia_client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=settings.nvidia_api_key
        )
        self.nvidia_model = settings.nvidia_model
        self.ollama_model = settings.ollama_model

    async def warmup(self):
        """Warm up Ollama by preloading the model."""
        logger.info(f"Warming up Ollama model: {self.ollama_model}")
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: ollama.generate(model=self.ollama_model, prompt="", keep_alive="1h")
            )
            logger.info("Ollama warmed up and model pinned to memory.")
        except Exception as e:
            logger.error(f"Ollama warmup failed: {e}")

    async def generate_local(self, prompt: str, temperature: float = 0.3) -> dict:
        start = time.time()
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: ollama.chat(
                    model=self.ollama_model,
                    messages=[{"role": "user", "content": prompt}],
                    options={"temperature": temperature},
                ),
            )
            return {
                "text": response["message"]["content"],
                "provider": "ollama",
                "model": self.ollama_model,
                "latency_ms": round((time.time() - start) * 1000),
            }
        except Exception as e:
            raise ConnectionError(f"Ollama unavailable: {e}")

    async def analyze_image(self, image_bytes: bytes, prompt: str = "Describe this image.") -> dict:
        """Stub for vision analysis. Gemini was removed."""
        logger.warning("Vision analysis attempted but Gemini is removed from the project.")
        return {
            "text": "Vision analysis is currently disabled (Gemini removed).",
            "provider": "disabled",
            "latency_ms": 0
        }

    async def generate_nvidia(self, prompt: str, temperature: float = 0.3) -> dict:
        """Primary cloud generation via NVIDIA NIM."""
        start = time.time()
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.nvidia_client.chat.completions.create(
                    model=self.nvidia_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                )
            )
            return {
                "text": response.choices[0].message.content,
                "provider": "nvidia",
                "model": self.nvidia_model,
                "latency_ms": round((time.time() - start) * 1000),
            }
        except Exception as e:
            raise ConnectionError(f"NVIDIA NIM unavailable: {e}")

    async def generate_cloud(self, prompt: str, temperature: float = 0.3) -> dict:
        """Alias for generate_nvidia to maintain compatibility."""
        return await self.generate_nvidia(prompt, temperature)

    async def generate(self, prompt: str, provider: str = "local", temperature: float = 0.3) -> dict:
        if provider == "local":
            return await self.generate_local(prompt, temperature)
        return await self.generate_nvidia(prompt, temperature)
