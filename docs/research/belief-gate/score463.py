"""Paired final verification on identical recordings, without changing production."""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from gate463 import SEEDS
from run463 import HERE, digest, encode, jobs, shipped, verify

# isort: split
from actions import proposal, ratings

from brainlint.goals import DecisionsBackend
from brainlint.reader_decider import LunaDecider


def replay(c, row, lower):
    screens = {}
    selected = []
    gates = {}
    stage = LunaDecider._call_stage2
    answers = DecisionsBackend.answers

    def call(self, payload, *args, **kw):
        selected.append(c["lines"].index(payload["current_sentence"]) + 1)
        return stage(self, payload, *args, **kw)

    def observe(self, body, names, description):
        v = answers(self, body, names, description)
        p = json.loads(body["input"])
        if "stumble" in names:
            i = c["lines"].index(p["current_sentence"]) + 1
            screens[i] = bool(p["reader"]["active_misconceptions"])
        if p.get("candidate_finding", {}).get("rule") == "MIS001":
            i = c["lines"].index(p["current_sentence"]) + 1
            assert i not in gates
            gates[i] = v.copy()
            score = v["genuine_blocker"]
            if lower and score is not None and 0.30 <= score < 0.50:
                return dict(v, genuine_blocker=0.50)
        return v

    with (
        tempfile.TemporaryDirectory() as d,
        patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
        patch.object(LunaDecider, "_call_stage2", call),
        patch.object(DecisionsBackend, "answers", observe),
    ):
        data = shipped(None, c, Path(d), row["recording"])
    if not lower:
        assert data["findings"] == row["findings"] and data["trace"] == row["trace"]
    findings = {f["line"]: f for f in data["findings"] if f["rule"] == "MIS001"}
    assert set(screens) == {1, 2, 3}
    assert set(findings) <= set(gates) <= set(selected)
    return screens, sorted(selected), gates, findings


def rows(folder):
    for name, c, _, k in jobs():
        row = json.loads((folder / f"{name}.json").read_text())
        a, b, g, old = replay(c, row, False)
        x, y, z, new = replay(c, row, True)
        assert (a, b, g) == (x, y, z)
        assert all(new[i] == f for i, f in old.items())
        for i, v in g.items():
            for threshold, found in ((0.50, old), (0.30, new)):
                assert (i in found) == (
                    (v["genuine_blocker"] or 0) >= threshold
                    and (v["not_already_addressed"] or 0) >= 0.50
                    and (i == 3 or (v.get("not_resolved_immediately", 1) or 0) >= 0.50)
                )
        yield dict(
            case=c,
            k=k,
            active=a[2],
            access=2 in b,
            gates=g,
            old=list(old),
            new=new,
            seconds=row["seconds"],
        )


def token(seed, item):
    return digest(str(seed) + encode(item))[:16]


def packet(data, seed):
    items = {}
    for r in data:
        for f in r["new"].values():
            obj = proposal(r["case"], f)
            items[token(seed, obj)] = obj
    return dict(sorted(items.items()))


def classify(a, b):
    if a[4] == b[4] == "yes":
        return "harm"
    if a[:5] == b[:5] == ["yes"] * 4 + ["no"]:
        return "good"
    if a[0] == b[0] == "no" and a[4] == b[4] == "no":
        return "unnecessary"
    if a[:5] != b[:5] or "uncertain" in a[:5]:
        return "pending"
    return "other"


def grade(data, folder):
    votes = {}
    for s in SEEDS:
        votes[s] = json.loads((folder / f"votes-{s}.json").read_text())
        ratings({t: v[:7] for t, v in votes[s].items()}, packet(data, s))
        assert all(
            len(v) == 9 and set(v[7:]) <= {"yes", "no", "uncertain"} for v in votes[s].values()
        )
    for r in data:
        r["labels"] = {}
        for i, f in r["new"].items():
            a, b = [votes[s][token(s, proposal(r["case"], f))] for s in SEEDS]
            r["labels"][i] = [classify(a, b), a[7] == b[7] == "yes", a[8] == b[8] == "yes"]


if __name__ == "__main__":
    verify()
    data = list(rows(HERE / "raw"))
    if sys.argv[1:] == ["--pack"]:
        for s in SEEDS:
            items = packet(data, s)
            print(s, len(items))
            (HERE / "raw" / f"masked-{s}.jsonl").write_text(
                "".join(encode([t, obj]) + "\n" for t, obj in items.items())
            )
    else:
        grade(data, HERE)
        (HERE / "raw/paired.json").write_text(encode(data))
