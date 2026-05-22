"""
Core orchestrator — the brain of NexusFlow.

Coordinates multiple agents, manages workflows, handles task decomposition,
and ensures proper token budget allocation.
"""

from __future__ import annotations

import time
import uuid
import logging
import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from nexusflow.core.router import ModelRouter, ModelProfile
from nexusflow.core.context import ContextManager
from nexusflow.core.token_tracker import TokenTracker

logger = logging.getLogger(__name__)


@dataclass
class Task:
    """A unit of work to be executed by an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    description: str = ""
    agent_id: Optional[str] = None
    model: Optional[str] = None
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[str] = None
    parent_id: Optional[str] = None
    dependencies: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None


@dataclass
class WorkflowResult:
    """Result of a complete workflow execution."""
    workflow_id: str
    tasks: list[Task]
    total_tokens: int
    total_cost_usd: float
    duration_s: float
    agent_reports: dict[str, dict[str, Any]]
    success: bool


class Orchestrator:
    """Multi-agent workflow orchestrator.

    Manages:
    - Agent registration and lifecycle
    - Task decomposition and routing
    - Parallel and sequential execution
    - Token budget enforcement
    - Cross-agent context sharing

    Usage:
        orch = Orchestrator()
        orch.register_agent("planner", PlannerAgent())
        orch.register_agent("coder", CoderAgent())
        result = await orch.run("Build a REST API with auth and rate limiting")
    """

    def __init__(
        self,
        router: Optional[ModelRouter] = None,
        context_manager: Optional[ContextManager] = None,
        token_tracker: Optional[TokenTracker] = None,
        budget_usd: float = 1.0,
        max_parallel: int = 3,
    ):
        self.router = router or ModelRouter()
        self.context = context_manager or ContextManager()
        self.tracker = token_tracker or TokenTracker(budget_limit_usd=budget_usd)
        self.budget_usd = budget_usd
        self.max_parallel = max_parallel

        self._agents: dict[str, Any] = {}
        self._tasks: dict[str, Task] = {}
        self._workflows: dict[str, list[str]] = {}
        self._hooks: dict[str, list[Callable]] = {
            "pre_task": [],
            "post_task": [],
            "pre_workflow": [],
            "post_workflow": [],
        }

    def register_agent(self, agent_id: str, agent: Any) -> None:
        """Register an agent with the orchestrator."""
        self._agents[agent_id] = agent
        self.context.create_window(
            agent_id=agent_id,
            max_tokens=getattr(agent, "context_window", 128_000),
            system_prompt=getattr(agent, "system_prompt", ""),
        )
        logger.info(f"Registered agent: {agent_id} ({agent.__class__.__name__})")

    def get_agent(self, agent_id: str) -> Any:
        """Get a registered agent."""
        if agent_id not in self._agents:
            raise KeyError(f"Agent not found: {agent_id}")
        return self._agents[agent_id]

    def add_hook(self, event: str, callback: Callable) -> None:
        """Add a lifecycle hook (pre_task, post_task, pre_workflow, post_workflow)."""
        if event in self._hooks:
            self._hooks[event].append(callback)

    def create_task(
        self,
        description: str,
        agent_id: Optional[str] = None,
        model: Optional[str] = None,
        parent_id: Optional[str] = None,
        dependencies: Optional[list[str]] = None,
    ) -> Task:
        """Create a task. If no agent specified, auto-route based on description."""
        if not agent_id:
            agent_id = self._auto_select_agent(description)

        task = Task(
            description=description,
            agent_id=agent_id,
            model=model,
            parent_id=parent_id,
            dependencies=dependencies or [],
        )
        self._tasks[task.id] = task
        return task

    async def execute_task(self, task: Task) -> Task:
        """Execute a single task with the assigned agent."""
        # Check budget
        if self.tracker.total_cost >= self.budget_usd:
            task.status = "failed"
            task.result = "Budget exceeded"
            return task

        # Wait for dependencies
        for dep_id in task.dependencies:
            if dep_id in self._tasks and self._tasks[dep_id].status != "completed":
                task.status = "failed"
                task.result = f"Dependency {dep_id} not completed"
                return task

        agent = self._agents.get(task.agent_id)
        if not agent:
            task.status = "failed"
            task.result = f"Agent {task.agent_id} not registered"
            return task

        task.status = "running"

        # Run pre-task hooks
        for hook in self._hooks["pre_task"]:
            hook(task)

        try:
            # Route to optimal model
            model_profile, route_meta = self.router.route(
                task.description,
                context_tokens=self.context.get_token_usage(task.agent_id).get("current_tokens", 0),
            )

            # Add task to agent context
            self.context.add_message(task.agent_id, "user", task.description)

            # Execute agent
            context_messages = self.context.get_context(task.agent_id)
            result = await agent.execute(
                messages=context_messages,
                model=model_profile.model_id,
                metadata={"task_id": task.id, **route_meta},
            )

            # Record token usage
            self.tracker.record(
                agent_id=task.agent_id,
                model=model_profile.model_id,
                provider=model_profile.provider,
                input_tokens=result.get("input_tokens", 0),
                output_tokens=result.get("output_tokens", 0),
                cost_usd=result.get("cost_usd", 0),
                task_id=task.id,
                workflow_id=task.metadata.get("workflow_id"),
            )

            # Add result to context
            self.context.add_message(task.agent_id, "assistant", result["content"])

            task.result = result["content"]
            task.status = "completed"
            task.completed_at = time.time()

        except Exception as e:
            task.status = "failed"
            task.result = str(e)
            logger.error(f"Task {task.id} failed: {e}")

        # Run post-task hooks
        for hook in self._hooks["post_task"]:
            hook(task)

        return task

    async def run(
        self,
        objective: str,
        max_steps: int = 10,
        decompose: bool = True,
    ) -> WorkflowResult:
        """Run a complete workflow from an objective.

        1. If decompose=True, uses the planner agent to break down the objective
        2. Creates tasks from the plan
        3. Executes tasks respecting dependencies
        4. Aggregates results
        """
        workflow_id = str(uuid.uuid4())[:8]
        start_time = time.time()

        # Pre-workflow hooks
        for hook in self._hooks["pre_workflow"]:
            hook({"workflow_id": workflow_id, "objective": objective})

        tasks = []

        if decompose and "planner" in self._agents:
            # Use planner to decompose objective
            plan_task = self.create_task(
                description=f"Break down this objective into {max_steps} or fewer concrete tasks:\n\n{objective}",
                agent_id="planner",
            )
            plan_task.metadata["workflow_id"] = workflow_id
            plan_task = await self.execute_task(plan_task)
            tasks.append(plan_task)

            if plan_task.status == "completed":
                # Parse subtasks from plan
                subtask_descriptions = self._parse_plan(plan_task.result)
                for desc in subtask_descriptions[:max_steps]:
                    subtask = self.create_task(description=desc)
                    subtask.metadata["workflow_id"] = workflow_id
                    subtask.parent_id = plan_task.id
                    tasks.append(subtask)

        if not tasks or tasks[0].status != "completed":
            # Fallback: single task execution
            main_task = self.create_task(description=objective)
            main_task.metadata["workflow_id"] = workflow_id
            tasks = [main_task]

        # Execute remaining tasks
        for task in tasks:
            if task.status == "pending":
                task = await self.execute_task(task)

        duration = time.time() - start_time

        result = WorkflowResult(
            workflow_id=workflow_id,
            tasks=tasks,
            total_tokens=self.tracker.total_tokens,
            total_cost_usd=self.tracker.total_cost,
            duration_s=round(duration, 2),
            agent_reports=self.tracker.get_by_agent(),
            success=all(t.status == "completed" for t in tasks),
        )

        # Post-workflow hooks
        for hook in self._hooks["post_workflow"]:
            hook(result)

        return result

    def _auto_select_agent(self, description: str) -> str:
        """Auto-select the best agent for a task description."""
        desc_lower = description.lower()

        if any(kw in desc_lower for kw in ["code", "implement", "function", "class", "bug"]):
            if "coder" in self._agents:
                return "coder"
        elif any(kw in desc_lower for kw in ["review", "audit", "check", "quality"]):
            if "reviewer" in self._agents:
                return "reviewer"
        elif any(kw in desc_lower for kw in ["research", "find", "search", "analyze"]):
            if "researcher" in self._agents:
                return "researcher"

        # Default to first available agent
        return list(self._agents.keys())[0] if self._agents else "default"

    def _parse_plan(self, plan_text: Optional[str]) -> list[str]:
        """Extract subtask descriptions from a planner's output."""
        if not plan_text:
            return []

        tasks = []
        for line in plan_text.split("\n"):
            line = line.strip()
            # Match numbered tasks: "1. Do X" or "- Do X"
            if line and (line[0].isdigit() or line.startswith("-") or line.startswith("*")):
                # Clean up prefix
                cleaned = line.lstrip("0123456789.-*) ").strip()
                if cleaned:
                    tasks.append(cleaned)
        return tasks

    def get_status(self) -> dict[str, Any]:
        """Get current orchestrator status."""
        return {
            "agents": list(self._agents.keys()),
            "tasks_total": len(self._tasks),
            "tasks_pending": sum(1 for t in self._tasks.values() if t.status == "pending"),
            "tasks_running": sum(1 for t in self._tasks.values() if t.status == "running"),
            "tasks_completed": sum(1 for t in self._tasks.values() if t.status == "completed"),
            "tasks_failed": sum(1 for t in self._tasks.values() if t.status == "failed"),
            "total_tokens": self.tracker.total_tokens,
            "total_cost_usd": self.tracker.total_cost,
            "budget_remaining_usd": self.budget_usd - self.tracker.total_cost,
        }
