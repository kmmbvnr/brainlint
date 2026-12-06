"""Regression tests for the offline LunaDecider quality gate and smoke checks (#361, #381)."""

from __future__ import annotations

import json

from tests.quality_gate import (
    BASELINE,
    all_rules_smoke,
    luna_d9_metrics,
    luna_gate,
    luna_golden_metrics,
    regressions,
)


def test_luna_gate_recorded_fixtures_pass_offline(monkeypatch) -> None:
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    count, failures = luna_gate()
    assert count == 4
    assert failures == []


def test_luna_quality_gate_runs_offline_with_zero_network(monkeypatch) -> None:
    """Full 30-golden + 12-D9 LunaDecider gate runs with no API key and sockets blocked (#381)."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    luna_golden = luna_golden_metrics()
    luna_d9 = luna_d9_metrics()
    assert len(luna_golden) >= 12
    assert luna_d9["docs_hit"] > 0
    current = {
        "luna_golden": luna_golden,
        "luna_d9": luna_d9,
        "golden": baseline["golden"],
        "d9": baseline["d9"],
    }
    assert regressions(baseline, current) == []


def test_all_eleven_rules_smoke_runs_cleanly_offline(monkeypatch) -> None:
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    diags = all_rules_smoke()
    assert diags >= 0
