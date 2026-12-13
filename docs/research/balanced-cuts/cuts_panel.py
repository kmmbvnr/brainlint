"""Independent, matched deletion and whole-document tests for #439."""

import hashlib
import json
from pathlib import Path

from brainlint.sources import make_source
from brainlint.splitter import split_source

HERE = Path(__file__).resolve().parent
SEEDS = (348, 569)
ROLES = {
    "en": ["First-time reader", "Experienced practitioner"],
    "ru": ["Читатель без опыта в этой области", "Опытный специалист в этой области"],
}


def encode(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def mask(seed, x):
    return hashlib.sha256((str(seed) + encode(x)).encode()).hexdigest()[:16]


def cases():
    for i, block in enumerate((HERE / "pairs.txt").read_text().strip().split("\n\n")):
        header, *body = block.splitlines()
        lang, goal, q1, a1, q2, a2 = header.split("|")
        (focus,) = [k + 1 for k, v in enumerate(body) if v.startswith("*")]
        for version in (0, 1):
            lines = [
                x[1:].split("||")[version] if x.startswith("=") else x.removeprefix("*")
                for x in body
            ]
            text = "\n".join(lines)
            _, sentences = split_source(make_source("note.txt", text, "txt"))
            assert [s.text for s in sentences] == lines
            for role, name in enumerate(ROLES[lang]):
                yield dict(
                    topic=str(i),
                    case=f"{i}-{version}-{role}",
                    version=version,
                    role=role,
                    lang=lang,
                    focus=focus,
                    reader=dict(goal=goal, stereotype=name),
                    lines=lines,
                    questions=[q1, q2],
                    answers=[a1, a2],
                )


def reading(c):
    return {k: c[k] for k in ("reader", "lines", "questions")}


def original(seed):
    return {mask(seed, reading(c)): reading(c) for c in cases()}


if __name__ == "__main__":
    for seed in SEEDS:
        items = original(seed)
        with (HERE / f"original-{seed}.jsonl").open("w") as out:
            for key, item in sorted(items.items()):
                print(encode([key, item]), file=out)
