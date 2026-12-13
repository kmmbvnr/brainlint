import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import Row, check, digest, encode  # noqa: E402

RULES = ("LOD003", "LOD002", "REF001")
SEEDS = (163, 785)


def cases():
    rows = [
        line
        for name in ("topics.txt", "premises.txt")
        for line in (HERE / name).read_text().splitlines()
    ]
    for i, row in enumerate(rows):
        lang, goal, context, aside, after, *parts = row.split("|")
        question, intro, clean = parts[-3:]
        reader = dict(
            stereotype="New volunteer" if lang == "en" else "Новый помощник", goal=goal, prior=""
        )
        for j, rule in enumerate(RULES):
            if i >= 8 and j != 1:
                continue
            use, repair = parts[:2] if i >= 8 else parts[2 * j : 2 * j + 2]
            variants = dict(
                one=[context, use, repair, aside, after],
                two=[context, use, aside, repair, after],
                early=[context, repair, use, aside, after],
                question=[context, question, repair, use, after],
                intro=[context, intro, repair, use, after],
                clean=[context, clean, aside, after, repair],
            )
            for mode, lines in variants.items():
                yield dict(
                    case=f"{i}-{j}-{mode}",
                    lang=lang,
                    reader=reader,
                    topic=str(i),
                    rule=rule,
                    variant=mode,
                    lines=lines,
                    gap=mode in ("one", "two"),
                    focus=2,
                    repair={"one": 3, "two": 4}.get(mode),
                )


def packets(seed, second):
    items = {}
    for c in cases():
        if int(c["topic"]) // 8 * 2 + int(c["variant"] == "early") != second:
            continue
        obj = dict(reader=c["reader"], sentences=c["lines"][:2])
        items[digest(str(seed) + encode(obj))[:14]] = obj
    return dict(sorted(items.items()))


if __name__ == "__main__":
    items = list(cases())
    (HERE / "key.jsonl").write_text("".join(encode(c) + "\n" for c in items))
    for seed in SEEDS:
        for part in range(4):
            (HERE / f"part-{seed}-{part}.jsonl").write_text(
                "".join(encode([k, v]) + "\n" for k, v in packets(seed, part).items())
            )
    for rule in RULES:
        for lang in ("en", "ru", "both"):
            rows = [
                Row(
                    c["topic"],
                    "\n".join(c["lines"]),
                    c["gap"],
                    c["reader"]["stereotype"],
                    5,
                    line=2,
                )
                for c in items
                if (rule != "LOD002" or int(c["topic"]) >= 8)
                and c["rule"] == rule
                and lang in ("both", c["lang"])
            ]
            r = check(rows)
            print(
                rule,
                lang,
                r["review"],
                r["combined_shuffle"]["at_least"],
                {k: v["balanced_accuracy"] for k, v in r["controls"].items()},
            )
