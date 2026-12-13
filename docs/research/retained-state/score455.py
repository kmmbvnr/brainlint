"""Exact label and line for the primary outcome. All delivered edits count toward burden."""

import json
import statistics
import sys
from collections import Counter, defaultdict

from memory455 import SEEDS, ballots
from run455 import ARMS, HERE, cases, digest, encode, jobs, verify

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from actions import proposal, ratings
from cut_scores import paired
from prefix import count


def first():
    items = list(cases())
    votes = defaultdict(list)
    for seed in SEEDS:
        for i, pack in enumerate(ballots(items, seed)):
            if not pack:
                continue
            raw = json.loads((HERE / f"first-{seed}-{i}.json").read_text())
            assert set(raw) == set(pack)
            for token, data in pack.items():
                line, note = raw[token]
                assert type(line) is int and -1 <= line <= len(data["sentences"]) and note.strip()
                votes[encode(data)].append(line)
    for c in items:
        a, b = votes[encode(dict(reader=c["reader"], sentences=c["evidence"]))]
        yield c, c["first"] or 0, a, b


def entries():
    for name, c, arm, k in jobs():
        yield c, arm, k, json.loads((HERE / "raw" / f"{name}.json").read_text())


def token(seed, item):
    return digest(str(seed) + encode(item))[:16]


def packet(seed):
    items = {}
    for c, _, _, data in entries():
        for f in data.get("findings", []):
            obj = proposal(c, f)
            assert items.setdefault(token(seed, obj), obj) == obj
    return dict(sorted(items.items()))


def measure(c, data, votes):
    r = Counter(
        n=1,
        positive=c["gap"],
        seconds=data["seconds"],
        usd=sum(v["upper_usd"] for v in data["calls"]),
    )
    if data.get("error"):
        r["failed"] = 1
        return r
    rule = c["rule"]
    r["incremental"] = rule in data["incremental"] if "incremental" in data else 0
    r["silent"] = not data["findings"]
    for i, f in enumerate(data["findings"], 1):
        same = f["rule"] == rule
        target = same and f["line"] == c["focus"]
        r["alert"] |= same
        r["target"] |= target
        r["emitted"] += 1
        r["label_count"] += same
        a, b = [votes[s][token(s, proposal(c, f))][:5] for s in SEEDS]
        harmful = a[4] == b[4] == "yes"
        unresolved = not harmful and (a != b or "uncertain" in a)
        r["pending"] += unresolved
        r["harm"] += harmful
        r["label_harm"] += same and harmful
        r["minority"] += unresolved and "yes" in (a[4], b[4])
        if target and c["gap"]:
            if a == b == ["yes"] * 4 + ["no"] and not r["useful"]:
                r.update(useful=1, rank=i, prior_harm=r["harm"])
            if unresolved:
                r["possible"] = 1
    r["possible"] |= r["useful"]
    return r


def summary():
    votes = {
        s: ratings(json.loads((HERE / f"votes-{s}.json").read_text()), packet(s)) for s in SEEDS
    }
    by = defaultdict(Counter)
    rows = {}
    for c, a, k, data in entries():
        r = measure(c, data, votes)
        rows[c["case"], a, k] = r
        if a == "cli":
            (p,) = [
                p
                for p in data["inputs"]
                if p.get("current_sentence") == c["lines"][-1]
                and "earlier_prefix" in p
                and "enabled_rules" not in p
            ]
            r["state"] = bool(p["taught_so_far"] or p["recent_stumbles"])
            r["term"] = any(v.casefold() == c["term"].casefold() for v in p["taught_so_far"])
            r["stumble"] = any(
                v["quote"].casefold() == c["term"].casefold() for v in p["recent_stumbles"]
            )
        for group in ("all", c["lang"], c["family"], f"run{k}"):
            by[a, c["variant"], group].update(r)
    for c in cases():
        for arm in ARMS:
            seq = [rows[c["case"], arm, k] for k in range(3)]
            by[arm, c["variant"], "all"]["stable"] += (
                not any(r["failed"] for r in seq) and len({r["target"] for r in seq}) == 1
            )
    result = {"|".join(k): dict(v) for k, v in by.items()}
    for mode in ("early", "missing", "known", "weak"):
        for left, right in [
            ("target", "target"),
            ("incremental", "incremental"),
            ("useful", "possible"),
            ("possible", "useful"),
        ]:
            if mode in ("early", "known") and left in ("useful", "possible"):
                continue
            diffs = defaultdict(list)
            for c in cases():
                if c["variant"] == mode:
                    diffs[c["lang"]].append(
                        statistics.mean(
                            rows[c["case"], "retained", k][left]
                            - rows[c["case"], "window", k][right]
                            for k in range(3)
                        )
                    )
            result["paired|" + mode + "|" + left] = paired(diffs)
    return result


if __name__ == "__main__":
    verify()
    for mode in ("early", "missing", "known", "weak"):
        print(mode, count(x for x in first() if x[0]["variant"] == mode))
    if sys.argv[1:] == ["--pack"]:
        for s in SEEDS:
            items = packet(s)
            (HERE / "raw" / f"masked-{s}.jsonl").write_text(
                "".join(encode([k, v]) + "\n" for k, v in items.items())
            )
            print(s, len(items))
    if sys.argv[1:] == ["--score"]:
        (HERE / "raw/metrics.json").write_text(json.dumps(summary(), sort_keys=True, indent=2))
