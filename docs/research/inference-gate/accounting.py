"""Reconstruct study spend, conditional execution and the previously scored sanity check."""

import gzip
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "warrant-first"


def read_gz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def accounting(data):
    ledger = data["ledger"]
    result = {}
    for label in ("cli", "fresh:gate", "fresh:warrant", "retro:gate"):
        rows = [r for r in ledger if r["label"].split("/")[0] == label]
        result[label] = {
            "requests": len(rows),
            "usd": sum(r["usd"] for r in rows),
            "provider_seconds": sum(r.get("seconds", 0) for r in rows),
        }
    passed = {
        f"fresh:warrant/{k}/{r['line']}"
        for k, item in data["cases"].items()
        for r in item["rows"]
        if r["pass"]
    }
    retained = [r for r in ledger if r["label"] in passed]
    result["conditional_downstream"] = {
        "requests": len(retained),
        "usd": sum(r["usd"] for r in retained),
    }
    result["conditional_with_gate_usd"] = (
        result["fresh:gate"]["usd"] + result["conditional_downstream"]["usd"]
    )
    return result


def retrospective(data):
    prior = read_gz(OLD / "evidence.json.gz")
    key = json.loads((OLD / "qa-key.json").read_text())
    scores = json.loads((OLD / "qa-scores.json").read_text())
    counts = Counter()
    for k, rows in data["retro"].items():
        expected = key[k]
        label = next(name for name, arm in prior["assignment"][k].items() if arm == "warrant")
        old = scores[k][label]
        passed = {r["line"] for r in rows if r["pass"]}
        remaining_false = [n for n in old["false_edit_lines"] if n in passed]
        missing = [n for n in old["unavailable"] if n in passed]
        target = expected["line"]
        correct = old["target_correct"] and target in passed
        if target is None:
            exact = not remaining_false and not missing
        else:
            exact = correct and not any(n < target for n in remaining_false + missing)
        counts["readings"] += 1
        counts["old_exact"] += old["exact"]
        counts["gated_exact"] += exact
        counts["old_false_edits"] += len(old["false_edit_lines"])
        counts["gated_false_edits"] += len(remaining_false)
        counts["old_correct_required_targets"] += old["target_correct"]
        counts["gated_correct_required_targets"] += correct
        counts["new_exact"] += bool(exact and not old["exact"])
        counts["lost_exact"] += bool(old["exact"] and not exact)
        counts["gated_correct_silences"] += bool(exact and target is None)
    return dict(counts)


if __name__ == "__main__":
    data = read_gz(ROOT / "evidence.json.gz")
    print(json.dumps({"cost": accounting(data), "retrospective": retrospective(data)}, indent=2))
