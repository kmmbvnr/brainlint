from __future__ import annotations

import json

import pytest

from brainlint.backends import (
    BackendError,
    ReplayDecider,
    ReplayExtractor,
    ReplayFixture,
    ReplayMiss,
    build_backends,
)
from brainlint.config import load_config
from brainlint.linter import analyze
from brainlint.models import Decision, Extraction, Role
from brainlint.personas import parse_persona_set
from brainlint.pipeline import run
from brainlint.sources import make_source
from brainlint.splitter import split_source

PERSONAS = parse_persona_set(
    [
        {
            "id": "target",
            "stereotype": "x",
            "overlay": {"loop": 3, "queue": 1},
            "load_ceiling": 1,
            "informativeness_floor": 0,
        }
    ]
)


def sentences(text: str):
    return split_source(make_source("t", text, "text"))[1]


def fixture(**extra: object) -> ReplayFixture:
    return ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": "Hello  world.", "extraction": {"role": "definition"}},
                {"text": "Again.", "extraction": {"role": "recap"}},
                {"text": "Again.", "extraction": {"role": "filler"}},
            ],
            "signals": [{"text": "Again.", "persona_id": "target", "rule_id": "RED001"}],
            **extra,
        }
    )


def test_replay_matches_by_normalised_text_and_order() -> None:
    replay = fixture()
    steps = list(
        run(
            sentences("Hello world. Again. Again. Again."),
            PERSONAS,
            ReplayExtractor(replay),
            ReplayDecider(replay),
            "en",
        )
    )
    assert [s.extraction.role for s in steps] == [
        Role.DEFINITION,
        Role.RECAP,
        Role.FILLER,
        Role.FILLER,
    ]
    assert [[p.rule_ids for p in s.personas] for s in steps] == [[[]], [["RED001"]]] + [
        [["RED001"]]
    ] * 2
    assert [f.sentence_id for s in steps for f in s.findings()] == ["s2", "s3", "s4"]


def test_load_counts_concepts_at_level_0_or_1() -> None:
    class Fixed:
        def extract(self, sentence, context):
            return Extraction.model_validate(
                {
                    "introduced": [{"concept": "new:new_thing"}],
                    "used": [{"concept": "loop"}, {"concept": "queue"}],
                }
            )

    class Ok:
        def decide(self, *args):
            return Decision()

    (step,) = run(sentences("One."), PERSONAS, Fixed(), Ok(), "en")
    (persona,) = step.personas
    assert (persona.load, persona.load_ceiling) == (2, 1)  # new_thing (0) and queue (1)


def test_missing_extraction_raises() -> None:
    replay = fixture()
    with pytest.raises(ReplayMiss, match="s1"):
        list(
            run(
                sentences("Not recorded."),
                PERSONAS,
                ReplayExtractor(replay),
                ReplayDecider(replay),
                "en",
            )
        )


def test_fixture_format_and_rule_ids_are_checked() -> None:
    with pytest.raises(ValueError):
        fixture(format="brainlint-replay/1")
    with pytest.raises(ValueError):
        fixture(signals=[{"text": "x", "persona_id": "target", "rule_id": "overload"}])


@pytest.mark.parametrize(
    "check_closure",
    [
        False,
        pytest.param(
            True,
            marks=pytest.mark.xfail(
                strict=True,
                reason="#269: placeholder question has no subject or evidence for its close",
            ),
        ),
    ],
)
def test_extractor_sees_only_text_read_so_far(check_closure) -> None:
    seen = []

    class Spy:
        def extract(self, sentence, context):
            seen.append((sentence.id, [s.id for s in context.read_so_far], context.open_questions))
            if sentence.id == "s1":
                return Extraction.model_validate(
                    {
                        "introduced": [{"concept": "loop"}],
                        "questions_opened": [{"id": "q", "text": "?"}],
                    }
                )
            return Extraction(questions_closed=["q"])

    class Ok:
        def decide(self, *args):
            return Decision()

    list(run(sentences("One. Two. Three."), PERSONAS, Spy(), Ok(), "en"))
    assert [(sid, read) for sid, read, _ in seen] == [
        ("s1", []),
        ("s2", ["s1"]),
        ("s3", ["s1", "s2"]),
    ]
    if check_closure:
        assert [len(questions) for _, _, questions in seen] == [0, 1, 0]


def test_fixture_directory_is_merged(tmp_path) -> None:
    for name, text in [("a.json", "One."), ("sub/b.json", "Two.")]:
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"extractions": [{"text": text, "extraction": {}}]}))
    merged = ReplayFixture.load_all(tmp_path)
    assert [e.text for e in merged.extractions] == ["One.", "Two."]
    (tmp_path / "broken.json").write_text("{")
    with pytest.raises(BackendError, match="invalid replay fixture"):
        ReplayFixture.load_all(tmp_path)


def test_backend_selection(tmp_path) -> None:
    with pytest.raises(BackendError, match="OPENAI_API_KEY"):
        build_backends(load_config())
    with pytest.raises(BackendError, match=r"set llm\.fixtures"):
        build_backends(load_config(overrides={"llm": {"backend": "replay"}}))


def test_example_fixtures_cover_every_sentence(examples) -> None:
    for lang, path in [("en", "en/event-loop.md"), ("ru", "ru/hash-table.md")]:
        config = load_config(str(examples / lang / "brainlint.yaml"))
        assert config.lang == lang
        text = (examples / path).read_text(encoding="utf-8")
        analysis = analyze(make_source(path, text, "markdown"), config)
        assert len(analysis.steps) == 10
        assert analysis.to_dict()["sentences"][0]["personas"]["target"]["load_ceiling"] == 3
