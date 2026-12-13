from dataclasses import replace

import pytest

from scripts.panel_audit import ROOT, Row, archived, audit, reproduce


def balanced():
    # Vary the number and order of positives independently of reader and length.
    return [
        Row(str(group), f"Topic {group} version {i}", label == "1", position=i + 1)
        for group, labels in enumerate(["1000", "0111", "0101", "1010", "1100", "0011"])
        for i, label in enumerate(labels)
    ]


def test_preflight():
    rows = balanced()
    assert audit(rows)["status"] == "pass"
    biased = [replace(r, text=r.text + " extra words" if r.positive else r.text) for r in rows]
    report = audit(biased)
    assert report["status"] == "review"
    assert "length" in report["review"]
    assert report["controls"]["length"]["correct"] == len(rows)


def test_answer_metadata_never_enters_predictions():
    rows = balanced()
    leaked = [
        replace(
            r,
            filename="positive.txt" if r.positive else "control.txt",
            line=3 if r.positive else None,
        )
        for r in rows
    ]
    result = audit(leaked)
    assert result["controls"] == audit(rows)["controls"]
    assert result["review"] == ["fixed target line", "label-like filename or ID"]


def test_group_split_and_duplicates():
    rows = balanced()
    rows.append(Row("0", "Перевод того же источника", True, profile="expert"))
    rows.append(Row("1", "  перевод  того же источника ", False))
    report = audit(rows)
    assert report["folds"]["0"]["test"] == 5
    assert "same text across groups" in report["review"]
    with pytest.raises(ValueError):
        audit(rows[:4])
    assert "missing class" in audit([r for r in rows if r.positive])["review"]


def test_reproduction():
    results = reproduce()
    assert results["359"]["legacy"]["total_exact"] == 32
    corrected = results["359"]["corrected"]
    assert corrected["location_recall"]["numerator"] == 8
    assert corrected["rule_precision"]["value"] is None
    assert corrected["helpful_share"]["value"] is None
    assert results["426"]["shipped_correct"] == 44
    pos = results["426"]["position"]
    assert (pos["tp"], pos["tn"], pos["fp"], pos["fn"]) == (29, 17, 1, 1)
    panel = audit(list(archived(ROOT / "red001-argument-free")))
    assert panel["target_lines"] == {3: 8}
    assert panel["controls"]["order"]["correct"] == 24
