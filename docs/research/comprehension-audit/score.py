"""Score the frozen task positions, counting paired readers separately."""

import json
from pathlib import Path

rows = [
    json.loads(line) for line in Path(__file__).with_name("results.jsonl").read_text().splitlines()
]
for evidence in ("supplied", "ordinary_extraction"):
    for policy in ("prior_only", "shipped", "qualified"):
        correct = gaps = warnings = false_warnings = repairs = 0
        for row in rows:
            if row["evidence"] != evidence or row["policy"] != (
                "shipped" if policy == "prior_only" else policy
            ):
                continue
            start = 5 if row["topic"] == "round_up" else 1
            target_line = start if row["order"] == "absent" else start + 2
            for reader, trace in row["trace"].items():
                ready = reader == "experienced" or row["order"] == "worked"
                predicted = (
                    reader == "experienced" if policy == "prior_only" else trace["entry_level"] >= 2
                )
                correct += predicted == ready
                if policy == "prior_only":
                    continue
                target_gap = any(
                    kind == "gap" and line == target_line for kind, line, *_ in trace["history"]
                )
                target_warning = ["LOD002", target_line, 1] in trace["warnings"]
                gaps += not ready and target_gap
                warnings += not ready and target_warning
                false_warnings += ready and target_warning
                if reader == "novice" and row["order"] == "late":
                    target_id = f"s{(target_line + 1) // 2}"
                    repairs += any(
                        kind == "repair" and earlier == target_id
                        for kind, _, earlier, _ in trace["history"]
                    )
        print(evidence, policy, f"task-entry agreement {correct}/16", end="")
        if policy != "prior_only":
            print(
                f", historical gaps {gaps}/6, displayed {warnings}/6"
                f", false {false_warnings}/10, repairs {repairs}/2",
                end="",
            )
        print()
