"""Pair first reading and judgments of actual optional notices."""

import json
import sys
from collections import Counter

from panel453 import SEEDS, packets
from run453 import HERE, digest, encode, jobs, verify


def first():
    by_input = {}
    for s in SEEDS:
        for i in range(4):
            pack = packets(s, i)
            v = json.loads((HERE / f"first-{s}-{i}.json").read_text())
            assert set(v) == set(pack)
            for t, c in pack.items():
                line, note = v[t]
                assert line in (-1, 0, 1, 2) and note.strip()
                by_input.setdefault(encode(c), []).append(line)
    return by_input


def blind(c):
    return encode(dict(reader=c["reader"], sentences=c["lines"][:2]))


def obj(c, f):
    return dict(
        reader=c["reader"],
        sentences=c["lines"],
        notice=f["message"],
        line=f["line"],
        later=f["later"],
        move=f["move"],
    )


def packet(folder, s):
    items = {}
    for name, c, _, _ in jobs():
        for f in json.loads((folder / f"{name}.json").read_text())["notes"]:
            x = obj(c, f)
            items[digest(str(s) + encode(x))[:14]] = x
    return dict(sorted(items.items()))


def ratings(folder, root):
    out = {}
    for s in SEEDS:
        pack = packet(folder, s)
        v = json.loads((root / f"votes-{s}.json").read_text())
        assert set(v) == set(pack)
        for t, x in pack.items():
            a, b, d, e, h, note = v[t]
            assert {a, b, e, h} <= {"yes", "no", "uncertain"} and note.strip()
            assert d in ({"better", "same", "worse", "uncertain"} if x["move"] else {"none"})
            out.setdefault(encode(x), []).append(v[t])
    return out


def measure(c, r, votes):
    counts = Counter(
        n=1,
        sentences=len(c["lines"]),
        alerts=len(r["notes"]),
        calls=len(r["extra"]),
        seconds=r["seconds"],
        usd=sum(v["upper_usd"] for v in r["calls"]),
        extra_usd=sum(r["calls"][i]["upper_usd"] for i, _ in r["extra"]),
        extra_sec=sum(t for _, t in r["extra"]),
    )
    for f in r["notes"]:
        a, b = votes[encode(obj(c, f))]
        harm = all(x[4] == "yes" or x[2] == "worse" for x in (a, b))
        good = all(
            x[:5] == ["yes", "yes", "better" if f["move"] else "none", "yes", "no"] for x in (a, b)
        )
        unnecessary = not harm and all(x[3] == "no" or x[2] == "same" for x in (a, b))
        counts.update(
            moves=f["move"],
            good=good,
            harm=harm,
            unnecessary=unnecessary,
            pending=not (harm or good or unnecessary),
        )
        if c["gap"] and f["rule"] == c["rule"] and f["line"] == 2 and f["later"] == c["repair"]:
            counts["hit"] = 1
            if good:
                counts["useful"] = 1
    return counts


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--pack"]:
        for seed in SEEDS:
            p = packet(HERE / "raw", seed)
            print(seed, len(p))
            (HERE / "raw" / f"masked-{seed}.jsonl").write_text(
                "".join(encode([k, v]) + "\n" for k, v in p.items())
            )
