"""Test configuration."""

import pytest


@pytest.fixture
def mock_agent():
    """Create a mock agent for testing."""
    from nexusflow.agents.base import BaseAgent, AgentConfig

    class MockAgent(BaseAgent):
        def __init__(self):
            super().__init__(AgentConfig(name="mock", context_window=1000))

        async def execute(self, messages, model, metadata=None):
            return {
                "content": "Mock response",
                "input_tokens": 100,
                "output_tokens": 50,
                "cost_usd": 0.001,
            }

    return MockAgent()


@pytest.fixture
def sample_messages():
    """Sample conversation messages."""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello, how are you?"},
        {"role": "assistant", "content": "I'm doing well, thanks!"},
    ]
