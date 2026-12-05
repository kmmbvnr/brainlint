import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    "heading,equivalent",
    [
        pytest.param(
            "Why does the float stick under load?",
            True,
            marks=pytest.mark.xfail(
                strict=True, reason="#269: no supplied link equates the paraphrased predicates"
            ),
        ),
        ("Why does the float stick at rest?", False),
    ],
)
def test_equivalence_preserves_scope_and_anchors(heading, equivalent):
    question = "What makes the float jam under load?"
    rows = [
        (question, {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]}),
        ("The frame bends under load.", {"role": "mechanism", "questions_closed": ["q"]}),
    ]
    model = evaluate(rows, heading=f"# {heading}\n\n").analysis.reader_outcomes[0]
    assert bool(model["open_questions"]) != equivalent
    links = [event for event in model["history"] if event["kind"].startswith("equivalent")]
    if equivalent:
        assert links[0]["heading_line"] == 1 and links[0]["line"] == 3
        assert links[1]["line"] == 5
    else:
        assert not links


def test_negative_expectation_is_distinct_from_expecting_failure():
    heading = "Why do we expect the pump not to start?"
    question = "Why do we not expect the pump to start?"
    rows = [
        (question, {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]}),
        (
            "We have no information about the power supply.",
            {"role": "claim", "questions_closed": ["q"]},
        ),
    ]
    model = evaluate(rows, heading=f"# {heading}\n\n").analysis.reader_outcomes[0]
    assert [q["text"] for q in model["open_questions"]] == [heading]
    assert not any(e["kind"].startswith("equivalent") for e in model["history"])
