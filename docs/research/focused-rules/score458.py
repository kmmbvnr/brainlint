"""Exact label and line for the primary outcome. All delivered edits count toward burden."""

import json
import statistics
import sys
from collections import Counter, defaultdict

from focused458 import SEEDS, ballots
from run458 import HERE, cases, digest, encode, jobs, verify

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
    r["incremental"] = 0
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


def routes():
    return ["cli", "luna-joint", "luna-split", "astra-joint", "astra-split"]


def combine(x, y):
    if x.get("error") or y.get("error"):
        return dict(
            error="component", calls=x["calls"] + y["calls"], seconds=x["seconds"] + y["seconds"]
        )
    return dict(
        calls=x["calls"] + y["calls"],
        seconds=x["seconds"] + y["seconds"],
        findings=sorted(x["findings"] + y["findings"], key=lambda f: f["line"]),
    )


def summary():
    votes = {
        s: ratings(json.loads((HERE / f"votes-{s}.json").read_text()), packet(s)) for s in SEEDS
    }
    raw = {(c["case"], arm, k): r for c, arm, k, r in entries()}
    group = defaultdict(Counter)
    runs = {}
    consensus = {c["case"] for c, t, a, b in first() if t == a == b}
    for c in cases():
        for route in routes():
            for k in range(3):
                if route.endswith("split"):
                    model = route.split("-")[0]
                    data = combine(
                        *(raw[c["case"], model + "-" + rule, k] for rule in ("MIS001", "REF001"))
                    )
                else:
                    data = raw[c["case"], route, k]
                r = measure(c, data, votes)
                r["other"] = r["emitted"] - r["label_count"]
                runs[c["case"], route, k] = r
                for tag in (
                    "all",
                    c["variant"],
                    c["lang"] + "-" + c["variant"],
                    f"run{k}-" + c["variant"],
                    ("settled-" if c["case"] in consensus else "disputed-") + c["variant"],
                ):
                    group[c["rule"], route, tag].update(r)
            seq = [runs[c["case"], route, i] for i in range(3)]
            group[c["rule"], route, "all"]["stable"] += (
                not any(x["failed"] for x in seq) and len({x["target"] for x in seq}) == 1
            )
    result = {"|".join(k): dict(v) for k, v in group.items()}
    for rule in ("MIS001", "REF001"):
        for model in ("luna", "astra"):
            for left, right in (
                ("useful", "possible"),
                ("possible", "useful"),
                ("target", "target"),
            ):
                diff = defaultdict(list)
                for c in cases():
                    if c["rule"] == rule and c["gap"]:
                        diff[c["lang"]].append(
                            statistics.mean(
                                runs[c["case"], model + "-split", k][left]
                                - runs[c["case"], model + "-joint", k][right]
                                for k in range(3)
                            )
                        )
                result[f"{rule}|{model}|{left}"] = paired(diff)
    return result


if __name__ == "__main__":
    verify()
    for rule in ("MIS001", "REF001"):
        for pos in (True, False):
            print(
                rule, pos, count(x for x in first() if x[0]["rule"] == rule and x[0]["gap"] == pos)
            )
    if sys.argv[1:] == ["--pack"]:
        for s in SEEDS:
            items = packet(s)
            (HERE / "raw" / f"masked-{s}.jsonl").write_text(
                "".join(encode([k, v]) + "\n" for k, v in items.items())
            )
            print(s, len(items))
    if sys.argv[1:] == ["--score"]:
        (HERE / "raw/metrics.json").write_text(json.dumps(summary(), sort_keys=True, indent=2))
