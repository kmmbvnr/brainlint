"""Preserve invalid trials. Submit every intact item for masked sensitivity."""

import contextlib
import json
import random
import re

from long422 import (
    PROFILES,
    RAW,
    SEEDS,
    encode,
    load,
    marks,
    parse,
    request,
    source,
    tasks,
    verify,
    vid,
)


def intact(raw):
    try:
        return True, parse(raw)
    except (KeyError, TypeError, ValueError, AssertionError):
        rows = []
        for start in re.finditer(r"(?<=[,\[])\s*(?=\{)", raw):
            try:
                obj, end = json.JSONDecoder().raw_decode(raw, start.end())
            except ValueError:
                continue
            if raw[end:].lstrip().startswith((",", "]")):
                rows.append(obj)
        kept = []
        for row in rows:
            with contextlib.suppress(KeyError, TypeError, ValueError, AssertionError):
                kept.extend(parse(encode([row])))
        return False, kept


def readings(folder):
    for k, a, i in tasks():
        d = load(folder / f"{k}-{a}-{i}.json")
        assert d["input"] == request(k, a)
        yield k, a, i, *intact(d["output"])


def groups(folder):
    out = {k: {} for k in PROFILES}
    for k, _, _, _, fs in readings(folder):
        for f in fs:
            out[k][vid(0, k, f)] = f
    return out


def packets(folder, seed):
    rng = random.Random(seed)
    out = []
    for k, g in groups(folder).items():
        items = [dict(f, id=vid(seed, k, f)) for f in g.values()]
        rng.shuffle(items)
        for j in range(0, len(items), 8):
            out.append(dict(**source(k), items=items[j : j + 8]))
    rng.shuffle(out)
    return out


def masked(folder):
    result = {}
    for k, g in groups(folder).items():
        result[k] = dict(
            needs=marks(k), proposals={v: [f["line"], f["reason"]] for v, f in sorted(g.items())}
        )
    return result


if __name__ == "__main__":
    import sys
    from concurrent.futures import ThreadPoolExecutor

    from runlong import judge

    verify()
    for k, g in masked(RAW).items():
        (RAW / f"mask-{k}.json").write_text(encode(g))
    todo = [(s, i, p) for s in SEEDS for i, p in enumerate(packets(RAW, s))]
    print(len(todo), sum(len(g) for g in groups(RAW).values()), flush=True)
    if sys.argv[1:] == ["--judge"]:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(judge, todo))
