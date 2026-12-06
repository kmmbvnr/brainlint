import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("heading", "equivalent"),
    [
        ("Why does the float stick under load?", False),
        ("Why does the float stick at rest?", False),
    ],
)
def test_equivalence_preserves_scope_and_anchors(heading, equivalent):
    """Legacy decider: code does not equate lexical paraphrases (stick vs jam) without synonyms."""
    question = "What makes the float jam under load?"
    rows = [
        (question, {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]}),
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
