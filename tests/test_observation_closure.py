import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("question", "answer", "closed"),
    [
        ("How can I tell the filter is blocked?", "Blockage means the filter resists flow.", False),
        pytest.param(
            "How can I tell the filter is blocked?",
            "A red indicator means the filter is blocked.",
            True,
            marks=pytest.mark.xfail(
                strict=True, reason="#269: legacy record has no quoted question-to-answer link"
            ),
        ),
        (
            "How can I tell the filter is blocked?",
            "A blue indicator shows when the door is open.",
            False,
        ),
        pytest.param(
            "What does blockage mean?",
            "Blockage means the filter resists flow.",
            True,
            marks=pytest.mark.xfail(
                strict=True, reason="#269: legacy record has no grounded subject or relation"
            ),
        ),
        pytest.param(
            "Как определить, что фильтр забит?",
            "Индикатор мигает, если фильтр забит.",
            True,
            marks=pytest.mark.xfail(
                strict=True, reason="#269: legacy record has no grounded subject or relation"
            ),
        ),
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


@pytest.mark.parametrize(
    ("answer", "closed"),
    [
        ("The tray light flashes when the room door opens.", False),
        pytest.param(
            "A yellow light flashes only when the tray is seated.",
            True,
            marks=pytest.mark.xfail(
                strict=True, reason="#269: legacy record has no grounded subject or relation"
            ),
        ),
    ],
)
def test_carrier_of_indicator_is_distinct_from_indicated_condition(answer, closed):
    question = "How can we tell whether the tray is seated?"
    result = evaluate(
        [
            ("The tray slides into the cabinet.", {"role": "claim"}),
            ("Its rear stop is concealed.", {"role": "claim"}),
            ("The cabinet stays shut.", {"role": "claim"}),
            (
                question,
                {"role": "open_question", "questions_opened": [{"id": "s4.q1", "text": question}]},
            ),
            (answer, {"role": "claim", "questions_closed": ["s4.q1"]}),
        ]
    )
    assert (not result.analysis.reader_outcomes[0]["open_questions"]) is closed
    assert [d.line for d in result.diagnostics if d.rule_id == "QUD002"] == ([] if closed else [7])
