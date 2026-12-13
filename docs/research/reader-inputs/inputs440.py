import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import audit, ballots, encode  # noqa: E402
from panel import digest as digest  # noqa: E402

SEEDS = (813, 267)


def cases():
    for i, row in enumerate((HERE / "sources.txt").read_text().splitlines()):
        lang, goal, start, filler, bridge, conclusion, definition, use, end, background = row.split(
            "|"
        )
        for rule, link, target in [("LOD002", bridge, conclusion), ("LOD003", definition, use)]:
            for supplied in (0, 1):
                for known in (0, 1):
                    lines = [start, link if supplied else filler, target, end]
                    reader = dict(
                        stereotype="New operator" if lang == "en" else "Начинающий оператор",
                        goal=goal,
                        prior=link if known else background,
                    )
                    gap = not supplied and not known
                    yield dict(
                        case=f"{i}-{rule}-{supplied}-{known}",
                        topic=str(i),
                        family="MDN" if i < 4 else "Kubernetes",
                        lang=lang,
                        rule=rule,
                        known=known,
                        variant="early" if supplied else "missing",
                        reader=reader,
                        lines=lines,
                        focus=3,
                        first=3 if gap else None,
                        evidence=lines[:3],
                        gap=gap,
                        repair=link if gap else None,
                        uncertain=False,
                        resolution=None,
                    )


if __name__ == "__main__":
    items = list(cases())
    (HERE / "key.jsonl").write_text("".join(encode(c) + "\n" for c in items))
    for seed in SEEDS:
        for i, pack in enumerate(ballots(items, seed)):
            if pack:
                (HERE / f"blind-{seed}-{i}.jsonl").write_text(
                    "".join(encode([k, v]) + "\n" for k, v in pack.items())
                )
    for name, r in audit(items).items():
        print(name, r["review"], r["warnings"], r["combined_shuffle"])
