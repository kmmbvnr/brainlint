from tests.test_rule_decider import evaluate


def test_equivalence_preserves_scope_and_anchors():
    question = "What makes the float jam under load?"
    rows = [
        (question, {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]}),
        ("The frame bends under load.", {"role": "mechanism", "questions_closed": ["q"]}),
    ]
    for heading, equivalent in [
        ("Why does the float stick under load?", True),
        ("Why does the float stick at rest?", False),
    ]:
        model = evaluate(rows, heading=f"# {heading}\n\n").analysis.reader_outcomes[0]
        assert bool(model["open_questions"]) != equivalent
        links = [event for event in model["history"] if event["kind"].startswith("equivalent")]
        if equivalent:
            assert links[0]["heading_line"] == 1 and links[0]["line"] == 3
            assert links[1]["line"] == 5
        else:
            assert not links
