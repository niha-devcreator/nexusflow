"""Tests for the orchestrator."""

import pytest
import asyncio
from nexusflow.core.orchestrator import Orchestrator, Task, WorkflowResult
from nexusflow.agents.base import BaseAgent, AgentConfig


class MockAgent(BaseAgent):
    """Mock agent for testing."""

    def __init__(self, response: str = "Mock response"):
        super().__init__(AgentConfig(name="mock", context_window=1000))
        self._response = response

    async def execute(self, messages, model, metadata=None):
        return {
            "content": self._response,
            "input_tokens": 100,
            "output_tokens": 50,
            "cost_usd": 0.001,
        }


class TestOrchestrator:
    def setup_method(self):
        self.orch = Orchestrator(budget_usd=1.0)

    def test_register_agent(self):
        agent = MockAgent()
        self.orch.register_agent("test", agent)
        assert "test" in self.orch._agents

    def test_get_agent(self):
        agent = MockAgent()
        self.orch.register_agent("test", agent)
        retrieved = self.orch.get_agent("test")
        assert retrieved is agent

    def test_get_agent_not_found(self):
        with pytest.raises(KeyError):
            self.orch.get_agent("nonexistent")

    def test_create_task(self):
        task = self.orch.create_task("Do something", agent_id="test")
        assert isinstance(task, Task)
        assert task.description == "Do something"
        assert task.status == "pending"

    def test_create_task_auto_select(self):
        self.orch.register_agent("coder", MockAgent())
        task = self.orch.create_task("Implement a function")
        assert task.agent_id == "coder"

    @pytest.mark.asyncio
    async def test_execute_task(self):
        self.orch.register_agent("test", MockAgent("Done!"))
        task = self.orch.create_task("Test task", agent_id="test")
        result = await self.orch.execute_task(task)

        assert result.status == "completed"
        assert result.result == "Done!"
        assert result.completed_at is not None

    @pytest.mark.asyncio
    async def test_execute_task_budget_exceeded(self):
        self.orch.register_agent("test", MockAgent())
        self.orch.tracker.record("a", "m", "p", 100, 50, 2.0)  # Exceed budget

        task = self.orch.create_task("Test", agent_id="test")
        result = await self.orch.execute_task(task)

        assert result.status == "failed"
        assert "Budget" in result.result

    @pytest.mark.asyncio
    async def test_execute_task_missing_agent(self):
        task = self.orch.create_task("Test", agent_id="nonexistent")
        result = await self.orch.execute_task(task)

        assert result.status == "failed"
        assert "not registered" in result.result

    def test_add_hook(self):
        called = []
        self.orch.add_hook("post_task", lambda t: called.append(t.id))

        task = self.orch.create_task("Test", agent_id="test")
        # Hooks are called during execute_task, not here
        assert len(called) == 0

    def test_get_status(self):
        self.orch.register_agent("test", MockAgent())
        status = self.orch.get_status()

        assert "agents" in status
        assert "test" in status["agents"]
        assert status["tasks_total"] == 0
        assert status["budget_remaining_usd"] == 1.0


class TestTask:
    def test_task_defaults(self):
        task = Task()
        assert task.id is not None
        assert task.status == "pending"
        assert task.result is None

    def test_task_with_description(self):
        task = Task(description="Build a REST API")
        assert task.description == "Build a REST API"
