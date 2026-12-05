import pytest

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import make_source
from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("code", "rules"),
    [
        pytest.param(
            "rotate(tile)",
            [],
            marks=pytest.mark.xfail(
                strict=True,
                reason="#365 (legacy code, orig #273): multiword ref needs explicit code link",
            ),
        ),
        ("measure(tile)", ["RED001", "QUD001"]),
        ('print("rotate")', ["RED001", "QUD001"]),
    ],
)
def test_only_related_fence_supports_example_and_following_mechanism(code, rules):
    cue = "For example:"
    explanation = "The rotate function turns a tile."
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": cue, "extraction": {"role": "filler"}},
                {
                    "text": explanation,
                    "extraction": {
                        "role": "mechanism",
                        "introduced": [{"concept": "rotate", "surface": "rotate function"}],
                    },
                },
            ]
        }
    )
    source = make_source("tiles.md", f"{cue}\n\n~~~\n{code}\n~~~\n\n{explanation}", "markdown")
    config = load_config(
        overrides={"rules": {"RED001": {"enabled": True}, "QUD001": {"enabled": True}}}
    )
    result = lint(source, config, ReplayExtractor(fixture))
    assert [d.rule_id for d in result.diagnostics] == rules


@pytest.mark.parametrize(("relation", "count"), [("stands for", 1), ("differs from", 3)])
def test_explicit_local_expansion_and_duplicate_surface(relation, count):
    sentence = f"The keyword ‘avg’ {relation} ‘arithmetic mean’."
    result = evaluate(
        [
            (
                sentence,
                {
                    "introduced": [
                        {"concept": "keyword", "surface": "‘avg’"},
                        {"concept": "label", "surface": "‘arithmetic mean’"},
                        {"concept": "operation", "surface": "‘avg’"},
                    ]
                },
            )
        ]
    )
    reader = result.analysis.steps[0].personas[0]
    assert reader.load == count
    assert ("LOD001" in reader.rule_ids) == (count > reader.load_ceiling)
