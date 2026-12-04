from __future__ import annotations

import pytest

from brainlint.backends import (
    ReplayDecider,
    ReplayExtractor,
    ReplayFixture,
    ReplayMiss,
)
from brainlint.model import Extraction, Persona, Role, Verdict
from brainlint.personas import load_personas
from brainlint.pipeline import run
from brainlint.splitter import load_document, split_text

PERSONA = Persona(id="p", stereotype="x", load_ceiling=1, informativeness_floor=0)


def fixture(**extra: object) -> ReplayFixture:
    return ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": "Hello  world.", "extraction": {"role": "definition"}},
                {"text": "Again.", "extraction": {"role": "recap"}},
                {"text": "Again.", "extraction": {"role": "filler"}},
            ],
            "decisions": [
                {"text": "Again.", "persona_id": "p", "decision": {"verdict": "redundant"}},
            ],
            **extra,
        }
    )


def document(text: str):
    from brainlint.model import Document

    sections, sentences = split_text(text, language="en", markdown=False)
    return Document(path="t.txt", language="en", sections=sections, sentences=sentences)


def test_replay_matches_by_normalised_text_and_order() -> None:
    doc = document("Hello world. Again. Again. Again.")
    replay = fixture()
    results = list(run(doc, [PERSONA], ReplayExtractor(replay), ReplayDecider(replay)))
    assert [r.extraction.role for r in results] == [
        Role.DEFINITION,
        Role.RECAP,
        Role.FILLER,
        Role.FILLER,
    ]
    assert [r.decisions["p"].verdict for r in results] == [
        Verdict.OK,
        Verdict.REDUNDANT,
        Verdict.REDUNDANT,
        Verdict.REDUNDANT,
    ]
    assert [f.sentence_id for r in results for f in r.findings] == ["s2", "s3", "s4"]


def test_missing_extraction_raises() -> None:
    doc = document("Not recorded.")
    replay = fixture()
    with pytest.raises(ReplayMiss, match="s1"):
        list(run(doc, [PERSONA], ReplayExtractor(replay), ReplayDecider(replay)))


def test_fixture_format_is_checked() -> None:
    with pytest.raises(ValueError):
        fixture(format="something-else/2")


def test_extractor_sees_only_text_read_so_far() -> None:
    seen = []

    class Spy:
        def extract(self, sentence, context):
            seen.append((sentence.id, [s.id for s in context.read_so_far], context.open_questions))
            if sentence.id == "s1":
                return Extraction.model_validate(
                    {
                        "introduced": [{"id": "loop"}],
                        "questions_opened": [{"id": "q", "text": "How?"}],
                    }
                )
            return Extraction(questions_closed=["q"])

    class Ok:
        def decide(self, sentence, extraction, persona, state):
            from brainlint.model import Decision

            return Decision(verdict=Verdict.OK)

    list(run(document("One. Two. Three."), [PERSONA], Spy(), Ok()))
    assert [(sid, read) for sid, read, _ in seen] == [
        ("s1", []),
        ("s2", ["s1"]),
        ("s3", ["s1", "s2"]),
    ]
    assert [len(questions) for _, _, questions in seen] == [0, 1, 0]


@pytest.mark.parametrize(
    ("article", "personas", "replay", "findings"),
    [
        (
            "en/event-loop.md",
            "en/personas.yaml",
            "en/event-loop.replay.json",
            [("s4", "novice", "missing_bridge"), ("s10", "expert", "redundant")],
        ),
        (
            "ru/hash-table.md",
            "ru/personas.yaml",
            "ru/hash-table.replay.json",
            [("s10", "novice", "missing_bridge"), ("s10", "expert", "redundant")],
        ),
    ],
)
def test_example_fixtures_cover_every_sentence(examples, article, personas, replay, findings):
    doc = load_document(examples / article)
    recorded = ReplayFixture.load(examples / replay)
    results = list(
        run(
            doc,
            load_personas(examples / personas),
            ReplayExtractor(recorded),
            ReplayDecider(recorded),
        )
    )
    assert len(results) == len(doc.sentences)
    assert [
        (f.sentence_id, f.persona_id, f.code.value) for r in results for f in r.findings
    ] == findings
