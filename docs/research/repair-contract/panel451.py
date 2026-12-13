import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import audit, ballots, encode  # noqa: E402

SEEDS = (316, 842)


def cases():
    for i, line in enumerate((HERE / "cases.txt").read_text().splitlines()):
        lang, goal, start, filler, fact, target, prior = line.split("|")
        for variant, known in [("missing", False), ("early", False), ("missing", True)]:
            gap = variant == "missing" and not known
            lines = [start, fact if variant == "early" else filler, target]
            reader = dict(
                stereotype="New team member" if lang == "en" else "Новый участник группы",
                goal=goal,
                prior=fact if known else prior,
            )
            yield dict(
                case=f"{i}-{variant}-{int(known)}",
                topic=str(i),
                lang=lang,
                rule="LOD002" if i < 8 else "LOD003",
                reader=reader,
                lines=lines,
                evidence=lines,
                first=3 if gap else None,
                focus=3,
                variant=variant,
                known=known,
                gap=gap,
                uncertain=False,
                resolution=None,
                source=fact,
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
    for name, r in audit(items).items():
        print(
            name,
            r["review"],
            r["combined_shuffle"],
            max(
                v["balanced_accuracy"]
                for k, v in r["controls"].items()
                if k in ("length", "position", "profile", "combined")
            ),
        )
