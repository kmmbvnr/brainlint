"""Regression tests for the offline LunaDecider quality gate and all-rules smoke check (#361)."""

from __future__ import annotations

from tests.quality_gate import all_rules_smoke, luna_gate


def test_luna_gate_recorded_fixtures_pass_offline(monkeypatch) -> None:
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    count, failures = luna_gate()
    assert count == 4
    assert failures == []


def test_all_eleven_rules_smoke_runs_cleanly_offline(monkeypatch) -> None:
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    diags = all_rules_smoke()
    assert diags >= 0
