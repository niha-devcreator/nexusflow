"""Research workflow — gather, analyze, synthesize."""

from __future__ import annotations

from typing import Any, Optional

from nexusflow.core.orchestrator import Orchestrator, WorkflowResult


class ResearchWorkflow:
    """Multi-phase research workflow.

    Phases:
    1. Research — gather information from multiple angles
    2. Analysis — deep analysis of findings
    3. Synthesis — compile actionable report

    Heavy token consumer: processes large contexts across
    multiple analysis passes. Typical usage: 100k-500k tokens.
    """

    def __init__(self, orchestrator: Orchestrator):
        self.orchestrator = orchestrator

    async def run(self, topic: str, depth: str = "comprehensive") -> WorkflowResult:
        """Execute the research workflow."""

        max_steps = {
            "quick": 3,
            "standard": 5,
            "comprehensive": 8,
        }.get(depth, 5)

        # Phase 1: Multi-angle research
        research_objective = (
            f"Conduct {depth} research on: {topic}\n\n"
            f"Cover these angles:\n"
            f"1. Current state and key players\n"
            f"2. Technical architecture and approaches\n"
            f"3. Strengths and weaknesses comparison\n"
            f"4. Recent developments and trends\n"
            f"5. Future outlook and recommendations\n\n"
            f"Provide detailed findings for each angle."
        )

        result = await self.orchestrator.run(
            objective=research_objective,
            decompose=True,
            max_steps=max_steps,
        )

        return result
