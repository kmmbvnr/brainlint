from __future__ import annotations

import json

import pytest

from brainlint.backends import ReplayDecider, ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.divergence import advice_items
from brainlint.linter import lint
from brainlint.report import format_explain, format_json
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
    all_rules = {r: {"enabled": True} for r in set(rules.values())}
    if disabled:
        all_rules[disabled] = {"enabled": False}
    config = load_config(
        overrides={
            "lang": lang,
            "personas": [p | {"stereotype": p["id"]} for p in READERS],
            "rules": all_rules,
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
        (
            dict.fromkeys([p["id"] for p in READERS], "LOD001"),
            "Split the dense step",
            "Разбейте сложный шаг",
        ),
        (dict.fromkeys([p["id"] for p in READERS], "RED001"), "Shorten", "Сократите"),
        ({"student": "LOD003"}, "first use for student", "термин для student"),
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
        assert ("If confirmed" if lang == "en" else "Если оно подтвердится") in row["advice"]
        assert fragment in row["advice"]
        assert result.source_text[row["start"] : row["end"]] == result.analysis.sentences[0].text
        rendered = " ".join(format_explain([result]).split())
        assert "guide.md" in rendered and "3:1" in rendered and fragment in rendered
        assert summary["counts"] == {p["id"]: int(p["id"] in rules) for p in READERS}


def test_disabled_and_withdrawn_codes_stay_out_of_counts_and_advice():
    result = report({"reviewer": "RED001", "student": "LOD003"}, disabled="RED001")
    summary = result.summary["personas"]
    assert summary["counts"]["reviewer"] == 0
    assert summary["matrix"][0]["rules"]["reviewer"] == []
    assert "reviewer" not in summary["matrix"][0]["advice"]
    result = evaluate(
        [
            ("Use the queue.", {"used": [{"concept": "queue", "surface": "queue"}]}),
            ("A queue orders work.", {"introduced": [{"concept": "queue"}]}),
        ],
        overrides={"concepts": {"known": "known", "queue": "queue"}},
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
    assert "novice и target выражение «корзины»" in row["advice"]
    assert "target выражение «корзины»" in row["advice"]
    assert "Сократите" not in row["advice"]
    assert_rendered_advice(result, row)


def assert_rendered_advice(result, row):
    rendered = " ".join(format_explain([result]).split())
    for d in result.diagnostics:
        if d.metrics.get("sentence") == row["sentence"]:
            for action in advice_items(d, result.analysis.personas, result.analysis.lang):
                assert action.removeprefix(f"{d.rule_id}: ") in rendered


def matrix_row(result, sentence):
    payload = json.loads(format_json([result]))
    matrix = payload["texts"][0]["summary"]["personas"]["matrix"]
    row = next(row for row in matrix if row["sentence"] == sentence)
    assert_rendered_advice(result, row)
    return row


def test_event_loop_preserves_reader_evidence(examples):
    from brainlint.sources import read_source

    config = load_config(
        str(examples / "en/brainlint.yaml"),
        overrides={"llm": {"fixtures": str(examples / "en/fixtures/event-loop.json")}},
    )
    result = lint(read_source(str(examples / "en/event-loop.md")), config)
    row = matrix_row(result, "s4")
    assert "For novice readers, “callback”" in row["advice"]
    assert "“a `fetch()` call” for target, expert" in row["advice"]
    assert "Check target" in row["advice"]
    assert "LOD002" not in row["advice"]
    assert result.source_text[row["start"] : row["end"]] == result.analysis.sentences[3].text


@pytest.mark.parametrize("lang", ["en", "ru"])
@pytest.mark.parametrize("distinct", [False, True])
def test_shared_conclusion_requires_agreement_on_premise(lang, distinct):
    readers = [p | {"stereotype": "reader"} for p in READERS]
    premises = [
        {
            "concept": "alias",
            "proposition": "The old name is an alias of the new name.",
            "stated_in_text": False,
        }
    ]
    if distinct:
        readers[0]["overlay"] = {"alias": 2}
        premises.append(
            {"concept": "path", "proposition": "The path is stable.", "stated_in_text": False}
        )
    result = evaluate(
        [
            (
                "Therefore the old name still opens the file.",
                {"role": "claim", "prerequisites": premises},
            )
        ],
        overrides={"lang": lang, "personas": readers},
    )
    advice = matrix_row(result, "s1")["advice"]
    assert advice.count("LOD002") == (2 if distinct else 1)
    assert "The old name is an alias of the new name" in advice
    actions = advice.split("LOD002: ")[1:]
    if distinct:
        assert any("reviewer" in a and "The path is stable" in a for a in actions)
        group = "operator and student" if lang == "en" else "operator и student"
    else:
        group = (
            "reviewer, operator, and student" if lang == "en" else "reviewer, operator и student"
        )
    assert any(group in a and "The old name is an alias" in a for a in actions)
