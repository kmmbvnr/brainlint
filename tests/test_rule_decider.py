from __future__ import annotations

import pytest

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

ALL_CODE_RULES = {
    r: {"enabled": True}
    for r in (
        "LOD001",
        "LOD002",
        "LOD003",
        "MEM001",
        "RED001",
        "MIS001",
        "QUD001",
        "QUD002",
        "QUD003",
        "REF001",
    )
}


def evaluate(extractions, *, overrides=None, heading=""):
    persona = {
        "id": "target",
        "stereotype": "student",
        "overlay": {"known": 2},
        "load_ceiling": 1,
        "informativeness_floor": 0,
        "misconceptions": [{"id": "bug", "text": "Keys are permanent."}],
    }
    ov = dict(overrides or {})
    extra_rules = ov.pop("rules", None) or {}
    rules = {
        rule: {**ALL_CODE_RULES.get(rule, {}), **extra_rules.get(rule, {})}
        for rule in set(ALL_CODE_RULES) | set(extra_rules)
    }
    config = load_config(overrides={"lang": "en", "personas": [persona], "rules": rules, **ov})
    text = heading + "\n\n".join(t for t, _ in extractions)
    fixture = ReplayFixture.model_validate(
        {"extractions": [{"text": t, "extraction": e} for t, e in extractions]}
    )
    return lint(
        make_source("case", text, "markdown"), config, ReplayExtractor(fixture), RuleDecider(config)
    )


def test_priority_and_addressed_belief():
    e = {
        "used": [{"concept": "key", "surface": "key"}],
        "prerequisites": [{"concept": "database", "stated_in_text": False}],
        "misconceptions": [{"id": "bug", "relation": "contradicts"}],
    }
    rows = [
        ("A key expires.", e),
        ("Keys expire.", {"misconceptions": [{"id": "bug", "relation": "addresses"}]}),
        ("The key expired.", e),
    ]
    ds = evaluate(rows, overrides={"concepts": {"known": "known", "key": "key"}}).diagnostics
    assert [d.rule_id for d in ds] == ["MIS001", "LOD003"]
    assert ds[0].metrics["also"] == {"target": ["LOD003", "LOD002"]}
    assert (
        evaluate(
            rows,
            overrides={
                "concepts": {"known": "known", "key": "key"},
                "rules": {"MIS001": {"enabled": False}},
            },
        )
        .diagnostics[0]
        .rule_id
        == "LOD003"
    )


def test_mastery_cold_reactivation_and_hot_reference():
    intro = {"concept": "new:token", "surface": "token"}
    unnamed = {"concept": "new:token", "surface": "it", "named": False}
    rows = [
        ("A token is a key.", {"introduced": [intro]}),
        ("Use the token.", {"role": "example", "used": [intro, {"concept": "known"}]}),
        ("Keep it.", {"used": [unnamed]}),
        ("Many words pass before the next step " * 6 + "ends.", {}),
        ("Return it.", {"used": [unnamed, {"concept": "known", "named": False}]}),
    ]
    result = evaluate(rows, overrides={"memory": {"reading_rate_wpm_en": 1}})
    assert [s.personas[0].load for s in result.analysis.steps] == [1, 1, 0, 0, 1]
    assert [d.rule_id for d in result.diagnostics] == ["MEM001"]
    assert result.diagnostics[0].metrics["related"] == ["s3"]
    assert result.analysis.reader_outcomes[0]["reactivated"] == [
        {"concept": "new:token", "text": "token", "sentence": "s5", "line": 9}
    ]


def test_before_and_after_question_heading_and_repeated_claim():
    mechanism = {"role": "mechanism", "introduced": [{"concept": "queue", "surface": "queue"}]}
    rows = [("The queue orders work.", mechanism), ("It stores jobs.", mechanism)]
    assert [d.rule_id for d in evaluate(rows).diagnostics] == ["QUD001"]
    assert not evaluate(rows, heading="## Why use a queue?\n\n").diagnostics
    unrelated = evaluate(rows, heading="## Why is the sky blue?\n\n")
    assert [d.rule_id for d in unrelated.diagnostics] == ["QUD001"]
    rows = [
        ("Work can wait.", {"role": "claim", "claims": ["work waits"]}),
        ("Jobs can wait.", {"role": "paraphrase", "claims": ["work waits"]}),
        ("Jobs may fail.", {"role": "paraphrase", "claims": ["jobs fail"]}),
        ("In short, work waits.", {"role": "recap", "claims": ["work waits"]}),
    ]
    assert [(d.rule_id, d.line) for d in evaluate(rows).diagnostics] == [("RED001", 3)]


def test_window_alternative_and_strictness():
    from tests.golden_runner import score

    result = evaluate(
        [
            ("Use a queue.", {"used": [{"concept": "queue", "surface": "queue"}]}),
            ("Use another queue.", {"used": [{"concept": "queue", "surface": "queue"}]}),
            ("We are done.", {}),
        ],
        overrides={"concepts": {"known": "known", "queue": "queue"}},
    )
    window = {"verdict": "LOD001", "window": [1, 2], "strict": "hard"}
    case = {
        "id": "test",
        "sentences": [
            {"n": 1, "expect": {"target": {**window, "alternatives": ["LOD003"]}}},
            {"n": 2, "expect": {"target": window}},
            {"n": 3, "expect": {"target": {"verdict": "RED001", "strict": "soft"}}},
        ],
    }
    counts, details = score(case, result)
    assert counts == {"LOD001": {"hit": 1}, "RED001": {"soft": 1}}
    assert len(details) == 1


@pytest.mark.parametrize(
    "result,expected",
    (
        pytest.param(
            "first overheating relay in rack two",
            False,
            marks=pytest.mark.xfail(
                strict=True,
                reason="#365 (legacy code, orig #271): no typed observation links event to goal",
            ),
        ),
        ("first overheating relay in rack one", True),
        ("first overheating relay", True),
        ("first overheating fuse", True),
        ("first failing relay", True),
    ),
)
def test_first_location_requires_the_reported_event_and_its_owner(result, expected):
    actor = {"concept": "new:monitor", "surface": "The monitor"}
    goal = "The monitor helps us locate where a relay in rack two first overheats."
    mechanism = {"concept": "new:record", "surface": "incident log"}
    analysis = evaluate(
        [
            (goal, {"role": "claim", "used": [actor]}),
            (
                f"The monitor reports the {result} in an incident log.",
                {"role": "mechanism", "used": [actor], "introduced": [mechanism]},
            ),
        ]
    ).analysis
    signals = analysis.steps[-1].personas[0].decision.candidates
    assert any(s.rule_id == "QUD001" for s in signals) == expected


@pytest.mark.parametrize(
    "attribute,expected",
    (
        pytest.param(
            "destination",
            False,
            marks=pytest.mark.xfail(
                strict=True,
                reason="#365 (legacy code, orig #271): old record lacks purpose-operation link",
            ),
        ),
        ("temperature", True),
    ),
)
def test_discrepancy_checks_the_property_on_both_sides(attribute, expected):
    analysis = evaluate(
        [
            ("We need to find which cylinder went to the wrong station.", {"role": "claim"}),
            (
                f"The clerk pairs the {attribute} on each cylinder with its assigned station.",
                {
                    "role": "mechanism",
                    "introduced": [{"concept": "new:clerk", "surface": "clerk"}],
                },
            ),
        ]
    ).analysis
    signals = analysis.steps[-1].personas[0].decision.candidates
    assert any(s.rule_id == "QUD001" for s in signals) == expected
