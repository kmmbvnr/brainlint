"""Rebuild the two masked packs and score only the frozen responses."""

import hashlib
import json
import sys
from collections import Counter

from pack import EDITS, HERE, KEY, ROOT, order, prefixes, proposals

sys.path.insert(0, str(ROOT))
from tests.editorial_score import ratio

SEEDS = (137, 293)
AXES = ("location", "diagnosis", "action", "preserved", "harm")
BRIDGES = ("orbit", "index", "orbit-clear", "index-clear")
TUTORIALS = ("trust", "query")
ARMS = {
    "restore": (BRIDGES, ["restore-en", "restore-ru"]),
    "damage": (BRIDGES, ["damage-en", "damage-ru"]),
    "silent": (BRIDGES, []),
    "ordered": (BRIDGES, ["damage-en", "restore-en", "damage-ru", "restore-ru"]),
    "clear-only": (BRIDGES[2:], ["repeat-en", "repeat-ru"]),
    "iterative": (TUTORIALS, ["W166", "W104"]),
    "direct": (TUTORIALS, ["W039", "W077"]),
}


def verify():
    packs = {}
    for seed in SEEDS:
        for kind, make in (("reader", prefixes), ("action", proposals)):
            packs[f"{kind}-{seed}.json"] = json.dumps(make(seed), ensure_ascii=False).encode()
    for stage in ("initial", "stage2", "final"):
        for line in (HERE / f"{stage}.sha256").read_text().splitlines():
            expected, name = line.split()
            data = packs[name] if name in packs else (HERE / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Changed input: {name}")


def sheet(seed, prefix=False):
    kind, letter, names = (
        ("prefix", "P", order(KEY, seed)) if prefix else ("ratings", "E", order(EDITS, seed + 1))
    )
    raw = json.loads((HERE / f"{kind}-{seed}.json").read_text())
    if set(raw) != {f"{letter}{i + 1}" for i in range(len(names))}:
        raise ValueError("Missing or unexpected answers")
    result = {}
    for i, name in enumerate(names, 1):
        *answers, note = raw[f"{letter}{i}"]
        if (
            len(answers) != (1 if prefix else len(AXES))
            or not note
            or set(answers) - {"yes", "no", "uncertain"}
        ):
            raise ValueError(f"Invalid rating for {name}")
        result[name] = answers
    return result


def verdict(row):
    *requirements, harm = row
    if harm == "yes":
        return "harmful"
    if harm == "no":
        if "no" in requirements:
            return "unnecessary"
        if "uncertain" not in requirements:
            return "useful"
    return "uncertain"


def summarize(cases, items, classes):
    ranks = {}
    resolved = misses = silent = unresolved = 0
    for case in cases:
        labels = [classes[item] for item in items if EDITS[item][0] == case]
        first = labels.index("useful") + 1 if "useful" in labels else None
        ranks[case] = {"first_useful": first, "prior_harm": labels[:first].count("harmful")}
        if KEY[case]["gap"] is not None:
            if first:
                resolved += 1
            elif "uncertain" in labels:
                unresolved += 1
            else:
                misses += 1
                silent += not labels
    counts = Counter(classes[i] for i in items)
    needs = resolved + misses + unresolved
    return dict(
        cases=len(cases),
        emitted=len(items),
        unjudged=counts["uncertain"],
        harmful=counts["harmful"],
        misses=misses,
        silent_misses=silent,
        unresolved_needs=unresolved,
        useful_recall=ratio(resolved, needs) if not unresolved else None,
        useful_share=ratio(counts["useful"], len(items) - counts["uncertain"]),
        first=ranks,
    )


def replay():
    verify()
    pa, pb = [sheet(seed, True) for seed in SEEDS]
    a, b = map(sheet, SEEDS)
    pairs = {k: [verdict(a[k]), verdict(b[k])] for k in EDITS}
    classes = {k: x if x == y else "uncertain" for k, (x, y) in pairs.items()}
    for lang in ("en", "ru"):
        if EDITS[f"restore-{lang}"][:2] != EDITS[f"damage-{lang}"][:2]:
            raise ValueError("Paired controls must hold location and diagnosis constant")
    return dict(
        prefixes={k: [pa[k][0], pb[k][0]] for k in KEY},
        prefix_agreement=ratio(sum(pa[k] == pb[k] for k in KEY), len(KEY)),
        agreement={
            axis: ratio(sum(a[k][i] == b[k][i] for k in EDITS), len(EDITS))
            for i, axis in enumerate(AXES)
        },
        class_pairs=pairs,
        consensus=classes,
        class_agreement=ratio(sum(x == y for x, y in pairs.values()), len(pairs)),
        any_harm=[k for k, v in pairs.items() if "harmful" in v],
        arms={arm: summarize(cases, items, classes) for arm, (cases, items) in ARMS.items()},
    )


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
