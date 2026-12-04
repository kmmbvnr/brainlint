from __future__ import annotations

import socket

import pytest
from pydantic import ValidationError

from brainlint.model import (
    ConceptMention,
    Extraction,
    Finding,
    Mastery,
    Persona,
    ReaderState,
    Role,
    Verdict,
)


def test_extraction_round_trip() -> None:
    data = {
        "introduced": [{"id": "event_loop", "surface": "the event loop"}],
        "referenced": [{"id": "callback"}],
        "missing_bridges": [{"requires": "callback", "description": "what a callback is"}],
        "role": "mechanism",
        "questions_opened": [{"id": "q1", "text": "Why?"}],
        "questions_closed": ["q0"],
    }
    extraction = Extraction.model_validate(data)
    assert extraction.role is Role.MECHANISM
    assert Extraction.model_validate_json(extraction.model_dump_json()) == extraction


def test_extraction_schema_is_available_for_structured_output() -> None:
    schema = Extraction.model_json_schema()
    assert set(schema["properties"]) == {
        "introduced",
        "referenced",
        "missing_bridges",
        "role",
        "questions_opened",
        "questions_closed",
    }


def test_roles_match_the_concept() -> None:
    assert {r.value for r in Role} == {
        "definition",
        "mechanism",
        "example",
        "analogy",
        "recap",
        "transition",
        "open_question",
        "filler",
    }


@pytest.mark.parametrize("bad", ["Event_Loop", "event-loop", "event loop", "1loop", "цикл", ""])
def test_concept_ids_are_snake_case(bad: str) -> None:
    with pytest.raises(ValidationError):
        ConceptMention(id=bad)


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Extraction.model_validate({"difficulty": "hard"})


def test_persona_levels_and_state() -> None:
    persona = Persona(
        id="novice",
        stereotype="Beginner",
        overlay={"callback": 1},
        load_ceiling=2,
        informativeness_floor=0.1,
    )
    assert persona.overlay["callback"] is Mastery.HEARD_OF
    state = ReaderState.from_persona(persona)
    assert state.persona_id == "novice"
    assert state.concepts["callback"].level is Mastery.HEARD_OF
    assert state.concepts["callback"].activation == 1.0
    with pytest.raises(ValidationError):
        Persona(id="x", stereotype="y", overlay={"a": 4}, load_ceiling=1, informativeness_floor=0)


def test_finding_cannot_be_ok() -> None:
    with pytest.raises(ValidationError):
        Finding(sentence_id="s1", span=(0, 1), persona_id="p", code=Verdict.OK, message="")


def test_network_is_blocked_in_tests() -> None:
    with pytest.raises(RuntimeError, match="network"):
        socket.create_connection(("example.com", 443))
