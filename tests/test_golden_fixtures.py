"""Recorded extractions for the QA golden cases replay offline (#5)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from brainlint.backends import ReplayDecider, ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import analyze
from brainlint.sources import read_source

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "golden"
FIXTURES = ROOT / "tests" / "fixtures" / "golden"
CASES = sorted(p.stem for p in FIXTURES.glob("*.json"))


def test_at_least_four_cases_per_language_are_recorded() -> None:
    assert sum(c.startswith("en-") for c in CASES) >= 4
    assert sum(c.startswith("ru-") for c in CASES) >= 4


@pytest.mark.parametrize("case_id", CASES)
def test_golden_fixture_replays_every_sentence(case_id: str) -> None:
    case = yaml.safe_load((GOLDEN / f"{case_id}.yaml").read_text(encoding="utf-8"))
    fixture = ReplayFixture.load(FIXTURES / f"{case_id}.json")
    assert fixture.recorded_with["model"].startswith("gpt-")
    assert fixture.recorded_with["date"]
    config = load_config(
        overrides={
            "lang": case["language"],
            "concepts": case.get("concepts") or {},
            "personas": case["personas"],
            "llm": {"backend": "replay", "fixtures": str(FIXTURES / f"{case_id}.json")},
        }
    )
    source = read_source(str(GOLDEN / case["text"]), "markdown")
    analysis = analyze(source, config, ReplayExtractor(fixture), ReplayDecider(fixture))
    assert [s.sentence.text for s in analysis.steps] == [s["text"] for s in case["sentences"]]
    assert all(s.extraction.role is not None for s in analysis.steps)


def test_recorded_missing_bridge_is_an_unstated_prerequisite() -> None:
    fixture = ReplayFixture.load(FIXTURES / "en-02-missing-bridge.json")
    therefore = fixture.extractions[2].extraction
    assert any(not p.stated_in_text for p in therefore.prerequisites)
