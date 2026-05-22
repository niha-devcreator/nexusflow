"""Base agent class and common agent utilities."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """Configuration for an agent."""
    name: str = "agent"
    model: Optional[str] = None
    context_window: int = 128_000
    max_output_tokens: int = 4096
    temperature: float = 0.7
    system_prompt: str = ""
    tools: list[dict[str, Any]] = field(default_factory=list)
    retry_count: int = 2
    timeout_s: float = 120.0


class BaseAgent(ABC):
    """Abstract base class for all NexusFlow agents.

    Agents are the execution units in the orchestration system.
    Each agent has a specific role (planner, coder, reviewer, etc.)
    and communicates through the context manager.
    """

    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or AgentConfig()
        self.name = self.config.name
        self.context_window = self.config.context_window
        self.system_prompt = self.config.system_prompt
        self._execution_count: int = 0
        self._total_tokens: int = 0

    @abstractmethod
    async def execute(
        self,
        messages: list[dict[str, str]],
        model: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Execute the agent's task.

        Args:
            messages: Conversation context messages
            model: Model ID to use for this execution
            metadata: Additional metadata (task_id, routing info, etc.)

        Returns:
            dict with keys:
                - content: str (the response)
                - input_tokens: int
                - output_tokens: int
                - cost_usd: float
                - metadata: dict (optional extra info)
        """
        ...

    async def _call_model(
        self,
        messages: list[dict[str, str]],
        model: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict[str, Any]:
        """Call the underlying model API.

        In production, this connects to the actual provider API.
        For development/testing, returns simulated responses.
        """
        temp = temperature or self.config.temperature
        max_tok = max_tokens or self.config.max_output_tokens

        # Simulate API call (replace with real client in production)
        # In the actual implementation, this uses httpx/aiohttp to call:
        # - platform.xiaomimimo.com for MiMo models
        # - api.anthropic.com for Claude
        # - api.openai.com for GPT
        from nexusflow.utils.model_client import ModelClient

        client = ModelClient()
        return await client.chat(
            model=model,
            messages=messages,
            temperature=temp,
            max_tokens=max_tok,
        )

    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation."""
        return len(text) // 4

    def _calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        model: str,
    ) -> float:
        """Calculate cost for a model call."""
        from nexusflow.core.router import MODEL_PROFILES

        profile = MODEL_PROFILES.get(model)
        if not profile:
            return 0.0

        return (
            (input_tokens / 1000) * profile.cost_per_1k_input
            + (output_tokens / 1000) * profile.cost_per_1k_output
        )

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name}, executions={self._execution_count})"
