"""Exploratory audit of why a withdrawn target is still silent."""

import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

from run453 import HERE, jobs, production

from brainlint.goals import DecisionsBackend


def audit(folder):
    out = defaultdict(Counter)
    original = DecisionsBackend.answers
    for name, c, _, _ in jobs():
        if not c["gap"]:
            continue
        row = json.loads((folder / f"{name}.json").read_text())
        rule = c["rule"]
        key = "procedural" if rule == "LOD002" and int(c["topic"]) < 8 else rule
        r = out[key]
        r["n"] += 1
        r["ordinary"] += rule in row["trace"][1]["signals"]
        if row["trace"][1]["withdrawn"].get(rule) != ["s3", "s4"]:
            continue
        r["later"] += 1
        checks = {}

        def observe(self, body, names, description, target=c, store=checks):
            v = original(self, body, names, description)
            p = json.loads(body["input"])
            if p.get("current_sentence") == target["lines"][1]:
                if p.get("candidate_finding", {}).get("rule") == target["rule"]:
                    store["gate"] = v
                if p.get("difficulty", {}).get("rule") == target["rule"]:
                    store["notice"] = v
            return v

        with tempfile.TemporaryDirectory() as d, patch.object(DecisionsBackend, "answers", observe):
            replay = production(None, c, Path(d), row["recording"])
        assert replay["notes"] == row["notes"]
        for k, p in checks["gate"].items():
            if k != "not_resolved_immediately" and (
                p is None or p < (0.30 if k == "genuine_blocker" else 0.50)
            ):
                r[k] += 1
        if "notice" in checks:
            r["eligible"] += 1
            if (checks["notice"]["interrupts"] or 0) < 0.7:
                r["low_interruption"] += 1
        for f in row["notes"]:
            if f["rule"] == rule and f["line"] == 2:
                r["shown"] += 1
                r["exact"] += f["later"] == c["repair"]
    return {k: dict(sorted(v.items())) for k, v in out.items()}


if __name__ == "__main__":
    print(json.dumps(audit(HERE / "raw"), sort_keys=True, indent=2))
