from __future__ import annotations

import pytest

from brainlint.backends import ReplayDecider, ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.report import format_explain
from brainlint.sources import make_source
from tests.test_rule_decider import evaluate

READERS = [
    {"id": "reviewer", "load_ceiling": 4, "informativeness_floor": 1},
    {"id": "operator", "load_ceiling": 3, "informativeness_floor": 0, "audience": "primary"},
    {"id": "student", "load_ceiling": 2, "informativeness_floor": 0},
]


def report(rules, lang="en", disabled=None):
    text = "Check the key." if lang == "en" else "Проверьте ключ."
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [{"text": text, "extraction": {}}],
            "signals": [
                {"text": text, "rule_id": rule, "persona_id": p} for p, rule in rules.items()
            ],
        }
    )
    config = load_config(
        overrides={
            "lang": lang,
            "personas": [p | {"stereotype": p["id"]} for p in READERS],
            "rules": {disabled: {"enabled": False}} if disabled else {},
        }
    )
    return lint(
        make_source("guide.md", "# Guide\n\n" + text, "markdown"),
        config,
        ReplayExtractor(fixture),
        ReplayDecider(fixture),
    )


@pytest.mark.parametrize(
    ("rules", "en", "ru"),
    [
        (dict.fromkeys([p["id"] for p in READERS], "LOD001"), "Rewrite", "Перепишите"),
        (dict.fromkeys([p["id"] for p in READERS], "RED001"), "Tighten", "Сократите"),
        ({"student": "LOD003"}, "example for student", "пример для читателей student"),
        ({"reviewer": "RED001"}, "explanation for operator", "объяснение для operator"),
        (
            {"reviewer": "MIS001", "operator": "MEM001"},
            "unexpected result for reviewer",
            "неожиданный результат для reviewer",
        ),
    ],
)
def test_action_at_original_anchor_in_both_outputs(rules, en, ru):
    for lang, fragment in [("en", en), ("ru", ru)]:
        result = report(rules, lang)
        summary = result.summary["personas"]
        assert summary["primary"] == "operator"
        (row,) = summary["matrix"]
        assert fragment in row["advice"]
        assert result.source_text[row["start"] : row["end"]] == result.analysis.sentences[0].text
        assert f"guide.md:3:1: {row['advice']}" in format_explain([result])
        assert summary["counts"] == {p["id"]: int(p["id"] in rules) for p in READERS}


def test_disabled_and_withdrawn_codes_stay_out_of_counts_and_advice():
    result = report({"reviewer": "RED001", "student": "LOD003"}, disabled="RED001")
    summary = result.summary["personas"]
    assert summary["counts"]["reviewer"] == 0
    assert summary["matrix"][0]["rules"]["reviewer"] == []
    assert "reviewer" not in summary["matrix"][0]["advice"]
    result = evaluate(
        [
            ("Use the queue.", {"used": [{"concept": "queue"}]}),
            ("A queue orders work.", {"introduced": [{"concept": "queue"}]}),
        ]
    )
    assert result.analysis.steps[0].personas[0].decision.withdrawn == {"LOD003": ["s2"]}
    assert result.summary["personas"]["matrix"] == []
    assert result.summary["personas"]["counts"] == {"target": 0}


def test_mixed_russian_window_preserves_the_primary_explanation(examples):
    config = load_config(
        str(examples / "ru/brainlint.yaml"),
        overrides={"llm": {"fixtures": str(examples / "ru/fixtures/hash-table.json")}},
    )
    from brainlint.sources import read_source

    result = lint(read_source(str(examples / "ru/hash-table.md")), config)
    (window,) = [
        d
        for d in result.diagnostics
        if d.rule_id == "RED001"
        and d.metrics.get("variant") == "window"
        and d.metrics["sentence"] == "s4"
    ]
    row = next(row for row in result.summary["personas"]["matrix"] if row["sentence"] == "s4")
    assert row["start"] == window.start and row["end"] < window.end
    assert window.metrics["personas"] == ["expert"]
    assert "Сохраните объяснение для target" in row["advice"]
    assert "expert сворачиваемую справку" in row["advice"]
    assert "LOD003: Определите новый термин для novice, target." in row["advice"]
    assert "Сократите" not in row["advice"]
    assert row["advice"] in format_explain([result])
