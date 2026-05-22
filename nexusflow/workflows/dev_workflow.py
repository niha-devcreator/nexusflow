"""Development workflow — plan → code → review cycle."""

from __future__ import annotations

from typing import Any, Optional

from nexusflow.core.orchestrator import Orchestrator, WorkflowResult


class DevWorkflow:
    """End-to-end development workflow.

    Phases:
    1. Planning — decompose the objective into tasks
    2. Coding — implement each task
    3. Review — code review and security audit
    4. Revision — fix issues found in review

    This workflow is a heavy token consumer by design:
    - Planning uses reasoning model for deep analysis
    - Coding generates complete implementations
    - Review processes full codebase context
    - Revision generates fixes

    Typical token usage: 50k-200k tokens per workflow run.
    """

    def __init__(self, orchestrator: Orchestrator, max_revisions: int = 2):
        self.orchestrator = orchestrator
        self.max_revisions = max_revisions

    async def run(self, objective: str) -> WorkflowResult:
        """Execute the full development workflow."""

        # Phase 1: Planning
        plan = await self.orchestrator.run(
            objective=objective,
            decompose=True,
            max_steps=8,
        )

        if not plan.success:
            return plan

        # Phase 2-4: For each planned task, code → review → revise
        completed_tasks = []
        for task in plan.tasks:
            if task.agent_id == "planner":
                completed_tasks.append(task)
                continue

            # Skip if already completed
            if task.status == "completed":
                completed_tasks.append(task)
                continue

            # Code
            task.agent_id = "coder"
            coded_task = await self.orchestrator.execute_task(task)

            if coded_task.status != "completed":
                completed_tasks.append(coded_task)
                continue

            # Review
            review_task = self.orchestrator.create_task(
                description=(
                    f"Review this code for quality, security, and correctness:\n\n"
                    f"{coded_task.result}"
                ),
                agent_id="reviewer",
            )

            review_result = await self.orchestrator.execute_task(review_task)

            # Revision loop
            revision_count = 0
            while (
                review_result.status == "completed"
                and review_result.result
                and any(
                    kw in review_result.result.lower()
                    for kw in ["critical", "high", "fix", "vulnerability", "bug"]
                )
                and revision_count < self.max_revisions
            ):
                revision_task = self.orchestrator.create_task(
                    description=(
                        f"Fix these issues found in code review:\n\n"
                        f"Review:\n{review_result.result}\n\n"
                        f"Original code:\n{coded_task.result}"
                    ),
                    agent_id="coder",
                )
                coded_task = await self.orchestrator.execute_task(revision_task)
                revision_count += 1

                # Re-review
                if revision_count < self.max_revisions:
                    review_task = self.orchestrator.create_task(
                        description=(
                            f"Re-review the fixed code:\n\n{coded_task.result}"
                        ),
                        agent_id="reviewer",
                    )
                    review_result = await self.orchestrator.execute_task(review_task)

            completed_tasks.append(coded_task)

        # Build final result
        return WorkflowResult(
            workflow_id=plan.workflow_id,
            tasks=completed_tasks,
            total_tokens=self.orchestrator.tracker.total_tokens,
            total_cost_usd=self.orchestrator.tracker.total_cost,
            duration_s=plan.duration_s,
            agent_reports=self.orchestrator.tracker.get_by_agent(),
            success=all(t.status == "completed" for t in completed_tasks),
        )
