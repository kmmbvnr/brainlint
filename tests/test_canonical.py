from __future__ import annotations

import pytest

from brainlint.canonical import Canonicalizer, match_key, snake_id
from brainlint.models import Concept

VOCABULARY = [
    Concept(id="event_loop", label="event loop", aliases=["the loop", "цикл событий"]),
    Concept(id="callback", label="callback", aliases=["обратный вызов"]),
    Concept(id="bucket", label="корзина"),
]


def raw(*used: dict, **extra: object) -> dict:
    return {"role": "mechanism", "used": list(used), **extra}


@pytest.mark.parametrize(
    ("concept", "surface"),
    [
        ("event_loop", "the event loop"),  # the vocabulary id
        ("new:loop", "the loop"),  # a wrong new id, but the surface is an alias
        ("Event Loop", "it"),  # the label spelled as an id, the surface a pronoun
        ("new:event_loop", "Event-Loop"),  # a new: prefix on a vocabulary id
        ("events", "цикла событий"),  # an inflected Russian alias
    ],
)
def test_vocabulary_concept_referenced_differently_maps_to_one_id(concept, surface) -> None:
    assert Canonicalizer(VOCABULARY).resolve(concept, surface) == "event_loop"


def test_same_new_concept_three_ways_gets_one_id() -> None:
    canon = Canonicalizer(VOCABULARY)
    first = canon.resolve("new:microtask_queue", "the microtask queue")
    assert first == "new:microtask_queue"
    assert canon.resolve("new:microtasks", "the microtask queue") == first  # same surface
    assert canon.resolve("Microtask Queue", "this queue", named=False) == first  # same id words
    assert canon.resolve("new:microtask_queue", "it", named=False) == first
    (entry,) = canon.new_concepts()
    assert entry.label == "the microtask queue"


def test_pronouns_are_never_learned_as_names() -> None:
    canon = Canonicalizer()
    a = canon.resolve("new:heap", "it", named=False)
    b = canon.resolve("new:stack", "it", named=False)
    assert (a, b) == ("new:heap", "new:stack")


def test_russian_case_forms_match() -> None:
    canon = Canonicalizer(VOCABULARY)
    for surface in ("корзина", "корзину", "корзины", "корзиной"):
        assert canon.resolve("new:basket", surface) == "bucket"
    assert match_key("Хеш-функцию") == match_key("хеш-функция")


def test_snake_id() -> None:
    assert snake_id("Hash Function") == "hash_function"
    assert snake_id("хеш-функция") == "khesh_funktsiya"
    assert snake_id("2PC") == "c_2pc"
    assert snake_id("!!") == "concept"


def test_extraction_canonicalises_everything() -> None:
    canon = Canonicalizer(VOCABULARY)
    extraction = canon.extraction(
        {
            "role": "claim",
            "introduced": [{"concept": "new:microtask", "surface": "microtasks", "named": True}],
            "used": [
                {"concept": "event_loop", "surface": "this mechanism", "named": True},
                {"concept": "loop", "surface": "the loop", "named": True},  # duplicate
                {"concept": "callback", "surface": "callbacks", "named": False},
            ],
            "prerequisites": [
                {"concept": "callback", "proposition": " Callbacks wait. ", "stated_in_text": 0}
            ],
            "questions_opened": [{"text": "Why?"}, {"text": "  "}],
            "questions_closed": ["s1.q1", "s9.q9", "s1.q1"],
            "misconceptions": [
                {"id": "m1", "relation": "addresses"},
                {"id": "m1", "relation": "contradicts"},
                {"id": "unknown", "relation": "contradicts"},
            ],
            "claims": ["Microtasks run first.", " "],
        },
        sentence_id="s4",
        open_questions={"s1.q1"},
        watch_list={"m1"},
    )
    assert extraction.concept_ids() == ["new:microtask", "event_loop", "callback"]
    # named is checked in code: "this mechanism" does not name the event loop, "callbacks" does
    assert [r.named for r in extraction.used] == [False, True]
    assert extraction.prerequisites[0].proposition == "Callbacks wait."
    assert [(q.id, q.text) for q in extraction.questions_opened] == [("s4.q1", "Why?")]
    assert extraction.questions_closed == ["s1.q1"]
    assert [(m.id, m.relation) for m in extraction.misconceptions] == [("m1", "addresses")]
    assert extraction.claims == ["Microtasks run first."]


def test_unknown_role_becomes_none() -> None:
    assert (
        Canonicalizer()
        .extraction({"role": "poem"}, sentence_id="s1", open_questions=set(), watch_list=set())
        .role
        is None
    )


def test_invalid_identifiers_do_not_share_knowledge_across_named_objects():
    can = Canonicalizer(())
    assert can.resolve("", "spindle") != can.resolve("???", "housing")
    facts = can.extraction(
        {"used": [{"concept": "!!!", "surface": "it", "named": False}]},
        sentence_id="s1",
        open_questions=set(),
        watch_list=set(),
    )
    assert facts.used == []
