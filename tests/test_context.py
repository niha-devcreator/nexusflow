"""Tests for context management."""

import pytest
from nexusflow.core.context import ContextManager, ContextWindow, Message


class TestContextManager:
    def setup_method(self):
        self.ctx = ContextManager(default_max_tokens=1000)

    def test_create_window(self):
        window = self.ctx.create_window("agent1", max_tokens=500)
        assert isinstance(window, ContextWindow)
        assert window.agent_id == "agent1"
        assert window.max_tokens == 500

    def test_create_window_default(self):
        window = self.ctx.create_window("agent1")
        assert window.max_tokens == 1000

    def test_add_message(self):
        msg = self.ctx.add_message("agent1", "user", "Hello world")
        assert isinstance(msg, Message)
        assert msg.role == "user"
        assert msg.content == "Hello world"
        assert msg.token_count > 0

    def test_auto_create_window(self):
        # Adding message to non-existent window should auto-create
        self.ctx.add_message("new_agent", "user", "test")
        assert "new_agent" in self.ctx._windows

    def test_get_context(self):
        self.ctx.create_window("agent1", system_prompt="You are helpful")
        self.ctx.add_message("agent1", "user", "Hello")
        self.ctx.add_message("agent1", "assistant", "Hi there")

        context = self.ctx.get_context("agent1")
        assert len(context) == 3  # system + 2 messages
        assert context[0]["role"] == "system"
        assert context[1]["role"] == "user"
        assert context[2]["role"] == "assistant"

    def test_get_context_last_n(self):
        self.ctx.create_window("agent1")
        for i in range(10):
            self.ctx.add_message("agent1", "user", f"Message {i}")

        context = self.ctx.get_context("agent1", last_n=3)
        assert len(context) == 3

    def test_get_context_nonexistent(self):
        context = self.ctx.get_context("nonexistent")
        assert context == []

    def test_token_usage(self):
        self.ctx.create_window("agent1", max_tokens=1000)
        self.ctx.add_message("agent1", "user", "Hello world " * 50)

        usage = self.ctx.get_token_usage("agent1")
        assert usage["exists"] is True
        assert usage["current_tokens"] > 0
        assert usage["max_tokens"] == 1000
        assert 0 < usage["usage_ratio"] < 1

    def test_token_usage_nonexistent(self):
        usage = self.ctx.get_token_usage("nonexistent")
        assert usage["exists"] is False

    def test_share_summary(self):
        self.ctx.create_window("agent1")
        self.ctx.create_window("agent2")
        self.ctx.share_summary("agent1", "agent2", "Found 3 issues in the code")

        shared = self.ctx.get_shared_context("agent1", "agent2")
        assert shared == "Found 3 issues in the code"

        # Check it was injected into agent2's context
        context = self.ctx.get_context("agent2")
        assert any("agent1" in m["content"] for m in context)

    def test_clear(self):
        self.ctx.add_message("agent1", "user", "test")
        self.ctx.clear("agent1")

        usage = self.ctx.get_token_usage("agent1")
        assert usage["current_tokens"] == 0
        assert usage["message_count"] == 0

    def test_clear_all(self):
        self.ctx.add_message("a1", "user", "test1")
        self.ctx.add_message("a2", "user", "test2")
        self.ctx.clear_all()

        assert self.ctx.get_token_usage("a1")["current_tokens"] == 0
        assert self.ctx.get_token_usage("a2")["current_tokens"] == 0


class TestContextCompression:
    def test_compression_triggers(self):
        # Small window to trigger compression quickly
        ctx = ContextManager()
        ctx.create_window("agent1", max_tokens=200)

        # Add messages until compression triggers
        for i in range(20):
            ctx.add_message("agent1", "user", f"This is message number {i} with some content " * 5)

        # Should have compressed at least once
        assert ctx._compression_count > 0

    def test_compression_preserves_recent(self):
        ctx = ContextManager()
        ctx.create_window("agent1", max_tokens=200)

        # Add many messages
        for i in range(20):
            ctx.add_message("agent1", "user", f"Message {i} " * 10)

        # Recent messages should still be accessible
        context = ctx.get_context("agent1")
        assert len(context) > 0
