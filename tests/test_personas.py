from __future__ import annotations

import pytest
import yaml

from brainlint.models import Audience
from brainlint.personas import PersonaError, load_persona_set, parse_persona_set


def persona(pid: str, **extra: object) -> dict:
    return {"id": pid, "stereotype": "x", "load_ceiling": 2, "informativeness_floor": 0, **extra}


# The shape of QA's tests/golden/*.yaml (branch qa/4-reference-cases), abridged.
GOLDEN = """\
id: en-02-missing-bridge
language: en
text: en-02-missing-bridge.md
phenomenon: missing_bridge
kind: target
summary: >
  Abridged.
concepts:
  commit: commit
  snapshot: snapshot
personas:
  - id: novice
    stereotype: "Student who thinks of a commit as a saved diff."
    overlay: {commit: 2, snapshot: 0}
    misconceptions:
      - "A commit stores only the changes since the previous commit."
      - "Old branches live on the server."
    load_ceiling: 2            # assumption
    informativeness_floor: 0   # assumption
  - id: target
    stereotype: "Developer who uses branches daily."
    overlay: {commit: 3, snapshot: 1}
    misconceptions:
      - "A commit stores only the changes since the previous commit."
    load_ceiling: 3
    informativeness_floor: 1
  - id: expert
    stereotype: "Git maintainer."
    overlay: {commit: 3, snapshot: 3}
    misconceptions: []
    load_ceiling: 4
    informativeness_floor: 1
sentences:
  - n: 1
    text: "Git does not store your project as a chain of changes."
    expect: {novice: {verdict: ok, strict: hard, why: "..."}}
"""


def test_golden_case_loads_with_the_same_loader(tmp_path) -> None:
    path = tmp_path / "en-02.yaml"
    path.write_text(GOLDEN, encoding="utf-8")
    personas = load_persona_set(path)
    assert personas.ids == ["novice", "target", "expert"]
    assert personas.primary.id == "target"
    assert personas.concepts["commit"].label == "commit"
    novice, target, _ = personas.personas
    # The same plain-string misconception gets the same id across personas (D11 watch list).
    assert [m.id for m in novice.misconceptions] == ["m1", "m2"]
    assert [m.id for m in target.misconceptions] == ["m1"]
    assert [m.id for m in personas.misconceptions()] == ["m1", "m2"]
    assert novice.goal == ""


@pytest.mark.parametrize(
    ("lang", "alias"), [("en", ("task_queue", "the queue")), ("ru", ("bucket", "bucket"))]
)
def test_example_config_personas(examples, lang: str, alias: tuple[str, str]) -> None:
    personas = load_persona_set(examples / lang / "brainlint.yaml")
    assert personas.ids == ["novice", "target", "expert"]
    assert personas.primary.id == "target"
    assert all(p.goal for p in personas.personas)
    concept_id, name = alias
    assert name in personas.concepts[concept_id].aliases
    assert [p.audience for p in personas.personas] == [
        Audience.SECONDARY,
        Audience.PRIMARY,
        Audience.SECONDARY,
    ]


def test_explicit_primary_and_ids() -> None:
    personas = parse_persona_set(
        [
            persona("novice", audience="primary", misconceptions=[{"id": "m2", "text": "A"}, "B"]),
            persona("target"),
        ]
    )
    assert personas.primary.id == "novice"
    assert personas.personas[1].audience is Audience.SECONDARY
    # A generated id skips ids already used explicitly.
    assert [m.id for m in personas.personas[0].misconceptions] == ["m2", "m1"]


def test_concepts_accept_label_or_mapping() -> None:
    personas = parse_persona_set(
        [persona("target", overlay={"event_loop": 1, "callback": 0})],
        {"event_loop": "event loop", "callback": {"label": "callback", "aliases": ["cb"]}},
    )
    assert personas.concepts["event_loop"].aliases == []
    assert personas.concepts["callback"].aliases == ["cb"]


@pytest.mark.parametrize(
    ("personas", "concepts", "message"),
    [
        ({}, None, "personas must be a list"),
        ([], None, "no personas defined"),
        ([persona("target"), persona("target")], None, "duplicate persona ids: target"),
        ([persona("novice"), persona("expert")], None, "mark one persona 'audience: primary'"),
        (
            [persona("target", audience="secondary"), persona("novice")],
            None,
            "mark one persona",
        ),
        (
            [persona("a", audience="primary"), persona("b", audience="primary")],
            None,
            "exactly one persona can be primary",
        ),
        ([persona("target", audience="main")], None, "audience"),
        ([persona("target", overlay={"x": 5})], None, "overlay"),
        ([persona("target", pace=3)], None, "pace"),
        ([persona("target", overlay={"typo": 1})], {"real": "Real"}, "not in concepts: typo"),
        (
            [
                persona("target", misconceptions=[{"id": "m1", "text": "A"}]),
                persona("novice", misconceptions=[{"id": "m1", "text": "B"}]),
            ],
            None,
            "two different texts",
        ),
        ([persona("target")], ["not", "a", "mapping"], "concepts must be a mapping"),
    ],
)
def test_invalid_persona_sets(personas, concepts, message: str) -> None:
    with pytest.raises(PersonaError, match=message):
        parse_persona_set(personas, concepts)


def test_load_errors(tmp_path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("personas: [", encoding="utf-8")
    with pytest.raises(PersonaError, match="invalid YAML"):
        load_persona_set(bad)
    empty = tmp_path / "empty.yaml"
    empty.write_text(yaml.safe_dump({"concepts": {}}), encoding="utf-8")
    with pytest.raises(PersonaError, match="expected a mapping with a 'personas' list"):
        load_persona_set(empty)
