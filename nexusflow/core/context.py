"""
Context management for multi-agent conversations.

Handles context windowing, compression, and cross-agent context sharing.
Critical for token efficiency in long-running workflows.
"""

from __future__ import annotations

import logging
import hashlib
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """A single conversation message."""
    role: str          # "system", "user", "assistant", "tool"
    content: str
    agent_id: Optional[str] = None
    token_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ContextWindow:
    """A managed context window for an agent."""
    agent_id: str
    max_tokens: int
    messages: list[Message] = field(default_factory=list)
    system_prompt: str = ""
    current_tokens: int = 0
    compression_threshold: float = 0.85  # compress when 85% full


class ContextManager:
    """Manages context windows across multiple agents.

    Features:
    - Per-agent context windows with configurable limits
    - Automatic context compression when approaching limits
    - Cross-agent context sharing via summaries
    - Sliding window with importance-based retention
    """

    def __init__(self, default_max_tokens: int = 128_000):
        self.default_max_tokens = default_max_tokens
        self._windows: dict[str, ContextWindow] = {}
        self._shared_summaries: dict[str, str] = {}
        self._compression_count: int = 0

    def create_window(
        self,
        agent_id: str,
        max_tokens: Optional[int] = None,
        system_prompt: str = "",
    ) -> ContextWindow:
        """Create a context window for an agent."""
        window = ContextWindow(
            agent_id=agent_id,
            max_tokens=max_tokens or self.default_max_tokens,
            system_prompt=system_prompt,
        )
        # Count system prompt tokens
        if system_prompt:
            window.current_tokens = self._estimate_tokens(system_prompt)
        self._windows[agent_id] = window
        return window

    def add_message(
        self,
        agent_id: str,
        role: str,
        content: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Message:
        """Add a message to an agent's context window."""
        if agent_id not in self._windows:
            self.create_window(agent_id)

        window = self._windows[agent_id]
        token_count = self._estimate_tokens(content)

        msg = Message(
            role=role,
            content=content,
            agent_id=agent_id,
            token_count=token_count,
            metadata=metadata or {},
        )

        window.messages.append(msg)
        window.current_tokens += token_count

        # Auto-compress if approaching limit
        usage_ratio = window.current_tokens / window.max_tokens
        if usage_ratio >= window.compression_threshold:
            self._compress_window(agent_id)

        return msg

    def get_context(self, agent_id: str, last_n: Optional[int] = None) -> list[dict[str, str]]:
        """Get context messages formatted for API call."""
        if agent_id not in self._windows:
            return []

        window = self._windows[agent_id]
        messages = []

        # System prompt
        if window.system_prompt:
            messages.append({"role": "system", "content": window.system_prompt})

        # Messages
        msgs = window.messages[-last_n:] if last_n else window.messages
        for msg in msgs:
            messages.append({"role": msg.role, "content": msg.content})

        return messages

    def get_token_usage(self, agent_id: str) -> dict[str, Any]:
        """Get token usage for an agent's context."""
        if agent_id not in self._windows:
            return {"agent_id": agent_id, "exists": False}

        window = self._windows[agent_id]
        return {
            "agent_id": agent_id,
            "current_tokens": window.current_tokens,
            "max_tokens": window.max_tokens,
            "usage_ratio": round(window.current_tokens / window.max_tokens, 4),
            "message_count": len(window.messages),
            "compression_count": self._compression_count,
        }

    def share_summary(self, from_agent: str, to_agent: str, summary: str) -> None:
        """Share a compressed summary from one agent to another."""
        key = f"{from_agent}->{to_agent}"
        self._shared_summaries[key] = summary

        # Inject into target agent's context
        if to_agent in self._windows:
            self.add_message(
                to_agent,
                role="system",
                content=f"[Context from {from_agent}]: {summary}",
                metadata={"type": "shared_context", "from_agent": from_agent},
            )

    def get_shared_context(self, from_agent: str, to_agent: str) -> Optional[str]:
        """Get shared context between agents."""
        return self._shared_summaries.get(f"{from_agent}->{to_agent}")

    def _compress_window(self, agent_id: str) -> None:
        """Compress a context window by summarizing older messages.

        Strategy:
        1. Keep the most recent 30% of messages intact
        2. Summarize the older 70% into a condensed block
        3. Replace older messages with the summary
        """
        window = self._windows[agent_id]
        if len(window.messages) < 4:
            return

        split_idx = int(len(window.messages) * 0.3)
        old_messages = window.messages[:split_idx]
        recent_messages = window.messages[split_idx:]

        # Build summary of old messages
        summary_parts = []
        for msg in old_messages:
            # Keep key information, truncate verbose content
            content = msg.content
            if len(content) > 200:
                content = content[:200] + "..."
            summary_parts.append(f"[{msg.role}] {content}")

        summary = "\n".join(summary_parts)
        summary_msg = Message(
            role="system",
            content=f"[Compressed context ({len(old_messages)} messages)]\n{summary}",
            agent_id=agent_id,
            token_count=self._estimate_tokens(summary),
            metadata={"type": "compressed_context", "original_count": len(old_messages)},
        )

        window.messages = [summary_msg] + recent_messages
        window.current_tokens = sum(m.token_count for m in window.messages)
        self._compression_count += 1

        logger.info(
            f"Compressed context for {agent_id}: "
            f"{len(old_messages)} messages -> summary, "
            f"tokens: {window.current_tokens}/{window.max_tokens}"
        )

    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation (4 chars ≈ 1 token)."""
        return len(text) // 4

    def clear(self, agent_id: str) -> None:
        """Clear an agent's context window."""
        if agent_id in self._windows:
            self._windows[agent_id].messages = []
            self._windows[agent_id].current_tokens = 0

    def clear_all(self) -> None:
        """Clear all context windows."""
        for agent_id in list(self._windows.keys()):
            self.clear(agent_id)
