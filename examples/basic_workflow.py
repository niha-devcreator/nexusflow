"""
Example: Basic multi-agent workflow

Demonstrates how to set up NexusFlow with multiple agents
and run a development workflow with token tracking.
"""

import asyncio
import os
from nexusflow import (
    Orchestrator,
    PlannerAgent,
    CoderAgent,
    ReviewerAgent,
    ResearcherAgent,
    TokenTracker,
)


async def main():
    # Set up API key (MiMo or any provider)
    # os.environ["MIMO_API_KEY"] = "your_key_here"

    # Initialize token tracker with budget
    tracker = TokenTracker(
        budget_limit_usd=1.00,
        persist_path="logs/tokens.jsonl",
    )

    # Create orchestrator
    orch = Orchestrator(
        budget_usd=1.00,
        token_tracker=tracker,
        max_parallel=3,
    )

    # Register agents
    orch.register_agent("planner", PlannerAgent())
    orch.register_agent("coder", CoderAgent())
    orch.register_agent("reviewer", ReviewerAgent())
    orch.register_agent("researcher", ResearcherAgent())

    # Add lifecycle hooks
    def on_task_complete(task):
        print(f"  ✓ Task {task.id}: {task.status} ({task.agent_id})")

    orch.add_hook("post_task", on_task_complete)

    # Run a workflow
    print("=" * 60)
    print("NexusFlow — Multi-Agent Workflow")
    print("=" * 60)
    print()

    result = await orch.run(
        objective=(
            "Build a Python CLI tool that monitors disk usage "
            "and sends alerts when partitions exceed 80% capacity. "
            "Include unit tests and a README."
        ),
        max_steps=5,
    )

    # Print results
    print()
    print("=" * 60)
    print("Workflow Results")
    print("=" * 60)
    print(f"Status: {'SUCCESS' if result.success else 'FAILED'}")
    print(f"Duration: {result.duration_s}s")
    print(f"Total tokens: {result.total_tokens:,}")
    print(f"Total cost: ${result.total_cost_usd:.4f}")
    print()

    # Agent breakdown
    print("Agent Breakdown:")
    for agent_id, stats in result.agent_reports.items():
        print(f"  {agent_id}:")
        print(f"    Calls: {stats['calls']}")
        print(f"    Tokens: {stats['total_tokens']:,}")
        print(f"    Cost: ${stats['cost_usd']:.4f}")
        print(f"    Models: {', '.join(stats['models_used'])}")

    # Token report
    print()
    print("Token Report:")
    report = tracker.get_report()
    print(f"  By model:")
    for model, stats in report["by_model"].items():
        print(f"    {model}: {stats['calls']} calls, {stats['total_tokens']:,} tokens")


if __name__ == "__main__":
    asyncio.run(main())
