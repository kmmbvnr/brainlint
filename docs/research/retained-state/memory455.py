import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import Row, ballots, check, encode  # noqa: E402

SEEDS = (158, 673)


def cases():
    for i, row in enumerate((HERE / "passages.txt").read_text().splitlines()):
        lang, family, goal, term, fact, weak, other, irrelevant, *body = row.split("|")
        for mode, opening in [
            ("missing", other),
            ("weak", weak),
            ("early", fact),
            ("known", other),
        ]:
            lines = [opening, *body]
            known = mode == "known"
            reader = dict(
                stereotype="New volunteer" if lang == "en" else "Начинающий волонтёр",
                goal=goal,
                prior=fact
                if known
                else (
                    "A form has space for notes."
                    if lang == "en"
                    else "В бланке есть место для заметок."
                ),
            )
            gap = mode in ("weak", "missing")
            yield dict(
                case=f"{i}-{mode}",
                topic=str(i),
                family=family,
                reader=reader,
                lang=lang,
                lines=lines,
                evidence=lines,
                variant=mode,
                known=known,
                rule="LOD003",
                focus=len(lines),
                first=len(lines) if gap else None,
                gap=gap,
                uncertain=False,
                resolution=None,
                term=term,
                irrelevant=irrelevant,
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
    for lang in ("en", "ru", "both"):
        rows = [
            Row(
                c["topic"],
                "\n".join(c["lines"]),
                c["gap"],
                c["reader"]["stereotype"],
                c["focus"],
                line=c["first"],
            )
            for c in items
            if lang in ("both", c["lang"])
        ]
        r = check(rows)
        print(
            lang,
            r["review"],
            r["combined_shuffle"],
            {
                k: v["balanced_accuracy"]
                for k, v in r["controls"].items()
                if k in ("length", "position", "profile", "combined")
            },
        )
