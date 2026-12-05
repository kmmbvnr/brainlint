"""Reporting of independent terminology and inference needs on the same first use."""

from brainlint.report import format_explain, format_text
from tests.test_rule_decider import evaluate

CLAIM = "The card displays a zinn, so the order is complete."
PREMISE = "Both reviews must be signed before the order is complete."


def report(later=None, *, combined=False, same_need=False):
    readers = [
        {
            "id": "target",
            "stereotype": "new staff",
            "load_ceiling": 4,
            "informativeness_floor": 0,
            "overlay": {"symbol": 0, "policy": 0},
        }
    ]
    if combined:
        readers.append(readers[0] | {"id": "staff", "overlay": {"symbol": 3, "policy": 0}})
    rows = [
        (
            CLAIM,
            {
                "role": "claim",
                "claims": [CLAIM],
                "used": [{"concept": "symbol", "surface": "zinn"}],
                "prerequisites": [
                    {
                        "concept": "symbol" if same_need else "policy",
                        "stated_in_text": False,
                        "proposition": PREMISE,
                    }
                ],
            },
        )
    ]
    if later:
        rows.append(later)
    return evaluate(
        rows,
        overrides={
            "personas": readers,
            "concepts": {"symbol": "zinn", "policy": "completion policy"},
        },
    )


def test_two_unmet_needs_with_independent_priors():
    r = report()
    (diagnostic,) = r.diagnostics
    assert diagnostic.line == 1
    for output in (format_text([r]), " ".join(format_explain([r]).split())):
        assert "Define the term" in output and PREMISE.rstrip(".") in output
    assert "additional_edits" not in report(same_need=True).diagnostics[0].metrics


def test_a_definition_in_another_context_is_only_a_source_to_compare():
    other = "In the visitors' book, a zinn denotes an overnight stay."
    r = report(
        (
            other,
            {
                "role": "definition",
                "claims": [other],
                "introduced": [{"concept": "symbol", "surface": "zinn"}],
            },
        )
    )
    (diagnostic,) = r.diagnostics
    (addition,) = diagnostic.metrics["additional_edits"]
    assert addition["source_line"] == 3 and addition["detail"] == other
    start, end = addition["source_span"]
    assert r.source_text[start:end] == other
    assert "identify what" in diagnostic.message and "move" not in diagnostic.message
    assert "Compare its use on line 3" in diagnostic.message


def test_shared_causal_edit_is_presented_once_across_reader_profiles():
    r = report(
        (
            PREMISE,
            {
                "role": "claim",
                "claims": [PREMISE],
                "repairs": [{"earlier": "s1", "premise": PREMISE, "evidence": PREMISE}],
            },
        ),
        combined=True,
    )
    output = format_text([r])
    assert output.count("move the explanation from line 3") == 1
    reasons, definitions = r.diagnostics
    assert set(reasons.metrics["personas"]) == {"target", "staff"}
    assert definitions.metrics["personas"] == ["target"]
