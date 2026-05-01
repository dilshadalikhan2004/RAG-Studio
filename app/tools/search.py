import os
import logging
from typing import List, Dict
from tavily import TavilyClient
from app.core.config import get_settings

logger = logging.getLogger("tools")

class SearchTool:
    def __init__(self):
        settings = get_settings()
        self.api_key = os.getenv("TAVILY_API_KEY")
        if self.api_key:
            self.client = TavilyClient(api_key=self.api_key)
        else:
            self.client = None
            logger.warning("TAVILY_API_KEY not found. Search tool will be disabled.")

    async def search(self, query: str, max_results: int = 5) -> str:
        """Perform a web search and return a condensed context string."""
        if not self.client:
            return "Web search is currently disabled (missing API key)."

        try:
            # Tavily handles search + content extraction
            response = self.client.search(query=query, search_depth="advanced", max_results=max_results)
            
            results = []
            for result in response.get("results", []):
                title = result.get("title", "No Title")
                content = result.get("content", "No Content")
                url = result.get("url", "#")
                results.append(f"SOURCE: {title} ({url})\nCONTENT: {content}")

            return "\n\n---\n\n".join(results)
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return f"Error performing web search: {e}"
