from collections import Counter
from types import SimpleNamespace

import pytest

from tests.d9_report import Coverage, protected_lines
from tests.quality_gate import d9_matches, luna_d9_metrics, measure

SOURCE = "The loom stopped. The thread snapped."
MARK = {"line": 1, "quote": "thread", "rule": "LOD002"}


@pytest.fixture
def document(tmp_path, monkeypatch):
    (tmp_path / "loom.md").write_text(SOURCE)
    monkeypatch.setitem(measure.__globals__, "CORPUS", tmp_path)
    return {"document": "loom.md", "marks": [MARK]}


def warning(rule="LOD002", quote="thread"):
    return dict(
        rule_id=rule,
        line=1,
        end_line=1,
        start=0,
        end=len(SOURCE),
        metrics={"evidence": {"learner": [{"quote": quote}]}},
    )


def test_joint_candidates_precede_assignment(document):
    warnings = [warning(quote="loom"), warning("REF001")]
    matched, _ = measure(document, warnings, [], enabled={"LOD002"})
    assert matched["rule_line"] == {1: 1}
    assert matched["overlap"] == {1: 2}
    assert matched["joint"] == {}
    matched, _ = measure(document, [*warnings, warning(), warning()], [], enabled={"LOD002"})
    assert matched["joint"] == {1: 3}
    document["marks"].append(MARK)
    matched, _ = measure(document, [warning()], [], enabled={"LOD002"})
    assert matched["joint"] == {1: 1}


def test_missing_quote_and_disabled_rule(document):
    matched, fallback = measure(document, [warning(quote="")], [], enabled={"LOD002"})
    assert fallback == [1]
    assert matched["overlap"] == {1: 1}
    assert not matched["joint"]
    matched, _ = measure(document, [warning()], [], enabled=set())
    assert not matched["joint"]
    assert "joint" not in measure(document, [warning()], [])[0]


def test_removing_a_match_cannot_prove_utility(document):
    cfg = SimpleNamespace(rules={"LOD002": SimpleNamespace(enabled=True)})
    for warnings in ([warning()], []):
        report = Coverage()
        report.metadata["loom.md"] = {"kind": "tutorial", "language": "en"}
        report.keeps["loom"] = "L1. Keep the cause."
        d9_matches(document, warnings, cfg, report)
        assert report.groups["Total"]["joint"] == len(warnings)
        assert report.groups["Total"]["protected"] == len(warnings)
        assert report.groups["Total"]["unjudged"] == len(warnings)
        assert "Volume alone cannot establish" in "\n".join(report.render("test"))
        assert "| unknown |" in report.documents[0]
    assert protected_lines("L19–21, 37. See L66.") == {19, 20, 21, 37}


def test_luna_coverage_reconciles(monkeypatch):
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    report = Coverage()
    counts = luna_d9_metrics(report)
    total = report.groups["Total"]
    assert total == report.groups["en"] + report.groups["ru"]
    assert total == report.groups["tutorial"] + report.groups["reviewer-guide"]
    by_rule = sum(report.rules.values(), Counter())
    for metric in ("marks", "eligible", "joint", "warnings", "fallback"):
        assert by_rule[metric] == total[metric]
    assert by_rule["rule_line"] == counts["exact"]
    assert by_rule["overlap"] == counts["overlaps"]
    assert total["marks"] == 34 and total["eligible"] == 24
    assert total["warnings"] == counts["warnings"] == total["unjudged"]
    assert report.rules["MIS001"]["marks"] == 0
    assert report.rules["LOD001"]["eligible"] == 0
    assert report.rules["none"]["marks"] == 2
    assert total["joint"] <= min(counts["exact"], counts["overlaps"])
