import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import Row, ballots, check, encode  # noqa: E402

SEEDS = (317, 826)


def cases():
    for i, line in enumerate((HERE / "samples.txt").read_text().splitlines()):
        lang, goal, belief, start, early, target, late, consistent, neutral, end = line.split("|")
        for mode in ("missing", "early", "late", "consistent", "neutral"):
            lines = [
                early if mode == "early" else start,
                {"consistent": consistent, "neutral": neutral}.get(mode, target),
                late if mode == "late" else end,
            ]
            reader = dict(
                stereotype="First visit" if lang == "en" else "Первое посещение",
                goal=goal,
                prior="",
                belief=belief,
            )
            yield dict(
                case=f"{i}-{mode}",
                topic=str(i),
                rule="MIS001",
                variant=mode,
                known=False,
                lang=lang,
                lines=lines,
                evidence=lines[:2],
                reader=reader,
                gap=mode == "missing",
                first=2 if mode in ("missing", "late") else None,
                focus=2,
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
    for rule in ("MIS001",):
        for lang in ("en", "ru", "both"):
            rows = [
                Row(
                    c["topic"],
                    "\n".join(c["lines"]),
                    c["gap"],
                    c["reader"]["stereotype"],
                    3,
                    line=2,
                )
                for c in items
                if c["rule"] == rule and lang in ("both", c["lang"])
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
