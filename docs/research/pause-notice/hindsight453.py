"""Compare gate answers on retired passages with a shared prefix and different endings."""

import gzip
import json
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from panel453 import HERE

from brainlint.goals import DecisionsBackend

# isort: split
from run import production

sys.path.insert(0, str(HERE.parent / "focused-rules"))
from run458 import shipped


def records(study):
    root = HERE.parent / study
    cases = {c["case"]: c for c in map(json.loads, (root / "key.jsonl").read_text().splitlines())}
    original = DecisionsBackend.answers
    with gzip.open(root / "observations.jsonl.gz", "rt") as data:
        for line in data:
            name, row = json.loads(line)
            if "-cli-" not in name:
                continue
            key = name.split("-cli-")[1 if study == "matched-gaps" else 0]
            c = cases[key]
            if c["variant"] not in ("missing", "late") or c["known"]:
                continue
            focus = c["focus"]
            target = c["lines"][focus - 1]
            assert c["lines"].count(target) == 1
            gates = []

            def observe(
                self, body, names, description, bucket=gates, sentence=target, rule=c["rule"]
            ):
                scores = original(self, body, names, description)
                payload = json.loads(body["input"])
                if (
                    payload.get("current_sentence") == sentence
                    and payload.get("candidate_finding", {}).get("rule") == rule
                ):
                    assert payload["immediate_next_sentences"]
                    bucket.append(scores)
                return scores

            replay = production if study == "matched-gaps" else shipped
            with (
                tempfile.TemporaryDirectory() as d,
                patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
                patch.object(DecisionsBackend, "answers", observe),
            ):
                result = replay(None, c, Path(d), row["recording"])
            assert result["findings"] == row["findings"]
            assert len(gates) <= 1
            yield c, gates


def summarize():
    out = {}
    for study in ("matched-gaps", "belief-gate"):
        groups = defaultdict(list)
        prefixes = {}
        for c, g in records(study):
            rule = c["rule"]
            key = rule, c["topic"], c.get("role")
            pair = c["reader"], c["lines"][: c["focus"]]
            assert prefixes.setdefault(key, pair) == pair
            groups[rule, c["variant"]].append((c["topic"], g))
        for (rule, mode), rows in sorted(groups.items()):
            observations = [v for _, g in rows for v in g]
            scores = [v["genuine_blocker"] for v in observations]
            floor = 0.5 if rule == "MIS001" else 0.3
            totals = defaultdict(list)
            for t, g in rows:
                for v in g:
                    totals[t].append(v["genuine_blocker"])
            out[rule, mode] = dict(
                n=len(rows),
                candidates=len(scores),
                average=round(mean(scores), 4),
                passed=sum(x >= floor for x in scores),
                sound=sum(v["edit_logically_sound"] >= 0.50 for v in observations)
                if rule == "LOD002"
                else None,
                topics={t: mean(q) for t, q in totals.items()},
            )
    for rule in ("LOD002", "LOD003", "MIS001"):
        a, b = [out[rule, m]["topics"] for m in ("missing", "late")]
        common = set(a) & set(b)
        print(rule, "lower", sum(b[t] < a[t] for t in common), "of", len(common))
        for mode in ("missing", "late"):
            print(mode, json.dumps(out[rule, mode], sort_keys=True))


if __name__ == "__main__":
    summarize()
