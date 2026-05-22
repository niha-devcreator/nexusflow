"""Tests for the model router."""

import pytest
from nexusflow.core.router import (
    ModelRouter,
    ModelProfile,
    TaskComplexity,
    MODEL_PROFILES,
    COMPLEXITY_HIERARCHY,
)


class TestModelRouter:
    def setup_method(self):
        self.router = ModelRouter(budget_per_task_usd=0.10)

    def test_classify_simple(self):
        complexity = self.router.classify_complexity("Translate hello to French")
        assert complexity == TaskComplexity.SIMPLE

    def test_classify_medium(self):
        complexity = self.router.classify_complexity("Summarize this article about AI")
        assert complexity in (TaskComplexity.SIMPLE, TaskComplexity.MEDIUM)

    def test_classify_complex(self):
        complexity = self.router.classify_complexity(
            "Build a distributed pipeline with API design and database schema"
        )
        assert complexity in (TaskComplexity.COMPLEX, TaskComplexity.REASONING)

    def test_classify_reasoning(self):
        complexity = self.router.classify_complexity(
            "Debug root cause of race condition and prove the fix is correct with multi-step analysis"
        )
        assert complexity == TaskComplexity.REASONING

    def test_classify_with_context(self):
        # Higher context should push complexity up
        low = self.router.classify_complexity("Analyze this data", context_tokens=1000)
        high = self.router.classify_complexity("Analyze this data", context_tokens=100_000)
        assert COMPLEXITY_HIERARCHY[high] >= COMPLEXITY_HIERARCHY[low]

    def test_route_returns_profile(self):
        profile, meta = self.router.route("Simple task")
        assert isinstance(profile, ModelProfile)
        assert "model" in meta
        assert "complexity" in meta

    def test_route_forced_model(self):
        profile, meta = self.router.route(
            "Any task", force_model="mimo-v2.5-pro"
        )
        assert profile.name == "MiMo V2.5 Pro"
        assert meta.get("forced") is True

    def test_route_respects_budget(self):
        cheap_router = ModelRouter(budget_per_task_usd=0.0001)
        profile, meta = cheap_router.route(
            "Implement a complex distributed system with security audit"
        )
        # Should still find a model, even if expensive
        assert profile is not None

    def test_route_preferred_provider(self):
        router = ModelRouter(preferred_provider="xiaomi")
        profile, meta = router.route("Write a function")
        assert profile.provider == "xiaomi"

    def test_route_prefer_speed(self):
        router = ModelRouter(prefer_speed=True)
        profile, meta = router.route("Simple chat")
        # Should pick faster model
        assert profile.avg_latency_ms <= 1000

    def test_estimate_tokens(self):
        result = self.router.estimate_tokens_for_cost("mimo-v2.5-pro", 1.0)
        assert result["max_input_tokens"] > 0
        assert result["max_output_tokens"] > 0
        assert result["budget_usd"] == 1.0

    def test_estimate_unknown_model(self):
        with pytest.raises(ValueError):
            self.router.estimate_tokens_for_cost("nonexistent-model", 1.0)

    def test_routing_history(self):
        self.router.route("Task 1")
        self.router.route("Task 2")
        history = self.router.get_routing_history()
        assert len(history) == 2


class TestModelProfiles:
    def test_all_profiles_have_required_fields(self):
        for name, profile in MODEL_PROFILES.items():
            assert profile.name
            assert profile.provider
            assert profile.model_id
            assert profile.context_window > 0
            assert profile.cost_per_1k_input >= 0
            assert profile.cost_per_1k_output >= 0
            assert profile.avg_latency_ms > 0

    def test_mimo_profiles_exist(self):
        assert "mimo-v2.5-pro" in MODEL_PROFILES
        assert "mimo-v2.5-flash" in MODEL_PROFILES
        assert "mimo-v2.5-reasoning" in MODEL_PROFILES
