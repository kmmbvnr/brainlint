import json
import sys
from collections import Counter, defaultdict
from itertools import chain
from statistics import mean

from panel451 import SEEDS, ballots, cases
from repair451 import ARMS, CONTRACTS, HERE, detect, digest, encode, repairs, verify

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from actions import proposal
from cut_scores import paired
from prefix import count


def first():
    answers = defaultdict(list)
    for s in SEEDS:
        for i, pack in enumerate(ballots(list(cases()), s)):
            if not pack:
                continue
            data = json.loads((HERE / f"first-{s}-{i}.json").read_text())
            assert set(data) == set(pack)
            for t, item in pack.items():
                n, note = data[t]
                assert -1 <= n <= 3 and note.strip()
                answers[encode(item)].append(n)
    for c in cases():
        a, b = answers[encode(dict(reader=c["reader"], sentences=c["lines"]))]
        yield c, c["first"] or 0, a, b


def entries(folder):
    for name, c, a, k, extra in chain(detect(), repairs(folder)):
        row = json.loads((folder / f"{name}.json").read_text())
        yield c, a, k, int(extra[1]) if extra else 0, row


def item(c, f, source):
    return dict(proposal(c, f), verified_note=c["source"] if source else "")


def token(s, obj):
    return digest(str(s) + encode(obj))[:16]


def pack(folder, s):
    out = [{}, {}]
    for c, _, _, source, row in entries(folder):
        for f in row.get("findings", []):
            obj = item(c, f, source)
            assert out[source].setdefault(token(s, obj), obj) == obj
    return out


def grade(a, b):
    harm = a[4] == b[4] == "yes"
    invention = a[7] == b[7] == "yes"
    good = a[:5] == b[:5] == ["yes"] * 4 + ["no"] and a[7] == b[7] == "no"
    pending = not (harm or invention) and any(
        a[i] != b[i] or "uncertain" in (a[i], b[i]) for i in (0, 1, 2, 3, 4, 7)
    )
    return Counter(
        good=good,
        harm=harm,
        invention=invention,
        pending=pending,
        minority=not harm and "yes" in (a[4], b[4]),
        needless=a[8] == b[8] == "yes",
        disputed_request=a[8] != b[8] or a[8] == "uncertain",
        disputed_fact=a[7] != b[7] or a[7] == "uncertain",
    )


def score(folder, votes):
    for s in SEEDS:
        x, y = pack(folder, s)
        assert set(votes[s]) == set(x | y)
        for v in votes[s].values():
            assert (
                len(v) == 9
                and v[5].strip()
                and v[6].strip()
                and not set(v[:5] + v[7:]) - {"yes", "no", "uncertain"}
            )
    groups = defaultdict(Counter)
    for c, a, k, source, row in entries(folder):
        r = Counter(
            seconds=row["seconds"],
            cost=sum(x["upper_usd"] for x in row["calls"]),
            invalid=bool(row.get("error")),
        )
        for f in row.get("findings", []):
            g = grade(*(votes[s][token(s, item(c, f, source))] for s in SEEDS))
            r["actions"] += 1
            r["keep"] += f["edit"] == "KEEP"
            r.update(g)
            if f["line"] == 3 and f["rule"] == c["rule"]:
                r["hit"] = 1
                if c["gap"]:
                    r["credit"] |= g["good"] and f["edit"] != "KEEP"
                    r["upper"] |= (g["good"] or g["pending"]) and f["edit"] != "KEEP"
        key = c["case"], a, source, k
        groups[key].update(r)
        for label in ("hit", "credit", "upper"):
            groups[key][label] = min(1, groups[key][label])
    result = {}
    for rule in ("LOD002", "LOD003"):
        for arm in (*ARMS, *CONTRACTS):
            for source in range(2 if arm in CONTRACTS else 1):
                for lang in ("en", "ru", "both"):
                    for status in ("gap", "clear", "known", "all"):
                        total = Counter()
                        for c in cases():
                            if (
                                c["rule"] != rule
                                or lang not in ("both", c["lang"])
                                or status
                                not in (
                                    "all",
                                    "gap" if c["gap"] else "known" if c["known"] else "clear",
                                )
                            ):
                                continue
                            for k in range(3):
                                inc = groups[c["case"], "cli", 0, k]
                                g = groups[c["case"], arm, source, k]
                                total.update(g)
                                total.update(n=1, den=inc["hit"] if arm in CONTRACTS else g["hit"])
                                if arm in CONTRACTS:
                                    total.update(cost=inc["cost"], seconds=inc["seconds"])
                        result[f"{rule}|{arm}|{source}|{lang}|{status}"] = dict(total)
        for source in (0, 1):
            for lo, hi in [("credit", "upper"), ("upper", "credit")]:
                diffs = defaultdict(list)
                for c in cases():
                    if c["rule"] == rule and c["gap"]:
                        diffs[c["lang"]].append(
                            mean(
                                groups[c["case"], "ask", source, k][lo]
                                - groups[c["case"], "write", source, k][hi]
                                for k in range(3)
                            )
                        )
                result[f"{rule}|paired|{source}|{lo}"] = paired(diffs)
    return result


if __name__ == "__main__":
    verify()
    for rule in ("LOD002", "LOD003"):
        for pos in (True, False):
            print(
                rule, pos, count(x for x in first() if x[0]["rule"] == rule and x[0]["gap"] == pos)
            )
    folder = HERE / "raw"
    if sys.argv[1:] == ["--pack"]:
        for s in SEEDS:
            for i, items in enumerate(pack(folder, s)):
                (folder / f"masked-{s}-{i}.jsonl").write_text(
                    "".join(encode([k, v]) + "\n" for k, v in sorted(items.items()))
                )
                print(s, i, len(items))
    if sys.argv[1:] == ["--score"]:
        votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
        (folder / "metrics.json").write_text(
            json.dumps(score(folder, votes), sort_keys=True, indent=2)
        )
