"""Read archived calls and regenerate trial and document summaries offline."""

import gzip
import json
import sys
from collections import Counter
from statistics import mean

from priority422 import (
    DOCS,
    HERE,
    MODELS,
    RAW,
    READERS,
    SONNET,
    TASKS,
    ballots,
    candidates,
    encode,
    extract,
    interval,
    load,
    masked,
    parse,
    reference,
    request,
    score,
    validate,
    verify,
    vid,
)
from resume422 import refusal

ARCHIVE = HERE / "calls.json.gz"


def archive():
    calls = {}
    for p in sorted(RAW.glob("*.json")):
        d = load(p)
        if isinstance(d, dict) and "usd" in d:
            calls[p.stem] = d
    ARCHIVE.write_bytes(gzip.compress(encode(calls).encode(), mtime=0))


def audit():
    verify()
    calls = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    costs = Counter()
    counts = Counter()
    rows = {}
    for name in list(calls):
        if name.startswith("refusal-"):
            assert refusal(calls[name])
            assert calls[name]["input"] == calls[name.split("-", 2)[2]]["input"]
            counts["quota"] += 1
            del calls[name]

    def use(name, q, model, group):
        d = calls.pop(name)
        assert d["input"] == q
        assert len(d["model"]) == 1 and next(iter(d["model"])).startswith(model)
        u = d["usage"]
        if model == MODELS[932]:
            usd = (
                u["input_tokens"]
                + 5 * u["output_tokens"]
                + 0.25 * (u["input_tokens_details"].get("cache_write_tokens") or 0)
            ) / 1e7
        else:
            usd = d["model"][model]["costUSD"]
        assert abs(usd - d["usd"]) < 1e-8
        costs[group] += usd
        counts[group] += 1
        return d

    for k, i in TASKS:
        for a in "ABPCD":
            pool = candidates(k, i, rows[k, i, "P"]) if a in "CD" else None
            d = use(f"{k}-{i}-{a}", request(k, a, pool), SONNET, a)
            rows[k, i, a] = out = parse(k, a, d, pool)
            try:
                arr = extract(d["output"])
            except ValueError:
                arr = None
            if (
                arr is None
                or len(arr) != len(out)
                or None in out
                or d["error"]
                or d["denied"]
                or d["turns"] != 1
                or (a in "CD" and len(set(arr)) != len(arr))
            ):
                counts["bad" + a] += 1
            counts["items" + a] += sum(bool(x) for x in out)
    votes = {}
    for s, model in MODELS.items():
        for name, items, q in ballots(rows, s):
            for j in range(3):
                d = use(f"vote-{s}-{name}-{j}", q, model, str(s))
                try:
                    ballot = validate(items, d["output"])
                except (TypeError, ValueError, AssertionError, KeyError, AttributeError):
                    continue
                assert not votes.keys() & ballot.keys()
                votes.update(ballot)
                break
            else:
                raise ValueError(name)
    assert not calls and sum(costs.values()) <= 15
    return rows, votes, costs, counts


def compare(rows, votes):
    keys = {r: load(HERE / f"first{r}.json") for r in READERS}
    links = {r: load(HERE / f"links{r}.json") for r in READERS}
    stats = Counter()

    def joint(k, x, j):
        return bool(x) and all(votes[vid(s, k, x)][j] for s in MODELS)

    for k in DOCS:
        for r in READERS:
            assert set(links[r][k]) == {x["id"] for x in masked(rows, r, k)}
            assert all(type(n) is int and 0 <= n <= len(keys[r][k]) for n in links[r][k].values())
        for m in masked(rows, 0, k):
            x = [m["line"], m["reason"], m["action"]]
            stats["unique"] += 1
            for j, kind in enumerate(("use", "harm")):
                pair = tuple(int(votes[vid(s, k, x)][j]) for s in MODELS)
                stats[kind + str(pair)] += 1
            pattern = tuple(int(bool(links[r][k][vid(r, k, x)])) for r in READERS)
            stats["match" + str(pattern)] += 1

    trials = []
    for k, i in TASKS:
        for a in "ABCDP":
            items = rows[k, i, a]
            stats["harm" + a] += sum(joint(k, x, 1) for x in items)
            stats["use" + a] += sum(joint(k, x, 0) for x in items)
            for r in READERS:
                key = {n: t[1] for n, t in enumerate(keys[r][k], 1)}
                match = [links[r][k][vid(r, k, x)] if x else 0 for x in items]
                hits = [h if joint(k, x, 0) else 0 for h, x in zip(match, items, strict=True)]
                if a == "P":
                    best, chance = reference(
                        key, [h for h, x in zip(hits, items, strict=True) if x]
                    )
                    trials.append(
                        dict(doc=k, repeat=i, reader=r, arm=a, oracle=best, random=chance)
                    )
                else:
                    quality, miss = score(key, hits)
                    stats["miss" + a] += miss
                    trials.append(
                        dict(
                            doc=k,
                            repeat=i,
                            reader=r,
                            arm=a,
                            quality=quality,
                            diagnosis=score(key, match)[0],
                            miss=miss,
                            match=match,
                            hits=hits,
                        )
                    )
    return trials, stats


def summary(trials):
    def avg(k, a, field, r=None):
        return mean(
            t[field]
            for t in trials
            if t["doc"] == k and t["arm"] == a and (not r or t["reader"] == r)
        )

    docs = {
        k: [avg(k, a, "quality") for a in "ABCD"] + [avg(k, "P", f) for f in ["random", "oracle"]]
        for k in DOCS
    }
    lines = ["| Guide | A | B | C | D | Random | Oracle |", "|---|---:|---:|---:|---:|---:|---:|"]
    for label in [*DOCS, "en", "ru", "all"]:
        group = [v for k, v in docs.items() if k.startswith(label) or label == "all"]
        lines.append(
            "| "
            + label
            + " | "
            + " | ".join(f"{mean(c):.4f}" for c in zip(*group, strict=True))
            + " |"
        )
    for a, b in ("BA", "CD"):
        lines += ["", f"{a} minus {b}", ""]
        diff = {k: avg(k, a, "quality") - avg(k, b, "quality") for k in DOCS}
        lines.append("- Mean and adjusted bounds " + " ".join(f"{x:+.5f}" for x in interval(diff)))
        for name, f, r in [
            ("Matches only", "diagnosis", None),
            ("158", "quality", 158),
            ("943", "quality", 943),
        ]:
            lines.append(
                f"- {name} " + f"{mean(avg(k, a, f, r) - avg(k, b, f, r) for k in DOCS):+.5f}"
            )
    return "\n".join(lines) + "\n"


def sensitivity(rows, trials):
    invalid = {(k, i) for k, i in TASKS if any(None in rows[k, i, a] for a in "CD")}
    assert invalid == {("en6", 1), ("ru1", 2)}

    def valid_mean(k, a):
        return mean(
            t["quality"]
            for t in trials
            if t["doc"] == k and t["arm"] == a and (k, t["repeat"]) not in invalid
        )

    delta = {k: valid_mean(k, "C") - valid_mean(k, "D") for k in DOCS}
    return "\nPost hoc C minus D removing both pairs with invalid IDs, equal documents\n\n" + (
        "- Mean and adjusted bounds " + " ".join(f"{x:+.5f}" for x in interval(delta)) + "\n"
    )


def report():
    rows, votes, costs, counts = audit()
    trials, stats = compare(rows, votes)
    log = dict(costs=costs, counts=counts, stats=stats, trials=trials)
    return summary(trials) + sensitivity(rows, trials), json.dumps(
        log, indent=2, sort_keys=True
    ) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--pack"]:
        archive()
    table, log = report()
    (HERE / "tables.md").write_text(table)
    (HERE / "results.json").write_text(log)
    print(table, log.split('"trials"')[0])
