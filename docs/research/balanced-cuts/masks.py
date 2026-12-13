"""Build blind original-versus-edited packets without rates, identity or expected answers."""

import argparse
import json
import random
from pathlib import Path

from compare_cuts import HERE, jobs, verify
from cuts_panel import SEEDS, encode, mask, reading


def item(c, task, row):
    if task == "isolated" or row.get("error"):
        return None
    if task == "shorten":
        return dict(**reading(c), revised=row["text"])
    if row["cuts"]:
        return dict(
            reader=c["reader"],
            lines=c["lines"],
            advice=[
                dict(line=x["line"], reason=x["reason"], edit=x.get("edit") or "")
                for x in row["cuts"]
            ],
        )
    return None


def delivery(raw):
    ordered = list(jobs())
    random.Random(439).shuffle(ordered)
    seen = set()
    for start in range(0, len(ordered), 306):
        batch = []
        for name, c, task, *_ in ordered[start : start + 306]:
            path = raw / f"{name}.json"
            if not path.exists():
                return
            obj = item(c, task, json.loads(path.read_text()))
            if obj is not None and encode(obj) not in seen:
                batch.append(obj)
                seen.add(encode(obj))
        yield batch


def validate(votes, packet):
    if set(votes) != set(packet):
        raise ValueError("Incomplete votes")
    for token, obj in packet.items():
        v = votes[token]
        if "advice" in obj:
            codes, note = v
            if not isinstance(codes, list) or len(codes) != len(obj["advice"]):
                raise ValueError(token)
            width = 5
        else:
            code, one, two, note = v
            if not one or not two:
                raise ValueError(token)
            codes = [code]
            width = 6
        if not note.strip() or any(len(x) != width or set(x) - set("YNU") for x in codes):
            raise ValueError(token)


def prepare(folder, collect=False):
    folder.mkdir(exist_ok=True)
    answers = {s: {} for s in SEEDS}
    batches = list(delivery(HERE / "raw"))
    if collect and len(batches) != 5:
        raise ValueError("Incomplete run")
    for i, items in enumerate(batches, 1):
        for seed in SEEDS:
            packet = {mask(seed, v): v for v in items}
            path = folder / f"pack-{seed}-{i}.jsonl"
            text = "".join(encode([k, v]) + "\n" for k, v in sorted(packet.items()))
            if not path.exists() and not collect:
                with path.open("x") as out:
                    out.write(text)
            if path.read_text() != text or len(packet) != len(items):
                raise ValueError(path)
            if collect:
                data = json.loads((folder / f"votes-{seed}-{i}.json").read_text())
                validate(data, packet)
                answers[seed].update(data)
        print(i, len(items), sum("revised" in x for x in items))
    if collect:
        for seed, rows in answers.items():
            (HERE / f"votes-{seed}.json").write_text(encode(rows) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    verify()
    prepare(args.folder, args.collect)
