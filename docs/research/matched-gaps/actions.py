"""Prepare masked proposals after model runs. Never give the key to judges."""

import json

from panel import HERE, digest, encode, readings
from prefix import SEEDS
from run import ARMS, verify


def jobs():
    for c in readings():
        for arm in ARMS:
            for k in range(3):
                name = f"{k}-{arm}-{c['case']}"
                yield name, c, arm, k


def records(folder):
    for name, c, arm, k in jobs():
        path = folder / f"{name}.json"
        if path.exists():
            yield name, c, arm, k, json.loads(path.read_text())


def proposal(c, finding):
    return dict(
        reader=c["reader"],
        sentences=c["lines"],
        line=finding["line"],
        reason=finding["reason"],
        edit=finding["edit"],
    )


def pack(folder, seed):
    items = {}
    for _name, c, _arm, _k, data in records(folder):
        for finding in data.get("findings", []):
            item = proposal(c, finding)
            token = digest(str(seed) + encode(item))[:16]
            if items.setdefault(token, item) != item:
                raise ValueError("Duplicate identifier")
    return dict(sorted(items.items()))


def ratings(answers, items):
    if set(answers) != set(items):
        raise ValueError("Missing or unknown judgment")
    for token, values in answers.items():
        if (
            not isinstance(values, list)
            or len(values) != 7
            or set(values[:5]) - {"yes", "no", "uncertain"}
            or not all(isinstance(v, str) and v.strip() for v in values[5:])
        ):
            raise ValueError(token)
    return answers


if __name__ == "__main__":
    verify("run.sha256")
    for seed in SEEDS:
        data = pack(HERE / "raw", seed)
        if not data:
            raise ValueError("No advice available")
        with (HERE / f"edits-{seed}.jsonl").open("x") as out:
            for key, value in data.items():
                print(encode([key, value]), file=out)
        print(seed, len(data))
