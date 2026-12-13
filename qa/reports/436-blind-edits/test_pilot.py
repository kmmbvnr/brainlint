"""Network-free checks for the frozen #436 instrument."""

import pytest
from score_pilot import replay, summarize, verdict


def test_controls():
    arms = replay()["arms"]
    assert arms["restore"]["useful_recall"]["value"] == 1
    assert arms["damage"]["useful_recall"]["value"] == 0
    assert arms["damage"]["harmful"] == 2
    assert arms["silent"]["silent_misses"] == 2
    assert arms["silent"]["useful_share"]["value"] is None
    assert arms["clear-only"]["useful_recall"]["value"] is None
    for case in ("orbit", "index"):
        assert arms["ordered"]["first"][case] == {"first_useful": 2, "prior_harm": 1}


def test_uncertainty_is_not_silence():
    result = summarize(["orbit"], ["restore-en"], {"restore-en": "uncertain"})
    assert result["useful_recall"] is None
    assert result["unresolved_needs"] == 1
    assert result["unjudged"] == 1
    assert result["misses"] == result["silent_misses"] == 0


@pytest.mark.parametrize(
    ("value", "expected"), [("yes", "harmful"), ("no", "useful"), ("uncertain", "uncertain")]
)
def test_harm_veto(value, expected):
    assert verdict(["yes"] * 4 + [value]) == expected
