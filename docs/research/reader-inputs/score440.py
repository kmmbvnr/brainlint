"""Exact label and line for the primary outcome. All delivered edits count toward burden."""

import json
import statistics
import sys
from collections import Counter, defaultdict

from compare440 import ARMS, HERE, cases, digest, encode, jobs, verify
from inputs440 import SEEDS, ballots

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
    r["incremental"] = rule in data["incremental"][c["focus"] - 1] if "incremental" in data else 0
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
        s: ratings(json.loads((HERE / f"edits-{s}.json").read_text()), packet(s)) for s in SEEDS
    }
    groups = defaultdict(Counter)
    outcomes = defaultdict(list)
    disputed = {c["case"] for c, t, a, b in first() if a != t or b != t}
    for c, arm, k, data in entries():
        r = measure(c, data, votes)
        outcomes[c["rule"], arm, c["case"]].append(r)
        if not c["gap"]:
            groups[c["rule"], arm, "disputed" if c["case"] in disputed else "settled"].update(r)
        condition = (
            "positive" if c["gap"] else ("clear" if not c["known"] else "known-" + c["variant"])
        )
        for key in (
            "all",
            condition,
            c["family"] + "-" + condition,
            c["lang"] + "-" + condition,
            f"run{k}-{condition}",
        ):
            groups[c["rule"], arm, key].update(r)
    for c in cases():
        for arm in ARMS:
            runs = outcomes[c["rule"], arm, c["case"]]
            groups[c["rule"], arm, "all"].update(
                stable=int(
                    not any(r["failed"] for r in runs) and len({r["target"] for r in runs}) == 1
                )
            )
    comparisons = {}
    for rule in ("LOD002", "LOD003"):
        for a, b in [
            ("cli", "reset"),
            ("reset", "current"),
            ("cli", "neutral"),
            ("cli", "shuffle"),
            ("gpt-6-astra", "cli"),
            ("gpt-6-luna", "cli"),
        ]:
            for left, right in [
                ("useful", "possible"),
                ("possible", "useful"),
                ("target", "target"),
                ("incremental", "incremental"),
            ]:
                if a.startswith("gpt") and left == "incremental":
                    continue
                for subset in ("positive", "clear", "known-missing", "known-early"):
                    if subset != "positive" and left in ("useful", "possible"):
                        continue
                    diffs = defaultdict(list)
                    for c in cases():
                        condition = (
                            "positive"
                            if c["gap"]
                            else ("clear" if not c["known"] else "known-" + c["variant"])
                        )
                        if c["rule"] != rule or condition != subset:
                            continue
                        u, v = [outcomes[rule, x, c["case"]] for x in (a, b)]
                        diffs[c["lang"]].append(
                            statistics.mean(i[left] - j[right] for i, j in zip(u, v, strict=True))
                        )
                    comparisons["|".join([rule, a, b, subset, left])] = paired(diffs)
    return {"groups": {"|".join(k): dict(v) for k, v in groups.items()}, "comparisons": comparisons}


if __name__ == "__main__":
    verify()
    for rule in ("LOD002", "LOD003"):
        for positive in (True, False):
            print(
                rule,
                positive,
                count(x for x in first() if x[0]["rule"] == rule and x[0]["gap"] == positive),
            )
    if sys.argv[1:] == ["--mask"]:
        for s in SEEDS:
            items = packet(s)
            (HERE / f"packet-{s}.jsonl").write_text(
                "".join(encode([key, v]) + "\n" for key, v in items.items())
            )
            print(s, len(items))
    if sys.argv[1:] == ["--score"]:
        (HERE / "raw/metrics.json").write_text(json.dumps(summary(), sort_keys=True, indent=2))
