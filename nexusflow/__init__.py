"""
NexusFlow — AI Multi-Agent Orchestration Engine

A production-grade framework for orchestrating multiple AI agents,
routing tasks intelligently, managing conversation context, and
tracking token usage across complex multi-model workflows.

Supports: Xiaomi MiMo, OpenAI, Anthropic, OpenRouter, and custom providers.
"""

__version__ = "0.3.1"
__author__ = "NexusFlow Contributors"

from nexusflow.core.orchestrator import Orchestrator
from nexusflow.core.router import ModelRouter
from nexusflow.core.context import ContextManager
from nexusflow.core.token_tracker import TokenTracker
from nexusflow.agents.base import BaseAgent
from nexusflow.agents.planner import PlannerAgent
from nexusflow.agents.coder import CoderAgent
from nexusflow.agents.reviewer import ReviewerAgent
from nexusflow.agents.researcher import ResearcherAgent

__all__ = [
    "Orchestrator",
    "ModelRouter",
    "ContextManager",
    "TokenTracker",
    "BaseAgent",
    "PlannerAgent",
    "CoderAgent",
    "ReviewerAgent",
    "ResearcherAgent",
]
