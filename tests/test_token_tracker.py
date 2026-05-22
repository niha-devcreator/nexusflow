"""Tests for token tracking."""

import pytest
import json
import tempfile
from pathlib import Path
from nexusflow.core.token_tracker import TokenTracker, TokenUsage


class TestTokenTracker:
    def setup_method(self):
        self.tracker = TokenTracker(budget_limit_usd=1.00, alert_threshold=0.8)

    def test_record_usage(self):
        usage = self.tracker.record(
            agent_id="coder",
            model="mimo-v2.5-pro",
            provider="xiaomi",
            input_tokens=1000,
            output_tokens=500,
            cost_usd=0.0032,
        )
        assert isinstance(usage, TokenUsage)
        assert usage.total_tokens == 1500
        assert len(self.tracker) == 1

    def test_totals(self):
        self.tracker.record("a", "m1", "p1", 100, 50, 0.01)
        self.tracker.record("b", "m2", "p2", 200, 100, 0.02)

        totals = self.tracker.get_totals()
        assert totals["total_records"] == 2
        assert totals["total_tokens"] == 450
        assert totals["total_cost_usd"] == 0.03
        assert totals["budget_limit_usd"] == 1.00
        assert totals["budget_remaining_usd"] == 0.97

    def test_by_agent(self):
        self.tracker.record("coder", "m1", "p1", 100, 50, 0.01)
        self.tracker.record("coder", "m1", "p1", 200, 100, 0.02)
        self.tracker.record("planner", "m2", "p2", 300, 150, 0.03)

        by_agent = self.tracker.get_by_agent()
        assert "coder" in by_agent
        assert "planner" in by_agent
        assert by_agent["coder"]["calls"] == 2
        assert by_agent["coder"]["total_tokens"] == 450
        assert by_agent["planner"]["calls"] == 1

    def test_by_model(self):
        self.tracker.record("a", "mimo-v2.5-pro", "xiaomi", 100, 50, 0.01)
        self.tracker.record("b", "mimo-v2.5-pro", "xiaomi", 200, 100, 0.02)
        self.tracker.record("c", "claude-sonnet-4", "anthropic", 300, 150, 0.03)

        by_model = self.tracker.get_by_model()
        assert by_model["mimo-v2.5-pro"]["calls"] == 2
        assert by_model["claude-sonnet-4"]["calls"] == 1

    def test_by_workflow(self):
        self.tracker.record("a", "m1", "p1", 100, 50, 0.01, workflow_id="wf1")
        self.tracker.record("b", "m1", "p1", 200, 100, 0.02, workflow_id="wf1")
        self.tracker.record("c", "m2", "p2", 300, 150, 0.03, workflow_id="wf2")

        by_wf = self.tracker.get_by_workflow()
        assert by_wf["wf1"]["steps"] == 2
        assert by_wf["wf2"]["steps"] == 1

    def test_budget_alert_warning(self):
        # Use 85% of budget (above 80% threshold)
        self.tracker.record("a", "m1", "p1", 1000, 500, 0.85)

        totals = self.tracker.get_totals()
        assert totals["alerts"] == 1

    def test_budget_alert_critical(self):
        # Exceed budget
        self.tracker.record("a", "m1", "p1", 1000, 500, 1.50)

        totals = self.tracker.get_totals()
        assert totals["alerts"] >= 1
        assert any(a["level"] == "critical" for a in self.tracker._alerts)

    def test_full_report(self):
        self.tracker.record("coder", "m1", "p1", 100, 50, 0.01, task_id="t1")
        self.tracker.record("planner", "m2", "p2", 200, 100, 0.02, task_id="t2")

        report = self.tracker.get_report()
        assert "totals" in report
        assert "by_agent" in report
        assert "by_model" in report
        assert "by_workflow" in report
        assert "recent_alerts" in report

    def test_persist_to_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = str(Path(tmpdir) / "tokens.jsonl")
            tracker = TokenTracker(persist_path=path)
            tracker.record("a", "m1", "p1", 100, 50, 0.01)

            assert Path(path).exists()
            with open(path) as f:
                line = f.readline()
                data = json.loads(line)
                assert data["agent_id"] == "a"
                assert data["total_tokens"] == 150

    def test_repr(self):
        self.tracker.record("a", "m1", "p1", 100, 50, 0.01)
        r = repr(self.tracker)
        assert "TokenTracker" in r
        assert "150" in r

    def test_len(self):
        assert len(self.tracker) == 0
        self.tracker.record("a", "m1", "p1", 100, 50, 0.01)
        assert len(self.tracker) == 1

    def test_properties(self):
        self.tracker.record("a", "m1", "p1", 100, 50, 0.01)
        assert self.tracker.total_cost == 0.01
        assert self.tracker.total_tokens == 150
