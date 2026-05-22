"""
Example: Development workflow with code review

Demonstrates the plan → code → review → revise cycle
using the DevWorkflow template.
"""

import asyncio
import os
from nexusflow import Orchestrator, PlannerAgent, CoderAgent, ReviewerAgent
from nexusflow.workflows import DevWorkflow


async def main():
    # Create orchestrator
    orch = Orchestrator(budget_usd=2.00)

    # Register agents for dev workflow
    orch.register_agent("planner", PlannerAgent())
    orch.register_agent("coder", CoderAgent())
    orch.register_agent("reviewer", ReviewerAgent())

    # Create development workflow with revision limit
    workflow = DevWorkflow(orch, max_revisions=2)

    # Run the workflow
    print("Starting development workflow...")
    print()

    result = await workflow.run(
        "Build a REST API with:\n"
        "- JWT authentication\n"
        "- Rate limiting (sliding window)\n"
        "- SQLite storage with migrations\n"
        "- Health check endpoint\n"
        "- OpenAPI documentation"
    )

    # Summary
    print()
    print("=" * 60)
    print("Development Workflow Complete")
    print("=" * 60)
    print(f"Status: {'✓ SUCCESS' if result.success else '✗ FAILED'}")
    print(f"Tasks completed: {sum(1 for t in result.tasks if t.status == 'completed')}/{len(result.tasks)}")
    print(f"Total tokens: {result.total_tokens:,}")
    print(f"Total cost: ${result.total_cost_usd:.4f}")
    print(f"Duration: {result.duration_s}s")

    # Print final code output
    print()
    print("=" * 60)
    print("Generated Output")
    print("=" * 60)
    for task in result.tasks:
        if task.agent_id == "coder" and task.status == "completed":
            print(f"\n--- Task: {task.description[:80]}... ---")
            print(task.result[:500] + "..." if len(task.result or "") > 500 else task.result)


if __name__ == "__main__":
    asyncio.run(main())
