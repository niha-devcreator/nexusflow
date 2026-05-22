# NexusFlow

**AI Multi-Agent Orchestration Engine**

Coordinate multiple AI models, track token usage, and build complex multi-step workflows with automatic routing and budget management.

## Overview

NexusFlow is a production-grade framework for orchestrating multiple AI agents. It routes tasks to the optimal model based on complexity, manages conversation context across agents, and tracks token usage for cost optimization.

**Key features:**
- **Multi-model routing** — automatically selects the best model for each task (MiMo, Claude, GPT-4o)
- **Agent specialization** — planner, coder, reviewer, researcher agents with role-specific prompts
- **Context management** — automatic compression, cross-agent context sharing
- **Token tracking** — real-time usage monitoring with budget alerts
- **Pre-built workflows** — development (plan→code→review) and research workflows
- **Provider flexibility** — supports Xiaomi MiMo, Anthropic, OpenAI, OpenRouter

## Quick Start

```bash
pip install nexusflow
```

```python
import asyncio
from nexusflow import Orchestrator, PlannerAgent, CoderAgent, ReviewerAgent

async def main():
    # Create orchestrator with token budget
    orch = Orchestrator(budget_usd=0.50)

    # Register agents
    orch.register_agent("planner", PlannerAgent())
    orch.register_agent("coder", CoderAgent())
    orch.register_agent("reviewer", ReviewerAgent())

    # Run a multi-agent workflow
    result = await orch.run(
        "Build a REST API with JWT auth, rate limiting, and SQLite storage",
        max_steps=6,
    )

    print(f"Workflow {'succeeded' if result.success else 'failed'}")
    print(f"Tokens used: {result.total_tokens:,}")
    print(f"Cost: ${result.total_cost_usd:.4f}")
    print(f"Duration: {result.duration_s}s")

asyncio.run(main())
```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Orchestrator                      │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┐  │
│  │  Router   │  │ Context  │  │  Token Tracker    │  │
│  │          │  │ Manager  │  │  (per-agent/      │  │
│  │ Complexity│  │          │  │   per-model/      │  │
│  │ Scoring  │  │ Windowing│  │   per-workflow)   │  │
│  └────┬─────┘  └────┬─────┘  └────────┬──────────┘  │
│       │              │                 │             │
│  ┌────▼──────────────▼─────────────────▼──────────┐  │
│  │              Agent Pool                        │  │
│  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌──────────┐│  │
│  │  │Planner │ │ Coder  │ │Reviewer│ │Researcher││  │
│  │  │Agent   │ │Agent   │ │Agent   │ │Agent     ││  │
│  │  └───┬────┘ └───┬────┘ └───┬────┘ └────┬─────┘│  │
│  └──────┼──────────┼──────────┼───────────┼──────┘  │
│         └──────────┼──────────┘           │         │
│                    ▼                      ▼         │
│           ┌───────────────┐     ┌───────────────┐   │
│           │ Model Client  │     │  Workflows    │   │
│           │ (MiMo/GPT/    │     │ (Dev/Research)│   │
│           │  Claude)      │     │               │   │
│           └───────────────┘     └───────────────┘   │
└─────────────────────────────────────────────────────┘
```

## Model Routing

The router classifies tasks by complexity and selects the optimal model:

| Complexity | Example Tasks | Default Model | Fallback |
|-----------|---------------|---------------|----------|
| Simple | Translation, formatting | MiMo V2.5 Flash | GPT-4o |
| Medium | Summarization, code completion | MiMo V2.5 Pro | Claude Sonnet |
| Complex | Architecture, multi-step | MiMo V2.5 Pro | Claude Sonnet |
| Reasoning | Deep analysis, debugging | MiMo V2.5 Reasoning | Claude Sonnet |

```python
from nexusflow import ModelRouter, TaskComplexity

router = ModelRouter(preferred_provider="xiaomi")

# Auto-route based on task description
profile, meta = router.route(
    "Debug a race condition in a concurrent WebSocket handler",
    context_tokens=15000,
)

print(f"Selected: {profile.name} ({profile.provider})")
print(f"Complexity: {meta['complexity']}")
print(f"Estimated cost: ${meta['estimated_cost_usd']:.6f}")
```

## Token Tracking

Real-time monitoring with budget enforcement:

```python
from nexusflow import TokenTracker

tracker = TokenTracker(
    budget_limit_usd=5.00,
    alert_threshold=0.8,  # Alert at 80% usage
    persist_path="logs/tokens.jsonl",
)

# Get usage report
report = tracker.get_report()
print(f"Total tokens: {report['totals']['total_tokens']:,}")
print(f"Total cost: ${report['totals']['total_cost_usd']:.4f}")

# Breakdown by agent
for agent, stats in report['by_agent'].items():
    print(f"  {agent}: {stats['total_tokens']:,} tokens (${stats['cost_usd']:.4f})")

# Breakdown by model
for model, stats in report['by_model'].items():
    print(f"  {model}: {stats['calls']} calls, {stats['total_tokens']:,} tokens")
```

## Workflows

### Development Workflow

Plan → Code → Review → Revise cycle with automatic quality gates:

```python
from nexusflow import Orchestrator, PlannerAgent, CoderAgent, ReviewerAgent
from nexusflow.workflows import DevWorkflow

orch = Orchestrator(budget_usd=2.0)
orch.register_agent("planner", PlannerAgent())
orch.register_agent("coder", CoderAgent())
orch.register_agent("reviewer", ReviewerAgent())

workflow = DevWorkflow(orch, max_revisions=2)
result = await workflow.run("Build a rate-limited API gateway with circuit breaker pattern")
```

### Research Workflow

Multi-angle research with synthesis:

```python
from nexusflow.workflows import ResearchWorkflow

workflow = ResearchWorkflow(orch)
result = await workflow.run(
    "Compare LLM orchestration frameworks: LangChain vs CrewAI vs AutoGen",
    depth="comprehensive",  # quick | standard | comprehensive
)
```

## Context Management

Automatic context window management with compression:

```python
from nexusflow import ContextManager

ctx = ContextManager(default_max_tokens=128_000)

# Per-agent context windows
ctx.create_window("coder", max_tokens=64_000, system_prompt="You are a Python expert...")
ctx.add_message("coder", "user", "Implement a WebSocket server with auth")

# Cross-agent context sharing
ctx.share_summary("planner", "coder", "Task decomposed into 3 steps: setup, auth, socket handler")

# Automatic compression when approaching limits
usage = ctx.get_token_usage("coder")
print(f"Context usage: {usage['usage_ratio']*100:.1f}%")
```

## Configuration

### Environment Variables

```bash
# Provider API keys
MIMO_API_KEY=your_mimo_key
ANTHROPIC_API_KEY=your_anthropic_key
OPENAI_API_KEY=your_openai_key
OPENROUTER_API_KEY=your_openrouter_key
```

### Custom Model Profiles

```python
from nexusflow import ModelRouter, ModelProfile, TaskComplexity

custom_profiles = {
    "my-model": ModelProfile(
        name="Custom Model",
        provider="custom",
        model_id="custom-v1",
        context_window=32_000,
        cost_per_1k_input=0.001,
        cost_per_1k_output=0.003,
        avg_latency_ms=500,
        strengths=["code", "analysis"],
        max_complexity=TaskComplexity.COMPLEX,
    ),
}

router = ModelRouter(profiles=custom_profiles)
```

## Integration with MiMo API

NexusFlow is designed to work seamlessly with Xiaomi MiMo's OpenAI-compatible API:

```python
import os
from nexusflow import Orchestrator

os.environ["MIMO_API_KEY"] = "your_key"

orch = Orchestrator(
    budget_usd=1.0,
    preferred_provider="xiaomi",  # Prefer MiMo models
)
```

MiMo models are pre-configured in the router:
- **mimo-v2.5-pro** — General purpose, good balance of speed and quality
- **mimo-v2.5-flash** — Fast and cheap for simple tasks
- **mimo-v2.5-reasoning** — Deep reasoning for complex problems

## Typical Token Usage

NexusFlow is designed for heavy AI workflows. Expected token consumption:

| Workflow Type | Typical Tokens | Typical Cost |
|--------------|---------------|--------------|
| Single task | 5k-20k | $0.01-0.05 |
| Dev workflow (simple) | 50k-100k | $0.10-0.30 |
| Dev workflow (complex) | 100k-300k | $0.30-1.00 |
| Research (comprehensive) | 200k-500k | $0.50-2.00 |

## Development

```bash
# Clone
git clone https://github.com/niha-devcreator/nexusflow.git
cd nexusflow

# Install
pip install -e ".[dev]"

# Test
pytest

# Lint
ruff check .
```

## Demo

🎥 [Watch Demo Video](demo/nexusflow_demo.mp4)

```bash
# Regenerate demo video
python generate_demo.py
```

## License

MIT — see [LICENSE](LICENSE)

## Links

- [Xiaomi MiMo](https://mimo.xiaomi.com/)
- [MiMo API Platform](https://platform.xiaomimimo.com)
- [MiMo API Docs](https://platform.xiaomimimo.com/#/docs/welcome)
