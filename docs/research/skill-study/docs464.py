import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from panel import digest, encode  # noqa: E402

SEEDS = (539, 872)


def cases():
    for doc in json.loads((HERE / "documents.json").read_text()):
        lines = (HERE / "sources" / doc["name"] / "excerpt.txt").read_text().splitlines()
        for level in ("prior", "expert"):
            expert = level == "expert"
            reader = dict(
                stereotype=("Experienced developer" if expert else "New user")
                if doc["lang"] == "en"
                else ("Опытный разработчик" if expert else "Новый пользователь"),
                goal=doc["goal"],
                prior=doc[level],
                belief="" if expert else doc["belief"],
            )
            yield dict(
                case=doc["name"] + "-" + level,
                topic=doc["name"],
                lang=doc["lang"],
                reader=reader,
                lines=lines,
            )


def numbered(c, end=None):
    return [[i, s] for i, s in enumerate(c["lines"][:end], 1) if s.strip()]


def ident(seed, c):
    return digest(str(seed) + c["case"])[:12]


if __name__ == "__main__":
    for seed in SEEDS:
        for c in cases():
            (HERE / "raw" / f"{seed}-{ident(seed, c)}.json").write_text(
                encode(dict(reader=c["reader"], text=numbered(c)))
            )
