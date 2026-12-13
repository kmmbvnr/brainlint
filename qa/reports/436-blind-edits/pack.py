import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KEY = json.loads((HERE / "key.json").read_text())


def source(case):
    return (ROOT / KEY[case]["source"]).read_text().splitlines()


def prefixes(seed):
    return {
        f"P{i}": dict(reader=KEY[k]["reader"], prefix="\n".join(source(k)[: KEY[k]["line"]]))
        for i, k in enumerate(order(KEY, seed), 1)
    }


EDITS = json.loads((HERE / "edits.json").read_text())


def order(items, seed):
    names = list(items)
    random.Random(seed).shuffle(names)
    return names


def proposal(name):
    case, reason, change = EDITS[name]
    line = KEY[case]["line"]
    original = source(case)
    copy = original.copy()
    if change == "restore":
        copy = source(case + "-clear")
    elif case == "query":
        copy[line - 1] += change
    elif case == "trust":
        copy[line - 1] = copy[line - 1].rstrip(";") + ". " + change
    else:
        copy.insert(line - 1, change)
    return dict(
        reader=KEY[case]["reader"],
        line=line,
        reason=reason,
        original="\n".join(original),
        edited="\n".join(copy),
    )


def proposals(seed):
    return {f"E{i}": proposal(k) for i, k in enumerate(order(EDITS, seed + 1), 1)}
