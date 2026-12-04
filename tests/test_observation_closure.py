import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("question", "answer", "closed"),
    [
        ("How can I tell the filter is blocked?", "Blockage means the filter resists flow.", False),
        (
            "How can I tell the filter is blocked?",
            "A red indicator means the filter is blocked.",
            True,
        ),
        (
            "How can I tell the filter is blocked?",
            "A blue indicator shows when the door is open.",
            False,
        ),
        ("What does blockage mean?", "Blockage means the filter resists flow.", True),
        ("Как определить, что фильтр забит?", "Индикатор мигает, если фильтр забит.", True),
    ],
)
def test_definition_answers_requested_information(question, answer, closed):
    result = evaluate(
        [
            (
                question,
                {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]},
            ),
            (answer, {"role": "definition", "questions_closed": ["q"]}),
        ]
    )
    assert (not result.analysis.reader_outcomes[0]["open_questions"]) is closed
