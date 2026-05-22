"""
Multi-model routing engine.

Routes tasks to the optimal model based on:
- Task complexity (simple/medium/complex/reasoning)
- Cost budget constraints
- Latency requirements
- Model capability matching
"""

from __future__ import annotations

import time
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger(__name__)


class TaskComplexity(Enum):
    SIMPLE = "simple"          # Factual recall, formatting, translation
    MEDIUM = "medium"          # Summarization, code completion, analysis
    COMPLEX = "complex"        # Multi-step reasoning, architecture design
    REASONING = "reasoning"    # Deep chain-of-thought, math proofs, debugging


@dataclass
class ModelProfile:
    """Capability profile for a model endpoint."""
    name: str
    provider: str
    model_id: str
    context_window: int
    cost_per_1k_input: float   # USD
    cost_per_1k_output: float  # USD
    avg_latency_ms: float
    strengths: list[str] = field(default_factory=list)
    max_complexity: TaskComplexity = TaskComplexity.REASONING
    supports_vision: bool = False
    supports_function_calling: bool = False


# Pre-configured model profiles (MiMo-centric)
MODEL_PROFILES: dict[str, ModelProfile] = {
    "mimo-v2.5-pro": ModelProfile(
        name="MiMo V2.5 Pro",
        provider="xiaomi",
        model_id="mimo-v2.5-pro",
        context_window=128_000,
        cost_per_1k_input=0.0008,
        cost_per_1k_output=0.0032,
        avg_latency_ms=800,
        strengths=["reasoning", "code", "math", "multilingual"],
        max_complexity=TaskComplexity.REASONING,
        supports_vision=True,
        supports_function_calling=True,
    ),
    "mimo-v2.5-flash": ModelProfile(
        name="MiMo V2.5 Flash",
        provider="xiaomi",
        model_id="mimo-v2.5-flash",
        context_window=128_000,
        cost_per_1k_input=0.0002,
        cost_per_1k_output=0.0008,
        avg_latency_ms=300,
        strengths=["speed", "simple-tasks", "chat"],
        max_complexity=TaskComplexity.MEDIUM,
        supports_vision=True,
        supports_function_calling=True,
    ),
    "mimo-v2.5-reasoning": ModelProfile(
        name="MiMo V2.5 Reasoning",
        provider="xiaomi",
        model_id="mimo-v2.5-reasoning",
        context_window=128_000,
        cost_per_1k_input=0.002,
        cost_per_1k_output=0.008,
        avg_latency_ms=2000,
        strengths=["deep-reasoning", "math", "code-review", "planning"],
        max_complexity=TaskComplexity.REASONING,
        supports_function_calling=True,
    ),
    "claude-sonnet-4": ModelProfile(
        name="Claude Sonnet 4",
        provider="anthropic",
        model_id="claude-sonnet-4-20250514",
        context_window=200_000,
        cost_per_1k_input=0.003,
        cost_per_1k_output=0.015,
        avg_latency_ms=1200,
        strengths=["code", "analysis", "writing"],
        max_complexity=TaskComplexity.REASONING,
        supports_vision=True,
        supports_function_calling=True,
    ),
    "gpt-4o": ModelProfile(
        name="GPT-4o",
        provider="openai",
        model_id="gpt-4o",
        context_window=128_000,
        cost_per_1k_input=0.0025,
        cost_per_1k_output=0.01,
        avg_latency_ms=900,
        strengths=["general", "vision", "code"],
        max_complexity=TaskComplexity.COMPLEX,
        supports_vision=True,
        supports_function_calling=True,
    ),
}

COMPLEXITY_HIERARCHY = {
    TaskComplexity.SIMPLE: 0,
    TaskComplexity.MEDIUM: 1,
    TaskComplexity.COMPLEX: 2,
    TaskComplexity.REASONING: 3,
}


class ModelRouter:
    """Routes tasks to optimal model based on complexity, budget, and latency."""

    def __init__(
        self,
        profiles: Optional[dict[str, ModelProfile]] = None,
        budget_per_task_usd: float = 0.05,
        prefer_speed: bool = False,
        preferred_provider: Optional[str] = None,
    ):
        self.profiles = profiles or MODEL_PROFILES
        self.budget_per_task_usd = budget_per_task_usd
        self.prefer_speed = prefer_speed
        self.preferred_provider = preferred_provider
        self._routing_log: list[dict[str, Any]] = []

    def classify_complexity(self, task_description: str, context_tokens: int = 0) -> TaskComplexity:
        """Classify task complexity based on description heuristics.

        In production, this calls a lightweight classifier model.
        Here we use keyword + token-count heuristics for offline operation.
        """
        desc_lower = task_description.lower()
        score = 0

        # Reasoning signals
        reasoning_keywords = [
            "prove", "debug", "root cause", "architect", "design system",
            "multi-step", "trade-off", "optimize", "chain of thought",
            "mathematical", "formal verification", "security audit",
        ]
        score += sum(2 for kw in reasoning_keywords if kw in desc_lower)

        # Complex signals
        complex_keywords = [
            "refactor", "migrate", "implement", "build", "integrate",
            "database schema", "api design", "distributed", "pipeline",
            "workflow", "orchestrat", "multi-agent",
        ]
        score += sum(1 for kw in complex_keywords if kw in desc_lower)

        # Medium signals
        medium_keywords = [
            "summarize", "explain", "write", "generate", "convert",
            "format", "parse", "extract", "analyze",
        ]
        score += sum(0.5 for kw in medium_keywords if kw in desc_lower)

        # Context size penalty
        if context_tokens > 50_000:
            score += 2
        elif context_tokens > 20_000:
            score += 1

        if score >= 4:
            return TaskComplexity.REASONING
        elif score >= 2:
            return TaskComplexity.COMPLEX
        elif score >= 1:
            return TaskComplexity.MEDIUM
        else:
            return TaskComplexity.SIMPLE

    def route(
        self,
        task_description: str,
        context_tokens: int = 0,
        required_strengths: Optional[list[str]] = None,
        force_model: Optional[str] = None,
    ) -> tuple[ModelProfile, dict[str, Any]]:
        """Select optimal model for a task. Returns (profile, routing_metadata)."""

        if force_model and force_model in self.profiles:
            profile = self.profiles[force_model]
            meta = {"forced": True, "model": force_model, "reason": "explicit_override"}
            self._routing_log.append(meta)
            return profile, meta

        complexity = self.classify_complexity(task_description, context_tokens)
        required_level = COMPLEXITY_HIERARCHY[complexity]

        candidates = []
        for name, profile in self.profiles.items():
            model_level = COMPLEXITY_HIERARCHY[profile.max_complexity]
            if model_level < required_level:
                continue

            # Check strength match
            if required_strengths:
                if not any(s in profile.strengths for s in required_strengths):
                    continue

            # Estimate cost for this task
            est_input_tokens = context_tokens + len(task_description.split()) * 2
            est_output_tokens = 500  # rough estimate
            est_cost = (
                (est_input_tokens / 1000) * profile.cost_per_1k_input
                + (est_output_tokens / 1000) * profile.cost_per_1k_output
            )

            if est_cost > self.budget_per_task_usd and not self.prefer_speed:
                continue

            candidates.append((profile, est_cost))

        if not candidates:
            # Fallback: cheapest model that can handle the complexity
            for name, profile in self.profiles.items():
                model_level = COMPLEXITY_HIERARCHY[profile.max_complexity]
                if model_level >= required_level:
                    candidates.append((profile, float("inf")))
            if not candidates:
                # Ultimate fallback
                fallback = list(self.profiles.values())[0]
                meta = {"model": fallback.name, "complexity": complexity.value, "fallback": True}
                return fallback, meta

        # Sort by preference
        if self.prefer_speed:
            candidates.sort(key=lambda x: x[0].avg_latency_ms)
        else:
            candidates.sort(key=lambda x: x[1])  # cheapest first

        # Apply provider preference
        if self.preferred_provider:
            preferred = [
                (p, c) for p, c in candidates if p.provider == self.preferred_provider
            ]
            if preferred:
                candidates = preferred

        selected, est_cost = candidates[0]
        meta = {
            "model": selected.name,
            "provider": selected.provider,
            "complexity": complexity.value,
            "estimated_cost_usd": round(est_cost, 6),
            "candidates_evaluated": len(candidates),
        }
        self._routing_log.append(meta)
        return selected, meta

    def get_routing_history(self) -> list[dict[str, Any]]:
        return self._routing_log.copy()

    def estimate_tokens_for_cost(
        self, model_name: str, budget_usd: float, input_output_ratio: float = 0.7
    ) -> dict[str, int]:
        """Estimate how many tokens can be processed within a budget."""
        if model_name not in self.profiles:
            raise ValueError(f"Unknown model: {model_name}")

        profile = self.profiles[model_name]
        input_budget = budget_usd * input_output_ratio
        output_budget = budget_usd * (1 - input_output_ratio)

        max_input = int((input_budget / profile.cost_per_1k_input) * 1000)
        max_output = int((output_budget / profile.cost_per_1k_output) * 1000)

        return {
            "max_input_tokens": max_input,
            "max_output_tokens": max_output,
            "total_tokens": max_input + max_output,
            "budget_usd": budget_usd,
        }
