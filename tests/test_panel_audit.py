from dataclasses import replace

import pytest

from scripts.panel_audit import ROOT, Row, archived, audit, check, main, reproduce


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
    assert result["warnings"] == ["fixed target line", "label-like filename or ID"]
    assert result["status"] == "pass"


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


def test_profile_shortcut_with_minority_positives():
    rows = [
        Row(f"g{t}", f"Topic {t} version {v}", pr == "novice" and y == "1", profile=pr)
        for t, labels in enumerate(["1000", "0111", "0101", "1010", "1100", "0011"])
        for v, y in enumerate(labels)
        for pr in ("novice", "expert")
    ]
    result = audit(rows)
    assert result["status"] == "review"
    assert "profile" in result["review"]
    assert result["controls"]["profile"]["balanced_accuracy"] == pytest.approx(5 / 6)


def test_paired_order_is_an_exposure_warning():
    rows = [Row(str(g), f"Item {g} variation {i}", bool(i)) for g in range(6) for i in range(2)]
    result = check(rows, 10)
    assert result["warnings"] == ["fixed positive count", "order"]
    assert result["status"] == "pass"
    assert result["combined_shuffle"] == {"at_least": 10, "trials": 10, "seed": 434}


@pytest.mark.parametrize("raw", ["{", "{}", '[{"group": 1, "positive": true,"text":"x"}]'])
def test_invalid_input_is_not_review(tmp_path, monkeypatch, raw):
    path = tmp_path / "panel.json"
    path.write_text(raw)
    monkeypatch.setattr("sys.argv", ["panel_audit", str(path)])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
