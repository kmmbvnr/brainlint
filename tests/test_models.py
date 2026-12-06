from __future__ import annotations

import socket

import pytest
from pydantic import ValidationError

from brainlint.models import (
    Extraction,
    Finding,
    Mastery,
    Persona,
    ReaderState,
    Reference,
    Role,
    Signal,
)


def test_extraction_round_trip() -> None:
    data = {
        "role": "claim",
        "introduced": [{"concept": "event_loop", "surface": "the event loop"}],
        "used": [
            {"concept": "callback", "surface": "it", "named": False},
            {"concept": "new:microtask", "surface": "microtasks", "span": [3, 13]},
        ],
        "prerequisites": [
            {"concept": "callback", "proposition": "Callbacks wait.", "stated_in_text": False}
        ],
        "questions_opened": [{"id": "s2.q1", "text": "Why?"}],
        "questions_closed": ["s1.q1"],
        "misconceptions": [{"id": "parallel_js", "relation": "contradicts"}],
        "claims": ["The event loop runs callbacks."],
    }
    extraction = Extraction.model_validate(data)
    assert extraction.role is Role.CLAIM
    assert extraction.concept_ids() == ["event_loop", "callback", "new:microtask"]
    assert extraction.used[1].span == (3, 13)
    assert Extraction.model_validate_json(extraction.model_dump_json()) == extraction


def test_extraction_has_the_d11_d12_d20_fields() -> None:
    assert set(Extraction.model_json_schema()["properties"]) == {
        "role",
        "introduced",
        "used",
        "prerequisites",
        "questions_opened",
        "questions_closed",
        "repairs",
        "answers",
        "experiment",
        "misconceptions",
        "claims",
    }
    assert {"instruction", "claim", "motivation", "paraphrase"} <= {r.value for r in Role}


def test_unpopulated_schema_fields_are_rejected() -> None:
    """Dead schema fields are gone: production never populates them and hand-filled fixtures
    must not mask missing Layer 1 extraction capability."""
    with pytest.raises(ValidationError):
        Extraction.model_validate(
            {
                "disposable_aside": True,
            }
        )
    with pytest.raises(ValidationError):
        Extraction.model_validate(
            {
                "prerequisites": [
                    {
                        "concept": "key",
                        "stated_in_text": False,
                        "candidate_outputs": ["key", "salt"],
                    }
                ]
            }
        )
    with pytest.raises(ValidationError):
        Extraction.model_validate(
            {
                "questions_opened": [
                    {
                        "id": "q1",
                        "text": "Why?",
                        "deferred_quote": "Later we check why.",
                    }
                ]
            }
        )
    with pytest.raises(ValidationError):
        Extraction.model_validate(
            {
                "questions_opened": [
                    {
                        "id": "q1",
                        "text": "Why?",
                        "equivalent_to": "heading-1",
                    }
                ]
            }
        )


def test_optional_typed_evidence_omitted_when_unset() -> None:
    plain = Extraction.model_validate(
        {
            "prerequisites": [{"concept": "key", "stated_in_text": False}],
            "questions_opened": [{"id": "q1", "text": "Why?"}],
        }
    )
    dumped = plain.model_dump()
    assert "disposable_aside" not in dumped
    assert "candidate_outputs" not in dumped["prerequisites"][0]
    assert "deferred_quote" not in dumped["questions_opened"][0]
    assert "equivalent_to" not in dumped["questions_opened"][0]
    assert Extraction.model_validate_json(plain.model_dump_json()) == plain


@pytest.mark.parametrize(
    "bad", ["Event_Loop", "event-loop", "event loop", "1loop", "цикл", "", "new:", "old:x"]
)
def test_concept_ids_are_snake_case(bad: str) -> None:
    with pytest.raises(ValidationError):
        Reference(concept=bad)


def test_misconception_relation_is_closed() -> None:
    with pytest.raises(ValidationError):
        Extraction.model_validate({"misconceptions": [{"id": "m1", "relation": "mentions"}]})


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Extraction.model_validate({"difficulty": "hard"})


def test_persona_levels_and_state() -> None:
    persona = Persona(
        id="novice",
        stereotype="Beginner",
        goal="Run the example",
        overlay={"callback": 1},
        load_ceiling=2,
        informativeness_floor=0.1,
    )
    assert persona.overlay["callback"] is Mastery.HEARD_OF
    state = ReaderState.from_persona(persona)
    assert state.level("callback") is Mastery.HEARD_OF
    assert state.level("never_seen") is Mastery.UNKNOWN
    assert state.concepts["callback"].activation == 1.0
    with pytest.raises(ValidationError):
        Persona(id="x", stereotype="y", overlay={"a": 4}, load_ceiling=1, informativeness_floor=0)


@pytest.mark.parametrize("bad", ["overload", "lod001", "LOD01", "LOD0001"])
def test_signals_use_rule_ids(bad: str) -> None:
    assert Signal(rule_id="LOD001").rule_id == "LOD001"
    with pytest.raises(ValidationError):
        Signal(rule_id=bad)
    with pytest.raises(ValidationError):
        Finding(sentence_id="s1", span=(0, 1), persona_id="p", rule_id=bad)


def test_network_is_blocked_in_tests() -> None:
    with pytest.raises(RuntimeError, match="network"):
        socket.create_connection(("example.com", 443))
