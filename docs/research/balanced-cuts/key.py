import json
import random
from collections import Counter

from cuts_panel import HERE, SEEDS, cases, mask, original, reading

from scripts.panel_audit import Row, check


def key():
    sheets = []
    for s in SEEDS:
        data = json.loads((HERE / f"initial-{s}.json").read_text())
        if set(data) != set(original(s)):
            raise ValueError(s)
        sheets.append(data)
    out = {}
    for c in cases():
        raw = []
        for s, d in zip(SEEDS, sheets, strict=True):
            line, a, b, labels, why = d[mask(s, reading(c))]
            if (
                type(line) is not int
                or not -1 <= line <= len(c["lines"])
                or len(labels) != len(c["lines"])
                or set(labels) - set("SPU")
                or not all([a, b, why])
            ):
                raise ValueError((s, c["case"], labels, len(c["lines"])))
            raw.append(labels)
        out[c["case"]] = "".join(a if a == b else "U" for a, b in zip(*raw, strict=True))
    return out


def screens():
    labels = key()
    for lang in ("en", "ru", "all"):
        for role in (0, None):
            rows = []
            for c in cases():
                if lang not in ("all", c["lang"]) or role not in (None, c["role"]):
                    continue
                for i, label in enumerate(labels[c["case"]]):
                    if label != "U":
                        rows.append(
                            Row(c["topic"], c["lines"][i], label == "P", str(c["role"]), i + 1)
                        )
            random.Random(439).shuffle(rows)
            yield lang, role, check(rows)


if __name__ == "__main__":
    labels = key()
    print(Counter("".join(labels.values())))
    for c in cases():
        if not c["version"]:
            print(
                c["case"],
                labels[c["case"]][c["focus"] - 1],
                labels[c["case"].replace("-0-", "-1-")][c["focus"] - 1],
            )
    for lang, role, r in screens():
        print(
            lang,
            role,
            r["review"],
            r["warnings"],
            r["combined_shuffle"],
            {k: round(v["balanced_accuracy"], 3) for k, v in r["controls"].items()},
        )
