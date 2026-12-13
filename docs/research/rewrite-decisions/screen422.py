"""Replay the shipped Stage 1 gate. Count access, independent of Stage 2 success."""

import gzip
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

from brainlint.reader_decider import LunaDecider

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "matched-gaps"))
from run import production  # noqa: E402


def exposures(folder):
    keys = {c["case"]: c for c in map(json.loads, (folder / "key.jsonl").read_text().splitlines())}
    seen = set()
    with gzip.open(folder / "observations.jsonl.gz", "rt") as stream:
        for line in stream:
            name, data = json.loads(line)
            if folder.name == "matched-gaps":
                k, arm, key = name.split("-", 2)
                if arm != "cli" or not keys[key]["primary"]:
                    continue
            else:
                if "-cli-" not in name:
                    continue
                key, k = name.split("-cli-")
                if "-" in k or keys[key]["variant"] != "missing" or not keys[key]["gap"]:
                    continue
            c = keys[key]
            assert (key, k) not in seen
            seen.add((key, k))
            target = c["lines"][c["focus"] - 1]
            assert c["lines"].count(target) == 1
            calls = []
            candidates = []
            decide = LunaDecider.decide

            def diagnose(self, *args, record=candidates, original=decide, **kwargs):
                d = original(self, *args, **kwargs)
                record.append([s.rule_id for s in d.candidates])
                return d

            method = LunaDecider._call_stage2

            def capture(self, payload, *args, record=calls, original=method, **kwargs):
                record.append(payload["current_sentence"])
                return original(self, payload, *args, **kwargs)

            with (
                tempfile.TemporaryDirectory() as d,
                patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
                patch.object(LunaDecider, "_call_stage2", capture),
                patch.object(LunaDecider, "decide", diagnose),
            ):
                replay = production(None, c, Path(d), data["recording"])
            assert replay["findings"] == data["findings"]
            hit = any(f["rule"] == c["rule"] and f["line"] == c["focus"] for f in data["findings"])
            candidate = c["rule"] in candidates[c["focus"] - 1]
            assert not hit or candidate
            assert not candidate or target in calls
            yield c, k, target in calls, candidate, hit


def summarize(folder):
    result = defaultdict(Counter)
    for c, _k, passed, candidate, hit in exposures(folder):
        for lang in ("both", c["lang"]):
            result[c["rule"], lang].update(n=1, passed=passed, proposed=candidate, hit=hit)
    return result


if __name__ == "__main__":
    for name in ("matched-gaps", "reader-inputs", "repair-contract", "retained-state"):
        for key, r in sorted(summarize(BASE / name).items()):
            print(name, *key, r["n"], r["passed"], r["proposed"], r["hit"], flush=True)
