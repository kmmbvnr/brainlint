import json

import pytest
import yaml

from tests.test_golden_fixtures import FIXTURES, GOLDEN
from tests.test_rule_decider import evaluate


@pytest.mark.parametrize("mode", ["untyped_legacy", "grounded_answer", "unexplained"])
def test_neutral_fifth_sentence_keeps_the_explained_heading_closed(mode):
    name = "en-10-question-heading"
    case = yaml.safe_load((GOLDEN / f"{name}.yaml").read_text())
    data = json.loads((FIXTURES / f"{name}.json").read_text())
    rows = [(r["text"], dict(r["extraction"])) for r in data["extractions"]]
    heading = next(
        s for s in (GOLDEN / case["text"]).read_text().splitlines() if s.startswith("##")
    )
    rows.append(("You can see both parents in the log.", {"role": "claim"}))
    settings = {"concepts": case["concepts"], "personas": case["personas"]}

    if mode == "untyped_legacy":
        # Legacy extract-v2 record carries no explicit answer evidence for heading-1,
        # so deterministic code preserves uncertainty rather than guessing closure.
        result = evaluate(rows, heading=heading + "\n\n", overrides=settings)
        assert "heading-1" not in result.analysis.steps[2].extraction.questions_closed
        assert any(d.rule_id == "QUD002" for d in result.diagnostics)
        return

    if mode == "grounded_answer":
        rows[2] = (
            rows[2][0],
            {
                **rows[2][1],
                "answers": [
                    {
                        "question_id": "heading-1",
                        "evidence": ("so it joins them with a new commit that has two parents"),
                    }
                ],
            },
        )
        result = evaluate(rows, heading=heading + "\n\n", overrides=settings)
        assert "heading-1" in result.analysis.steps[2].extraction.questions_closed
        assert not any(d.rule_id == "QUD002" for d in result.diagnostics)
        return

    # Same proposed outcome and cause words, but the reader only learns what appears in the log.
    rows[2] = (
        "Diverged histories appear beside a merge commit in the log.",
        {
            "role": "claim",
            "used": [{"concept": "merge_commit", "surface": "a merge commit"}],
            "claims": ["The log shows a merge commit."],
            "answers": [],
        },
    )
    result = evaluate(rows, heading=heading + "\n\n", overrides=settings)
    assert any(d.rule_id == "QUD002" for d in result.diagnostics)
