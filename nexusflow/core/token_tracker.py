"""
Token usage tracking and analytics.

Tracks per-agent, per-model, and per-workflow token consumption.
Generates reports for cost optimization and budget management.
"""

from __future__ import annotations

import time
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Optional
from collections import defaultdict
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    """Single token usage record."""
    agent_id: str
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


class TokenTracker:
    """Tracks and aggregates token usage across the orchestration system.

    Usage:
        tracker = TokenTracker()
        tracker.record(
            agent_id="planner-1",
            model="mimo-v2.5-pro",
            provider="xiaomi",
            input_tokens=1500,
            output_tokens=800,
            cost_usd=0.0038,
        )
        report = tracker.get_report()
    """

    def __init__(
        self,
        budget_limit_usd: Optional[float] = None,
        alert_threshold: float = 0.8,
        persist_path: Optional[str] = None,
    ):
        self.budget_limit_usd = budget_limit_usd
        self.alert_threshold = alert_threshold
        self.persist_path = persist_path

        self._records: list[TokenUsage] = []
        self._by_agent: dict[str, list[TokenUsage]] = defaultdict(list)
        self._by_model: dict[str, list[TokenUsage]] = defaultdict(list)
        self._by_workflow: dict[str, list[TokenUsage]] = defaultdict(list)
        self._total_cost: float = 0.0
        self._total_tokens: int = 0
        self._alerts: list[dict[str, Any]] = []

    def record(
        self,
        agent_id: str,
        model: str,
        provider: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        task_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> TokenUsage:
        """Record a token usage event."""
        usage = TokenUsage(
            agent_id=agent_id,
            model=model,
            provider=provider,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost_usd=cost_usd,
            task_id=task_id,
            workflow_id=workflow_id,
            metadata=metadata or {},
        )

        self._records.append(usage)
        self._by_agent[agent_id].append(usage)
        self._by_model[model].append(usage)
        if workflow_id:
            self._by_workflow[workflow_id].append(usage)

        self._total_cost += cost_usd
        self._total_tokens += usage.total_tokens

        # Budget check
        if self.budget_limit_usd:
            ratio = self._total_cost / self.budget_limit_usd
            if ratio >= 1.0:
                alert = {
                    "level": "critical",
                    "message": f"Budget exceeded: ${self._total_cost:.4f} / ${self.budget_limit_usd:.4f}",
                    "timestamp": time.time(),
                }
                self._alerts.append(alert)
                logger.critical(alert["message"])
            elif ratio >= self.alert_threshold:
                alert = {
                    "level": "warning",
                    "message": f"Budget {ratio*100:.1f}% used: ${self._total_cost:.4f} / ${self.budget_limit_usd:.4f}",
                    "timestamp": time.time(),
                }
                self._alerts.append(alert)
                logger.warning(alert["message"])

        # Persist if configured
        if self.persist_path:
            self._append_persist(usage)

        return usage

    def get_totals(self) -> dict[str, Any]:
        """Get aggregate totals."""
        return {
            "total_records": len(self._records),
            "total_tokens": self._total_tokens,
            "total_cost_usd": round(self._total_cost, 6),
            "budget_limit_usd": self.budget_limit_usd,
            "budget_remaining_usd": (
                round(self.budget_limit_usd - self._total_cost, 6)
                if self.budget_limit_usd
                else None
            ),
            "alerts": len(self._alerts),
        }

    def get_by_agent(self) -> dict[str, dict[str, Any]]:
        """Token usage grouped by agent."""
        result = {}
        for agent_id, records in self._by_agent.items():
            total_in = sum(r.input_tokens for r in records)
            total_out = sum(r.output_tokens for r in records)
            total_cost = sum(r.cost_usd for r in records)
            result[agent_id] = {
                "calls": len(records),
                "input_tokens": total_in,
                "output_tokens": total_out,
                "total_tokens": total_in + total_out,
                "cost_usd": round(total_cost, 6),
                "models_used": list(set(r.model for r in records)),
            }
        return result

    def get_by_model(self) -> dict[str, dict[str, Any]]:
        """Token usage grouped by model."""
        result = {}
        for model, records in self._by_model.items():
            total_in = sum(r.input_tokens for r in records)
            total_out = sum(r.output_tokens for r in records)
            total_cost = sum(r.cost_usd for r in records)
            result[model] = {
                "calls": len(records),
                "input_tokens": total_in,
                "output_tokens": total_out,
                "total_tokens": total_in + total_out,
                "cost_usd": round(total_cost, 6),
                "agents_using": list(set(r.agent_id for r in records)),
            }
        return result

    def get_by_workflow(self) -> dict[str, dict[str, Any]]:
        """Token usage grouped by workflow."""
        result = {}
        for wf_id, records in self._by_workflow.items():
            total_in = sum(r.input_tokens for r in records)
            total_out = sum(r.output_tokens for r in records)
            total_cost = sum(r.cost_usd for r in records)
            result[wf_id] = {
                "steps": len(records),
                "input_tokens": total_in,
                "output_tokens": total_out,
                "total_tokens": total_in + total_out,
                "cost_usd": round(total_cost, 6),
                "duration_s": (
                    records[-1].timestamp - records[0].timestamp if len(records) > 1 else 0
                ),
            }
        return result

    def get_report(self) -> dict[str, Any]:
        """Full usage report."""
        return {
            "totals": self.get_totals(),
            "by_agent": self.get_by_agent(),
            "by_model": self.get_by_model(),
            "by_workflow": self.get_by_workflow(),
            "recent_alerts": self._alerts[-10:],
        }

    def get_cost_breakdown(self, period_hours: Optional[int] = None) -> list[dict[str, Any]]:
        """Cost breakdown over time periods."""
        records = self._records
        if period_hours:
            cutoff = time.time() - (period_hours * 3600)
            records = [r for r in records if r.timestamp >= cutoff]

        # Group by hour
        hourly: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"tokens": 0, "cost": 0, "calls": 0}
        )
        for r in records:
            hour_key = time.strftime("%Y-%m-%d %H:00", time.localtime(r.timestamp))
            hourly[hour_key]["tokens"] += r.total_tokens
            hourly[hour_key]["cost"] += r.cost_usd
            hourly[hour_key]["calls"] += 1

        return [
            {"hour": k, **v, "cost": round(v["cost"], 6)}
            for k, v in sorted(hourly.items())
        ]

    def _append_persist(self, usage: TokenUsage) -> None:
        """Append usage record to JSONL file."""
        try:
            path = Path(self.persist_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            record = {
                "agent_id": usage.agent_id,
                "model": usage.model,
                "provider": usage.provider,
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "total_tokens": usage.total_tokens,
                "cost_usd": usage.cost_usd,
                "task_id": usage.task_id,
                "workflow_id": usage.workflow_id,
                "timestamp": usage.timestamp,
                "metadata": usage.metadata,
            }
            with open(path, "a") as f:
                f.write(json.dumps(record) + "\n")
        except Exception as e:
            logger.error(f"Failed to persist token usage: {e}")

    @property
    def total_cost(self) -> float:
        return self._total_cost

    @property
    def total_tokens(self) -> int:
        return self._total_tokens

    def __len__(self) -> int:
        return len(self._records)

    def __repr__(self) -> str:
        return (
            f"TokenTracker(records={len(self._records)}, "
            f"tokens={self._total_tokens:,}, cost=${self._total_cost:.4f})"
        )
