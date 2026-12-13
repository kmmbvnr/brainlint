import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import Row, ballots, check, encode  # noqa: E402

SEEDS = (352, 971)


def cases():
    for i, line in enumerate((HERE / "terms.txt").read_text().splitlines()):
        lang, goal, start, empty, anchor, use, prior = line.split("|")
        mis = i < 8
        for mode in ("missing", "early", "known"):
            known = mode == "known"
            lines = [start, anchor if mode == "early" else empty, use]
            reader = dict(
                stereotype="Beginner with basic arithmetic and no specialist vocabulary"
                if lang == "en"
                else "Новичок, знает основы арифметики, не знает специальных терминов",
                goal=goal,
                prior=anchor if known else prior,
            )
            yield dict(
                case=f"{i}-{mode}",
                topic=str(i),
                rule="LOD003",
                family="standard" if mis else "local",
                variant=mode,
                known=known,
                lang=lang,
                lines=lines,
                evidence=lines,
                reader=reader,
                gap=mode == "missing",
                first=3 if mode == "missing" else None,
                focus=3,
            )


if __name__ == "__main__":
    items = list(cases())
    (HERE / "key.jsonl").write_text("".join(encode(c) + "\n" for c in items))
    for s in SEEDS:
        for i, pack in enumerate(ballots(items, s)):
            if pack:
                (HERE / f"blind-{s}-{i}.jsonl").write_text(
                    "".join(encode([t, v]) + "\n" for t, v in pack.items())
                )
    for rule in ("standard", "local"):
        for lang in ("en", "ru", "both"):
            rows = [
                Row(
                    c["topic"],
                    "\n".join(c["lines"]),
                    c["gap"],
                    c["reader"]["stereotype"],
                    3,
                    line=c["first"],
                )
                for c in items
                if c["family"] == rule and lang in ("both", c["lang"])
            ]
            r = check(rows)
            print(
                rule,
                lang,
                r["review"],
                r["combined_shuffle"],
                {
                    k: v["balanced_accuracy"]
                    for k, v in r["controls"].items()
                    if k in ("length", "position", "profile", "combined")
                },
            )
