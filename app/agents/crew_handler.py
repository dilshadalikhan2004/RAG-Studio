"""
CrewAI Handler — Orchestrates specialized agents for complex multi-step reasoning.
Triggered when the Semantic Router detects a 'complex' query intent.
"""

import os
import logging
from typing import Dict, Any
from crewai import Agent, Task, Crew, Process
from langchain_openai import ChatOpenAI
from app.core.config import get_settings
from app.agents.state import AgentState

logger = logging.getLogger("crew_handler")

class CollaborativeGenerator:
    def __init__(self):
        settings = get_settings()
        
        # CrewAI uses LiteLLM under the hood. For custom OpenAI-compatible endpoints like NVIDIA NIM,
        # it is most reliable to set environment variables and pass the model as a string.
        os.environ["OPENAI_API_BASE"] = "https://integrate.api.nvidia.com/v1"
        os.environ["OPENAI_API_KEY"] = settings.nvidia_api_key
        
        # Prefix with 'openai/' to tell LiteLLM to use the OpenAI chat handler
        self.llm = f"openai/{settings.nvidia_model}"

    def run(self, state: AgentState) -> Dict[str, Any]:
        """Executes a multi-agent collaboration to solve a complex query."""
        query = state["query"]
        context = state.get("combined_context", "")
        
        logger.info(f"Launching CrewAI for query: {query[:50]}...")

        # 1. Define Specialized Agents
        research_analyst = Agent(
            role="Precision Research Analyst",
            goal=f"Extract the most relevant evidence from the provided context to answer: {query}",
            backstory="You are a senior data analyst specialized in identifying subtle patterns and key facts in large datasets.",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

        strategic_synthesizer = Agent(
            role="Strategic Content Architect",
            goal=f"Synthesize a professional and comprehensive response to the user query: {query}",
            backstory="You are an expert at taking raw data and turning it into a structured, narrative-driven report that is easy to understand but highly detailed.",
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

        # 2. Define Tasks
        analysis_task = Task(
            description=(
                f"Analyze the following context thoroughly: \n\n{context}\n\n"
                f"Identify the key facts, entities, and relationships that directly answer: {query}"
            ),
            expected_output="A structured list of evidence, facts, and relationships found in the context.",
            agent=research_analyst
        )

        synthesis_task = Task(
            description=(
                "Using the facts identified by the Research Analyst, write the final response to the user. "
                "Ensure the response is structured, grounded in the facts, and addresses all parts of the user query."
            ),
            expected_output="A polished, professional final answer to the user's query.",
            agent=strategic_synthesizer,
            context=[analysis_task] # Links tasks together
        )

        # 3. Create and Kickoff the Crew
        crew = Crew(
            agents=[research_analyst, strategic_synthesizer],
            tasks=[analysis_task, synthesis_task],
            process=Process.sequential, # Simple sequential collaboration
            verbose=True
        )

        result = crew.kickoff()

        return {
            "response": str(result),
            "provider": "crewai-nvidia",
            "model": "meta/llama-3.1-405b-collaboration"
        }

# Singleton instance
collaborative_generator = CollaborativeGenerator()
