"""Read-only exploratory audit of candidate loss under the existing gate."""

import json
import os
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

from run458 import HERE, jobs, shipped

from brainlint.goals import DecisionsBackend
from brainlint.reader_decider import LunaDecider


def trace(c, row):
    selected = []
    candidates = []
    gates = {}
    stage = LunaDecider._call_stage2
    decide = LunaDecider.decide
    answers = DecisionsBackend.answers

    def call(self, payload, *args, **kwargs):
        selected.append(payload["current_sentence"])
        return stage(self, payload, *args, **kwargs)

    def step(self, *args, **kwargs):
        d = decide(self, *args, **kwargs)
        candidates.append([s.rule_id for s in d.candidates])
        return d

    def check(self, body, names, description):
        v = answers(self, body, names, description)
        p = json.loads(body["input"])
        if (
            p.get("candidate_finding", {}).get("rule") == c["rule"]
            and p["current_sentence"] == c["lines"][-1]
        ):
            gates.update(v)
        return v

    with (
        tempfile.TemporaryDirectory() as d,
        patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
        patch.object(LunaDecider, "decide", step),
        patch.object(LunaDecider, "_call_stage2", call),
        patch.object(DecisionsBackend, "answers", check),
    ):
        assert shipped(None, c, Path(d), row["recording"])["findings"] == row["findings"]
    found = c["rule"] in candidates[-1]
    hit = any(f["rule"] == c["rule"] and f["line"] == 2 for f in row["findings"])
    r = Counter(screen=c["lines"][-1] in selected, found=found, hit=hit)
    if c["rule"] == "MIS001" and found:
        p = gates["genuine_blocker"]
        q = gates["not_already_addressed"]
        assert hit == (p >= 0.50 and q >= 0.50)
        r["blocker_low"] = p < 0.50
        r["would_add"] = not hit and p >= 0.30 and q >= 0.50
    return r


def report(folder):
    groups = defaultdict(Counter)
    for name, c, a, _ in jobs():
        if a == "cli":
            row = json.loads((folder / f"{name}.json").read_text())
            groups[c["rule"], c["gap"]].update(trace(c, row))
    return groups


if __name__ == "__main__":
    for label, r in report(HERE / "raw").items():
        print(*label, dict(r))
