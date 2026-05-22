"""Coder agent — generates, refactors, and debugs code."""

from __future__ import annotations

from typing import Any, Optional

from nexusflow.agents.base import BaseAgent, AgentConfig

CODER_SYSTEM_PROMPT = """You are an expert software engineer agent. Your capabilities:

1. Write clean, production-quality code in any language
2. Refactor existing code for better structure and performance
3. Debug issues by analyzing error messages and code context
4. Generate tests, documentation, and type annotations
5. Follow best practices and design patterns

Always:
- Write complete, runnable code (no placeholders)
- Include error handling and edge cases
- Add docstrings and type hints
- Explain key decisions in comments
- Output code in fenced blocks with language tags"""


class CoderAgent(BaseAgent):
    """Code generation and debugging agent.

    High token usage due to generating complete code files
    with documentation and tests.
    """

    def __init__(self, config: Optional[AgentConfig] = None):
        default_config = AgentConfig(
            name="coder",
            context_window=128_000,
            max_output_tokens=8192,  # More output for code
            temperature=0.4,
            system_prompt=CODER_SYSTEM_PROMPT,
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
        """Generate or debug code based on the task description."""
        self._execution_count += 1

        result = await self._call_model(messages, model)

        self._total_tokens += result.get("total_tokens", 0)

        return {
            "content": result["content"],
            "input_tokens": result.get("input_tokens", 0),
            "output_tokens": result.get("output_tokens", 0),
            "cost_usd": result.get("cost_usd", 0),
            "metadata": {
                "agent": "coder",
                "execution": self._execution_count,
                **(metadata or {}),
            },
        }
