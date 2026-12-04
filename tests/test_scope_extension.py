"""Original controls for predicting an output beyond an explicit calibration."""

import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("conclusion", "warn"),
    [
        ("Use the response curve to predict the output at any load.", True),
        ("The response curve predicts the output for all loads within this range.", False),
        ("Can the response curve predict the output at any load?", False),
        ("The response curve cannot predict the output at every load.", False),
        ("The label is visible at any load.", False),
    ],
)
def test_range_extension_distinguishes_prediction_from_qualification(conclusion, warn):
    bound = "At low loads the indicator follows a response curve."
    rows = [
        (
            bound,
            {"role": "claim", "introduced": [{"concept": "curve", "surface": "response curve"}]},
        ),
        (
            conclusion,
            {"role": "claim", "used": [{"concept": "curve", "surface": "response curve"}]},
        ),
    ]
    alarms = [
        d for d in evaluate(rows).diagnostics if d.metrics.get("variant") == "scope_extension"
    ]
    assert bool(alarms) == warn
    if warn:
        assert alarms[0].line == 3
        assert alarms[0].metrics["related"] == ["s1"]
        assert "At low loads" in alarms[0].message


@pytest.mark.parametrize(("value", "warn"), [(16, True), (8, False)])
def test_numeric_extension_requires_comparable_units(value, warn):
    rows = [
        (
            "From 2 to 10 cm the strip follows this curve.",
            {"role": "claim", "introduced": [{"concept": "curve", "surface": "curve"}]},
        ),
        (
            f"The curve predicts the mark at {value} cm.",
            {"role": "claim", "used": [{"concept": "curve", "surface": "curve"}]},
        ),
    ]
    assert (
        any(d.metrics.get("variant") == "scope_extension" for d in evaluate(rows).diagnostics)
        == warn
    )
