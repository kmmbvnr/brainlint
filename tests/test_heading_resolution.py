import json

import pytest
import yaml

from tests.test_golden_fixtures import FIXTURES, GOLDEN
from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    "explained",
    [
        False,
        pytest.param(
            True,
            marks=pytest.mark.xfail(
                strict=True,
                reason="#365 (legacy code, orig #308): missing explicit closure on heading answer",
            ),
        ),
    ],
)
def test_neutral_fifth_sentence_keeps_the_explained_heading_closed(explained):
    name = "en-10-question-heading"
    case = yaml.safe_load((GOLDEN / f"{name}.yaml").read_text())
    data = json.loads((FIXTURES / f"{name}.json").read_text())
    rows = [(r["text"], r["extraction"]) for r in data["extractions"]]
    heading = next(
        s for s in (GOLDEN / case["text"]).read_text().splitlines() if s.startswith("##")
    )
    rows.append(("You can see both parents in the log.", {"role": "claim"}))
    settings = {"concepts": case["concepts"], "personas": case["personas"]}
    result = evaluate(rows, heading=heading + "\n\n", overrides=settings)
    if explained:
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
        },
    )
    result = evaluate(rows, heading=heading + "\n\n", overrides=settings)
    assert any(d.rule_id == "QUD002" for d in result.diagnostics)
