"""Extractive alternatives. Rank only claims known before the query."""

import json
import re
import sys
from pathlib import Path


def words(text):
    return set(re.findall(r"[^\W_]+", text.casefold()))


def select(rows, query):
    target = words(query)
    latest = {}
    matches = []
    for position, row in enumerate(rows):
        latest[row["section"]] = position
        tokens = words(row["text"])
        common = len(tokens & target)
        if common:
            matches.append((common / len(tokens | target), position))
    return {
        "all": list(rows),
        "section": [rows[i] for i in sorted(latest.values(), reverse=True)[:4]],
        "retrieval": [rows[i] for _, i in sorted(matches, reverse=True)[:4]],
    }


if __name__ == "__main__":
    results = {}
    for key, case in json.loads(Path(sys.argv[1]).read_bytes()).items():
        arms = select(case["claims"], case["query"])
        results[key] = {
            name: [{"id": r["id"], "start": r["start"], "end": r["end"]} for r in rows]
            for name, rows in arms.items()
        }
    Path(sys.argv[2]).write_text(json.dumps(results, sort_keys=True) + "\n")
