"""Reviewer agent — code review, quality analysis, and security audit."""

from __future__ import annotations

from typing import Any, Optional

from nexusflow.agents.base import BaseAgent, AgentConfig

REVIEWER_SYSTEM_PROMPT = """You are a senior code reviewer and security auditor. Your role:

1. Review code for correctness, performance, and maintainability
2. Identify security vulnerabilities and potential exploits
3. Check adherence to best practices and coding standards
4. Suggest specific improvements with code examples
5. Verify error handling and edge case coverage

Output format:
- Severity: CRITICAL / HIGH / MEDIUM / LOW / INFO
- Category: security / performance / correctness / style / architecture
- Description of the issue
- Suggested fix (with code if applicable)

Be thorough but constructive. Focus on impactful issues first."""


class ReviewerAgent(BaseAgent):
    """Code review and quality analysis agent.

    Deep analysis requires significant context processing,
    making it a heavy token consumer.
    """

    def __init__(self, config: Optional[AgentConfig] = None):
        default_config = AgentConfig(
            name="reviewer",
            context_window=200_000,  # Large context for full codebase review
            max_output_tokens=4096,
            temperature=0.2,  # Very low for consistent reviews
            system_prompt=REVIEWER_SYSTEM_PROMPT,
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
        """Perform code review or security audit."""
        self._execution_count += 1

        result = await self._call_model(messages, model)

        self._total_tokens += result.get("total_tokens", 0)

        return {
            "content": result["content"],
            "input_tokens": result.get("input_tokens", 0),
            "output_tokens": result.get("output_tokens", 0),
            "cost_usd": result.get("cost_usd", 0),
            "metadata": {
                "agent": "reviewer",
                "execution": self._execution_count,
                **(metadata or {}),
            },
        }
