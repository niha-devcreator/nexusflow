"""Planner agent — decomposes objectives into actionable task lists."""

from __future__ import annotations

from typing import Any, Optional

from nexusflow.agents.base import BaseAgent, AgentConfig

PLANNER_SYSTEM_PROMPT = """You are a strategic planning agent. Your role is to:

1. Analyze complex objectives and break them into clear, actionable subtasks
2. Identify dependencies between tasks
3. Estimate relative complexity of each subtask
4. Assign the most suitable agent type for each subtask

Output format: A numbered list of subtasks, each with:
- Task description (1-2 sentences)
- Agent type recommendation (coder/reviewer/researcher)
- Dependencies (which tasks must complete first)

Be specific and concrete. Each subtask should be completable in a single agent execution.
Keep total subtasks under 10 for a single workflow."""


class PlannerAgent(BaseAgent):
    """Decomposes high-level objectives into structured task plans.

    Heavy token consumer by design — uses deep reasoning model
    for plan generation and optimization.
    """

    def __init__(self, config: Optional[AgentConfig] = None):
        default_config = AgentConfig(
            name="planner",
            context_window=128_000,
            max_output_tokens=4096,
            temperature=0.3,  # Low temp for consistent plans
            system_prompt=PLANNER_SYSTEM_PROMPT,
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
        """Generate a structured plan from the objective."""
        self._execution_count += 1

        result = await self._call_model(messages, model)

        self._total_tokens += result.get("total_tokens", 0)

        return {
            "content": result["content"],
            "input_tokens": result.get("input_tokens", 0),
            "output_tokens": result.get("output_tokens", 0),
            "cost_usd": result.get("cost_usd", 0),
            "metadata": {
                "agent": "planner",
                "execution": self._execution_count,
                **(metadata or {}),
            },
        }
