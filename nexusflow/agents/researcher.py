"""Researcher agent — information gathering, analysis, and synthesis."""

from __future__ import annotations

from typing import Any, Optional

from nexusflow.agents.base import BaseAgent, AgentConfig

RESEARCHER_SYSTEM_PROMPT = """You are a research and analysis agent. Your capabilities:

1. Analyze complex topics and provide structured summaries
2. Compare approaches, tools, and technologies
3. Extract key insights from large amounts of information
4. Provide evidence-based recommendations
5. Identify patterns, trends, and opportunities

Output should be:
- Well-structured with clear headings
- Fact-based with reasoning explained
- Actionable with specific recommendations
- Concise but comprehensive"""


class ResearcherAgent(BaseAgent):
    """Research and analysis agent.

    Processes large amounts of context for comprehensive analysis,
    contributing to high token consumption in research-heavy workflows.
    """

    def __init__(self, config: Optional[AgentConfig] = None):
        default_config = AgentConfig(
            name="researcher",
            context_window=128_000,
            max_output_tokens=4096,
            temperature=0.5,
            system_prompt=RESEARCHER_SYSTEM_PROMPT,
        )
        if config:
            for k, v in config.__dict__.items():
                if v is not None:
                    setattr(default_config, k, v)
        super().__init__(default_config)

    async def execute(
        self,
        messages: list[dict[str, str]],
        model: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Perform research and analysis on the given topic."""
        self._execution_count += 1

        result = await self._call_model(messages, model)

        self._total_tokens += result.get("total_tokens", 0)

        return {
            "content": result["content"],
            "input_tokens": result.get("input_tokens", 0),
            "output_tokens": result.get("output_tokens", 0),
            "cost_usd": result.get("cost_usd", 0),
            "metadata": {
                "agent": "researcher",
                "execution": self._execution_count,
                **(metadata or {}),
            },
        }
