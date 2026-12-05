"""Recompute primary scores and separate gate errors from downstream advice errors."""

import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def score():
    data = json.loads(gzip.decompress((ROOT / "evidence.json.gz").read_bytes()))
    key = json.loads((ROOT / "qa-key.json").read_text())
    blind = json.loads((ROOT / "qa-scores.json").read_text())
    aggregates = defaultdict(Counter)
    family = defaultdict(Counter)
    loss = []
    gained = []
    role_table = defaultdict(Counter)
    missed = defaultdict(list)
    for k, reading in data["cases"].items():
        stem, reader = k.rsplit("-", 1)
        gold = key[k]
        labels = data["mapping"][k]
        arms = {arm: blind[k][label] for label, arm in labels.items()}
        for arm, s in arms.items():
            agg = aggregates[arm]
            for field in (
                "first_correct",
                "complete_correct",
                "correct_target_edit",
                "correct_target_after_wrong_first",
                "premise_interruptions",
            ):
                agg[field] += s[field]
            agg[gold["action"] + "_first"] += s["first_correct"]
            agg["harmful"] += sum(e["outcome"] == "harmful rationalization" for e in s["edits"])
            agg["incorrect_edits"] += sum(e["outcome"] != "exact" for e in s["edits"])
            agg["early_premise_edits_on_action_cases"] += sum(
                e["outcome"] == "premise interruption"
                and gold["line"] is not None
                and e["line"] < gold["line"]
                for e in s["edits"]
            )
            family[data["manifest"]["cases"][stem]["family"]][arm] += s["first_correct"]
        if arms["warrant"]["correct_target_edit"] and not arms["gated"]["correct_target_edit"]:
            loss.append(k)
        if arms["gated"]["first_correct"] and not arms["warrant"]["first_correct"]:
            gained.append(k)
        if gold["line"] and not arms["gated"]["correct_target_edit"]:
            passed = reading["rows"][gold["line"] - 1]["pass"]
            why = (
                "passed but downstream missed"
                if passed
                else ("suppressed useful edit" if k in loss else "both missed")
            )
            missed[why].append(k)
        if reader == "novice":
            for row, role in zip(reading["rows"], gold["roles"], strict=True):
                role_table[role]["pass" if row["pass"] else "suppress"] += 1
    return {
        "counts": dict(aggregates),
        "family_first": dict(family),
        "lost_target_edits": loss,
        "new_correct_first": gained,
        "gated_misses": dict(missed),
        "roles_across_61_lines": dict(role_table),
    }


if __name__ == "__main__":
    print(json.dumps(score(), indent=2))
