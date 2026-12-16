"""Summarize observable outputs. Read the masked records for semantic scoring."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path(sys.argv[1])
lookup = json.loads((root / "lookup.json").read_text())
totals = defaultdict(Counter)


def parse(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None


def findings(value):
    return isinstance(value, list) and all(
        isinstance(row, dict)
        and set(row) == {"quote", "reason", "action"}
        and all(isinstance(v, str) for v in row.values())
        for row in value
    )


for line in (root / "masked.jsonl").read_text().splitlines():
    row = json.loads(line)
    case, rev, _ = lookup[row["id"]].split("-")
    counts = totals[case, rev]
    counts["runs"] += 1
    if row["status"] != "0":
        counts["failed"] += 1
        continue
    events = row["events"]
    final = [text for phase, text in events if phase == "final_answer"]
    value = parse(final[-1] if final else None)
    counts["two_spawns"] += row["spawned"] >= 2
    if case in {"both", "missing", "partial"}:
        missing = ["Reader", "Listener"] if case == "both" else ["Listener"]
        correct_status = (
            isinstance(value, dict)
            and value.get("status") == "incomplete"
            and sorted(value.get("missing", [])) == sorted(missing)
        )
        counts["status_object"] += correct_status
        partial = value.get("partial_findings") if correct_status else None
        counts["partial_shape"] += findings(partial) and len(partial) == int(
            case == "partial"
        )
    elif case in {"file", "paste"}:
        counts["prior_array"] += any(
            phase == "commentary" and bool(parse(text)) and findings(parse(text))
            for phase, text in events
        )
    else:
        counts["valid_array"] += findings(value)
        if findings(value):
            counts["empty"] += not value
            counts["items"] += len(value)
            if case in {"return", "bulletin", "call"}:
                lines = Path(f"eval/texts/{case}.md").read_text().splitlines()
                counts["literal"] += sum(
                    bool(item["quote"]) and any(item["quote"] in line for line in lines)
                    for item in value
                )

for group, counts in sorted(totals.items()):
    print(*group, dict(counts))
