import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("heading", "equivalent_to", "equivalent"),
    [
        ("Why does the float stick under load?", None, False),
        ("Why does the float stick under load?", "heading-1", True),
        ("Why does the float stick at rest?", None, False),
    ],
)
def test_equivalence_preserves_scope_and_anchors(heading, equivalent_to, equivalent):
    question = "What makes the float jam under load?"
    opened = {"id": "q", "text": question}
    if equivalent_to:
        opened["equivalent_to"] = equivalent_to
    rows = [
        (question, {"role": "open_question", "questions_opened": [opened]}),
        (
            "The frame bends under load.",
            {
                "role": "mechanism",
                "answers": [{"question_id": "q", "evidence": "The frame bends under load."}],
            },
        ),
    ]
    model = evaluate(rows, heading=f"# {heading}\n\n").analysis.reader_outcomes[0]
    assert bool(model["open_questions"]) != equivalent
    links = [event for event in model["history"] if event["kind"].startswith("equivalent")]
    if equivalent:
        assert links[0]["heading_line"] == 1 and links[0]["line"] == 3
        assert links[1]["line"] == 5
    else:
        assert not links


@pytest.mark.parametrize("grounded", [False, True])
def test_negative_expectation_is_distinct_from_expecting_failure(grounded):
    heading = "Why do we expect the pump not to start?"
    question = "Why do we not expect the pump to start?"
    answer = "We have no information about the power supply."
    closure = (
        {"role": "claim", "answers": [{"question_id": "q", "evidence": answer}]}
        if grounded
        else {"role": "claim", "questions_closed": ["q"]}
    )
    rows = [
        (question, {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]}),
        (answer, closure),
    ]
    model = evaluate(rows, heading=f"# {heading}\n\n").analysis.reader_outcomes[0]
    assert not any(e["kind"].startswith("equivalent") for e in model["history"])
    if grounded:
        assert [q["text"] for q in model["open_questions"]] == [heading]
    else:
        assert [q["text"] for q in model["open_questions"]] == [heading, question]


@pytest.mark.parametrize(
    ("lang", "heading", "paraphrase", "answer", "equivalent_to", "closed"),
    [
        (
            "en",
            "Why does the sensor drift in humid air?",
            "What causes the sensor reading to wander in moisture?",
            "Condensation alters the dielectric constant.",
            "heading-1",
            True,
        ),
        (
            "en",
            "Why does the sensor drift in humid air?",
            "What causes the sensor reading to wander in moisture?",
            "Condensation alters the dielectric constant.",
            "missing-id",
            False,
        ),
        (
            "ru",
            "Почему датчик дрейфует при высокой влажности?",
            "Отчего показания датчика уходят в сыром воздухе?",
            "Конденсат меняет диэлектрическую проницаемость.",
            "heading-1",
            True,
        ),
    ],
)
def test_independent_typed_question_equivalence(
    lang, heading, paraphrase, answer, equivalent_to, closed
):
    rows = [
        (
            paraphrase,
            {
                "role": "open_question",
                "questions_opened": [
                    {"id": "q1", "text": paraphrase, "equivalent_to": equivalent_to}
                ],
            },
        ),
        (
            answer,
            {"role": "mechanism", "answers": [{"question_id": "q1", "evidence": answer}]},
        ),
    ]
    model = evaluate(
        rows, heading=f"## {heading}\n\n", overrides={"lang": lang}
    ).analysis.reader_outcomes[0]
    assert (not model["open_questions"]) is closed
