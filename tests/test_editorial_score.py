import pytest

from tests.editorial_score import Mark, Review, ratio, score
from tests.replay_editorial import replay

# Independent readings. The second reader already knows why the glaze melts.
GAP = "The kiln warmed. Therefore the glaze flowed."
CLEAR = "The potter checking the glaze knows its melting point."
TERM = "Для отбора проб используйте аликвоту."
KEY = {GAP: [Mark(1, "LOD002")], CLEAR: [], TERM: [Mark(1, "LOD003")]}
SILENT = {case: {"line": 0} for case in KEY}
HIT = {"rule_id": "LOD002", "line": 1}
GOOD = Review(True, True, False, 0)


def test_silence_and_zero_support():
    result = score(KEY, SILENT)
    assert result["abstentions"] == 3
    assert result["location_precision"] == result["helpful_share"] == ratio(0, 0)
    assert result["location_recall"] == result["useful_recall"] == ratio(0, 2)
    assert score({CLEAR: []}, {CLEAR: {"diagnostics": []}})["location_recall"] == ratio(0, 0)


def test_one_hit_and_indiscriminate_warnings():
    rows = SILENT | {GAP: {"diagnostics": [HIT]}}
    result = score(KEY, rows, {(GAP, 0): GOOD})
    assert result["useful_recall"] == ratio(1, 2)
    assert result["helpful_share"] == ratio(1, 1)
    result = score(KEY, {case: {"diagnostics": [HIT]} for case in KEY})
    assert result["location_precision"] == ratio(2, 3)
    assert result["rule_precision"] == ratio(1, 3)
    assert result["unjudged"] == 3
    assert result["useful_recall"] is None


def test_duplicates_and_wrong_reader():
    rows = SILENT | {GAP: {"diagnostics": [HIT, HIT]}, CLEAR: {"diagnostics": [HIT]}}
    result = score(KEY, rows, {(GAP, 0): GOOD, (GAP, 1): GOOD})
    assert result["location_precision"] == result["rule_precision"] == ratio(1, 3)
    assert result["helpful_share"] == ratio(1, 2)
    assert result["unjudged"] == 1
    assert score(KEY, SILENT | {CLEAR: {"diagnostics": [HIT]}})["rule_recall"] == ratio(0, 2)


@pytest.mark.parametrize(
    "review",
    [Review(False, True, False, 0), Review(True, True, True, 0), Review(True, False, False, 0)],
)
def test_location_does_not_certify_advice(review):
    rows = SILENT | {TERM: {"line": 1, "edit": "Добавьте неподтверждённый объём."}}
    result = score(KEY, rows, {(TERM, 0): review})
    assert result["location_precision"] == ratio(1, 1)
    assert result["rule_precision"] == ratio(0, 0)
    assert result["rule_recall"] is None
    assert result["helpful_share"] == ratio(0, 1)
    assert result["harmful"] == ratio(int(review.harmful), 1)
    assert result["reason_correct"] == ratio(int(review.reason_correct), 1)


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {},
        {"line": -1},
        {"line": True},
        {"diagnostics": [{}]},
        {"line": 0, "abstained_error": True},
        {"line": "1"},
    ],
)
def test_incomplete_runs(bad):
    result = score(KEY, {CLEAR: {"line": 0}, TERM: bad})
    assert result["missing"] == result["invalid"] == result["abstentions"] == 1
    assert result["all_marks"] == 2
    assert result["location_recall"] == ratio(0, 0)


def test_bad_join():
    with pytest.raises(ValueError, match="Unexpected cases"):
        score(KEY, {"extra": {"line": 1}})
    with pytest.raises(ValueError, match="Unmatched reviews"):
        score(KEY, SILENT, {(TERM, 0): GOOD})


def test_archived_comparison():
    runs = [*replay(359), *replay(425)]
    assert len(runs) == 18
    assert all(r["helpful_share"]["value"] is None and r["invalid"] == 0 for r in runs)
    assert sum(r["unrecoverable_findings"] for r in runs) == 7
    second = next(r for r in runs if r["arm"] == "brainlint_luna" and r["pass"] == 2)
    assert second["legacy_precision"] == 0.6
    assert second["location_precision"] == ratio(6, 10)
    assert second["rule_precision"] == ratio(5, 10)
    assert all(r["legacy_helpful_share"] == 1 for r in runs if r["arm"] == "arm1_argfree_legacy")
