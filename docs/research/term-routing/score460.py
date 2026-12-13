"""Exact label and line for the primary outcome. All delivered edits count toward burden."""

import json
import statistics
import sys
from collections import Counter, defaultdict

from run460 import ARMS, HERE, admit, cases, digest, encode, jobs, verify
from terms460 import SEEDS, ballots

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


ROUTES = (*ARMS, "screen70", "screen50")


def measure(c, row, votes):
    r = Counter(
        n=1,
        failed=bool(row.get("error")),
        usd=sum(x["upper_usd"] for x in row["calls"]),
        seconds=row["seconds"],
    )
    for i, f in enumerate(row.get("findings", []), 1):
        a, b = [votes[s][token(s, proposal(c, f))] for s in SEEDS]
        harm = a[4] == b[4] == "yes"
        invention = a[7] == b[7] == "yes"
        pending = not (harm or invention) and any(
            a[j] != b[j] or a[j] == "uncertain" for j in (0, 1, 2, 3, 4, 7)
        )
        good = a[:5] == b[:5] == ["yes"] * 4 + ["no"] and a[7] == b[7] == "no"
        r.update(
            all=1,
            harm=harm,
            unsupported=invention,
            needless=a[8] == b[8] == "yes",
            minority="yes" in (a[4], b[4]) and not harm,
            pending=pending,
            disputed_request=a[8] != b[8] or "uncertain" in (a[8], b[8]),
            term=f["rule"] == "LOD003",
        )
        if f["line"] == 3 and f["rule"] == "LOD003":
            r["hit"] = 1
            if c["gap"] and good and not r["good"]:
                r.update(good=1, rank=i, earlier=r["harm"])
            if c["gap"] and (pending or good):
                r["upper"] = 1
    return r


def summary():
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    for s, rows in votes.items():
        assert all(
            len(v) == 9 and not set(v[7:]) - {"yes", "no", "uncertain"} for v in rows.values()
        )
        ratings({t: v[:7] for t, v in rows.items()}, packet(s))
    raw = {(c["case"], a, k): r for c, a, k, r in entries()}
    runs = {}
    groups = defaultdict(Counter)
    for c in cases():
        for a in ROUTES:
            for k in range(3):
                cli = raw[c["case"], "cli", k]
                base = raw[c["case"], a if a in ARMS else "gpt-6-astra", k]
                selected = (
                    admit(cli["screens"], 0.50 if a == "screen50" else 0.70)
                    if a not in ("gpt-6-luna", "gpt-6-astra")
                    else [1, 2, 3]
                )
                row = dict(
                    base, findings=[f for f in base.get("findings", []) if f["line"] in selected]
                )
                r = measure(c, row, votes)
                r.update(lines=len(selected), access=3 in selected)
                runs[c["case"], a, k] = r
                for tag in (
                    "all",
                    c["variant"],
                    c["lang"] + "-" + c["variant"],
                    f"run{k}-" + c["variant"],
                ):
                    groups[c["family"], a, tag].update(r)
            trio = [runs[c["case"], a, k] for k in range(3)]
            groups[c["family"], a, "all"]["stable"] += (
                not any(r["failed"] for r in trio) and len({r["hit"] for r in trio}) == 1
            )
    out = {"|".join(k): dict(r) for k, r in groups.items()}
    for family in ("local", "standard"):
        for a in ("screen70", "screen50"):
            for metric in ("good", "upper", "lines"):
                diff = defaultdict(list)
                for c in cases():
                    if c["family"] != family or not c["gap"]:
                        continue
                    modes = ("missing", "known", "early") if metric == "lines" else ("missing",)
                    diff[c["lang"]].append(
                        statistics.mean(
                            (
                                runs[f"{c['topic']}-{mode}", a, k][metric]
                                - runs[f"{c['topic']}-{mode}", "gpt-6-astra", k][metric]
                            )
                            / (3 if metric == "lines" else 1)
                            for mode in modes
                            for k in range(3)
                        )
                    )
                out[f"{family}|{a}|paired-{metric}"] = paired(diff)
    return out


if __name__ == "__main__":
    verify()
    for family in ("local", "standard"):
        for pos in (True, False):
            print(
                family,
                pos,
                count(x for x in first() if x[0]["family"] == family and x[0]["gap"] == pos),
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
