import pytest

from tests.test_rule_decider import evaluate


def test_equivalence_preserves_scope_and_anchors():
    """Without the removed equivalent_to field, a paraphrased question under a heading stays open
    (no hand-filled equivalence can drive closure grouping anymore)."""
    question = "What makes the float jam under load?"
    rows = [
        (
            "Why does the float stick under load?",
            {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]},
        ),
        (
            "The frame bends under load.",
            {
                "role": "mechanism",
                "answers": [{"question_id": "q", "evidence": "The frame bends under load."}],
            },
        ),
    ]
    model = evaluate(
        rows, heading="# Why does the float stick under load?\n\n"
    ).analysis.reader_outcomes[0]
    assert [q["text"] for q in model["open_questions"]] == ["Why does the float stick under load?"]
    assert not any(e["kind"].startswith("equivalent") for e in model["history"])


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


def test_independent_typed_question_equivalence():
    """Without the removed equivalent_to field, an open question under a heading stays open:
    no hand-filled equivalence can drive closure grouping anymore."""
    paraphrase = "What causes the sensor reading to wander in moisture?"
    answer = "Condensation alters the dielectric constant."
    rows = [
        (
            paraphrase,
            {"role": "open_question", "questions_opened": [{"id": "q1", "text": paraphrase}]},
        ),
        (
            answer,
            {"role": "mechanism", "answers": [{"question_id": "q1", "evidence": answer}]},
        ),
    ]
    model = evaluate(
        rows, heading="## Why does the sensor drift in humid air?\n\n"
    ).analysis.reader_outcomes[0]
    assert [q["text"] for q in model["open_questions"]] == [
        "Why does the sensor drift in humid air?"
    ]
    assert not any(e["kind"].startswith("equivalent") for e in model["history"])
