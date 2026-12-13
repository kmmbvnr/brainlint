"""Frozen scoring, arm definitions and blind packets. No calls on import."""

import hashlib
import json
import random
import sys
from collections import Counter

from guide import encode, numbered
from host470 import HERE

sys.path.insert(0, str(HERE.parent / "skill-study"))
from host464 import STR, schema
from judge464 import PROMPT

CASES = json.loads((HERE / "cases.json").read_text())
JUDGES = {319: "gpt-6-luna", 518: "gpt-6-astra"}


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


def verify():
    for line in (HERE / "run.sha256").read_text().splitlines():
        h, name = line.split(maxsplit=1)
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == h


def jobs():
    jobs = [(f"{k}-{a}-{i}", c, a, i) for k, c in CASES.items() for a in "ABCD" for i in (1, 2, 3)]
    random.Random(470).shuffle(jobs)
    return jobs


def arms(a, d):
    yield a, d["findings"]
    if a in "CD":
        yield a + "0", d["before"]
        for suffix, term in [("T", True), ("R", False)]:
            yield a + suffix, [f for f in d["before"] if (f["rule"] == "LOD003") == term]


def item(f):
    return dict(
        line=f["line"],
        reason=f["reason"],
        instruction=f.get("next", f["edit"]),
        constraint=f.get("limit", ""),
        edit=f["edit"],
    )


def uid(k, f, seed):
    return digest(encode([seed, k, item(f)]))[:16]


def marks(k):
    a, b = [json.loads((HERE / f"first{i}.json").read_text())[k] for i in (117, 829)]
    return [[i, v, w] for i, v, _ in a for j, w, _ in b if i == j]


def masked(folder):
    groups = {k: {} for k in CASES}
    for name, c, _a, _i in jobs():
        d = json.loads((folder / (name + ".json")).read_text())
        k = c["case"]
        for f in d["findings"] + d.get("before", []):
            groups[k][uid(k, f, 0)] = f
    return groups


def packs(folder, seed):
    rng = random.Random(seed)
    out = []
    for k, g in masked(folder).items():
        c = CASES[k]
        fs = [dict(item(f), id=uid(k, f, seed)) for f in g.values()]
        rng.shuffle(fs)
        for i in range(0, len(fs), 6):
            out.append(
                dict(
                    reader=c["reader"],
                    text=numbered(c["lines"], len(c["lines"])),
                    suggestions=fs[i : i + 6],
                )
            )
    rng.shuffle(out)
    return out


FIELDS = dict(
    id=STR,
    **{
        k: dict(type="string", enum=["yes", "no", "uncertain"])
        for k in "need diagnosis solve preserve harm".split()
    },
    instruction=dict(type="string", enum=["useful", "needless", "harmful", "uncertain"]),
    applied=STR,
    why=STR,
)
RUBRIC = PROMPT.split("belief:")[0] + (
    "Assess instruction with constraint separately from candidate edit. Is "
    "following this instruction helpful, needless, damaging or uncertain? Label "
    "useful, needless, harmful or uncertain respectively. Reject unsupported "
    "assumptions. An empty edit is no solution. Always give nonempty applied and "
    "why, even on rejection. Use each id once."
)


def params(payload, seed):
    return dict(
        model=JUDGES[seed],
        store=False,
        input=[dict(role="system", content=RUBRIC), dict(role="user", content=encode(payload))],
        reasoning=dict(effort="low"),
        max_output_tokens=4200,
        text=dict(
            format=dict(type="json_schema", name="votes", strict=True, schema=schema(FIELDS))
        ),
    )


def ballot(payload, text):
    rows = json.loads(text)["items"]
    assert sorted(r["id"] for r in rows) == sorted(f["id"] for f in payload["suggestions"])
    for r in rows:
        assert set(r) == set(FIELDS) and all(
            v.strip() and v in FIELDS[k].get("enum", [v]) for k, v in r.items()
        )
    return rows


def assess(a, b):
    def both(k, x="yes"):
        return int(a[k] == b[k] == x)

    dx = both("need") * both("diagnosis")
    return Counter(
        alerts=1,
        diagnosed=dx,
        instruction=dx * both("instruction", "useful"),
        unneeded=both("instruction", "needless"),
        danger=both("instruction", "harmful"),
        useful=dx * both("solve") * both("preserve") * both("harm", "no"),
        harm=both("harm"),
        needless=both("need", "no") * both("harm", "no"),
    )


def score(k, fs, votes, links):
    total = Counter()
    good = set()
    found = set()
    rules = {}
    for f in fs:
        v = assess(*(votes[s][uid(k, f, s)] for s in JUDGES))
        total.update(v)
        rules.setdefault(f["rule"], Counter()).update(v)
        if v["useful"]:
            good.add(f["line"])
        if v["diagnosed"] and links.get(uid(k, f, 0)):
            found.add(f["line"])
    total.update(
        benefit=len(good),
        found=len(found),
        marks=len(marks(k)),
        informed=len(fs) if k.endswith("-expert") else 0,
    )
    return total, rules
