"""
Example: Multi-model routing and token analysis

Demonstrates how the model router selects optimal models
and how to analyze token usage patterns.
"""

from nexusflow import ModelRouter, TaskComplexity
from nexusflow.core.router import MODEL_PROFILES


def main():
    router = ModelRouter(
        budget_per_task_usd=0.05,
        preferred_provider="xiaomi",
    )

    # Test tasks of varying complexity
    tasks = [
        ("Translate this text to Chinese", 0),
        ("Summarize the API documentation", 5000),
        ("Implement a REST API with authentication and rate limiting", 15000),
        ("Debug a race condition in concurrent WebSocket handler and design a fix", 30000),
        ("Architect a distributed task queue with fault tolerance and exactly-once delivery", 50000),
    ]

    print("=" * 70)
    print("Model Routing Analysis")
    print("=" * 70)
    print()

    for desc, ctx_tokens in tasks:
        profile, meta = router.route(desc, context_tokens=ctx_tokens)
        print(f"Task: {desc[:60]}...")
        print(f"  Complexity: {meta['complexity']}")
        print(f"  Model: {profile.name} ({profile.provider})")
        print(f"  Est. cost: ${meta['estimated_cost_usd']:.6f}")
        print(f"  Candidates evaluated: {meta['candidates_evaluated']}")
        print()

    # Model capability overview
    print("=" * 70)
    print("Available Models")
    print("=" * 70)
    print()

    for name, profile in MODEL_PROFILES.items():
        print(f"{profile.name}:")
        print(f"  Provider: {profile.provider}")
        print(f"  Context: {profile.context_window:,} tokens")
        print(f"  Cost: ${profile.cost_per_1k_input:.4f} / ${profile.cost_per_1k_output:.4f} per 1k")
        print(f"  Latency: ~{profile.avg_latency_ms}ms")
        print(f"  Strengths: {', '.join(profile.strengths)}")
        print(f"  Max complexity: {profile.max_complexity.value}")
        print()

    # Token budget estimation
    print("=" * 70)
    print("Budget Estimation (MiMo V2.5 Pro, $1.00 budget)")
    print("=" * 70)
    print()

    budget = router.estimate_tokens_for_cost("mimo-v2.5-pro", 1.00)
    print(f"  Max input tokens: {budget['max_input_tokens']:,}")
    print(f"  Max output tokens: {budget['max_output_tokens']:,}")
    print(f"  Total tokens: {budget['total_tokens']:,}")
    print(f"  Budget: ${budget['budget_usd']:.2f}")


if __name__ == "__main__":
    main()
