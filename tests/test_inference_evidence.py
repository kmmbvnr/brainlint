import pytest

from brainlint.backends import ExtractionContext
from brainlint.models import Extraction, Prerequisite, Sentence
from brainlint.pipeline import _supported_premise


@pytest.mark.parametrize("role", ["transition", "claim"])
def test_missing_dependency_requires_grounded_target_and_given(role):
    text = "With the fuse open, the lamp stays dark."
    sentence = Sentence(id="s2", text=text, span=(0, len(text)), section=0)
    context = ExtractionContext(language="en", read_so_far=(), known_concepts=(), open_questions=())
    extraction = Extraction(role=role)
    premise = Prerequisite(
        concept="circuit",
        proposition="The lamp draws power only through the fuse.",
        stated_in_text=False,
        target="the lamp stays dark",
        given="the fuse open",
    )
    assert _supported_premise(premise, sentence, extraction, context)
    for field, value in (("given", ""), ("target", "the switch opened"), ("given", premise.target)):
        assert not _supported_premise(
            premise.model_copy(update={field: value}), sentence, extraction, context
        )


def test_observed_property_stays_bound_to_its_local_object():
    from brainlint.pipeline import _grounded_observation

    rows = ["Select one gauge from the kit.", "Inspect the mark on the face.", "The mark is blue."]
    sentences = tuple(
        Sentence(id=f"s{i}", text=t, span=(0, len(t)), section=1) for i, t in enumerate(rows, 1)
    )
    context = ExtractionContext(
        language="en",
        read_so_far=sentences,
        known_concepts=(),
        open_questions=(),
        claims=("Inspect the mark on the face of the gauge.", "The mark is blue."),
    )
    assert _grounded_observation("the mark on the gauge is blue.", "store this gauge", context)
    for invented in (
        "the mark on the gauge is red.",
        "the mark on the kit is blue.",
        "the gauge is blue.",
    ):
        assert not _grounded_observation(invented, "store this gauge", context)


@pytest.mark.parametrize(
    ("intro", "grounded"),
    [
        ("Inspect the mark on the gauge.", True),
        ("Inspect the mark on the box.", False),
        ("Ignore the mark on the gauge and inspect the mark on the box.", False),
        ("Ignore the mark on the box and inspect the mark on the gauge.", False),
        ("Do not inspect the mark on the gauge.", False),
    ],
)
def test_attention_to_a_single_owner(intro, grounded):
    from brainlint.pipeline import _grounded_observation

    sentences = tuple(
        Sentence(id=f"s{i}", text=t, span=(0, len(t)), section=0)
        for i, t in enumerate([intro, "The mark is blue."], 1)
    )
    context = ExtractionContext(
        language="en", read_so_far=sentences, known_concepts=(), open_questions=()
    )
    assert (
        _grounded_observation("the mark on the gauge is blue.", "place this gauge here", context)
        is grounded
    )


def test_recorded_explanation_does_not_require_its_own_assertion():
    from pathlib import Path

    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.rules.decider import RuleDecider
    from brainlint.sources import read_source

    folder = Path(__file__).resolve().parents[1] / "qa/samples/published-bridges/en"
    config = load_config(overrides={"lang": "en"})
    fixture = ReplayFixture.load(folder / "late.json")
    result = lint(
        read_source(str(folder / "late.md")), config, ReplayExtractor(fixture), RuleDecider(config)
    )
    gaps = [e for e in result.analysis.reader_outcomes[0]["history"] if e["kind"] == "gap"]
    assert [g["line"] for g in gaps] == [3]
    assert [(d.rule_id, d.line) for d in result.diagnostics if d.rule_id == "LOD002"] == [
        ("LOD002", 3)
    ]


@pytest.mark.parametrize(
    "lang,text,condition",
    [
        ("en", "The orange vane turns before the blue vane.", "Both vanes share a shaft."),
        ("ru", "Левая стрелка движется раньше правой.", "Обе стрелки закреплены на одной оси."),
    ],
)
def test_guard_retains_a_distinct_prerequisite(lang, text, condition):
    sentence = Sentence(id="s2", text=text, span=(0, len(text)), section=0)
    prev = Sentence(id="s1", text="A.", span=(0, 2), section=0)
    ctx = ExtractionContext(
        language=lang, read_so_far=(prev,), known_concepts=(), open_questions=()
    )
    ext = Extraction(
        role="mechanism",
        introduced=[{"concept": "new:ordering", "surface": text, "span": sentence.span}],
        claims=[text],
    )
    pre = Prerequisite(
        concept="new:ordering", target=text, given="A.", proposition=text, stated_in_text=False
    )
    assert not _supported_premise(pre, sentence, ext, ctx)
    assert _supported_premise(pre.model_copy(update={"proposition": condition}), sentence, ext, ctx)
