"""Replicate the supplied-pair predicate. Inputs remain in publisher downloads."""

import argparse
import csv
import hashlib
import io
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from time import monotonic
from zipfile import ZipFile

from brainlint.config import load_config
from brainlint.goals import MODEL, DecisionsBackend, request_key
from scripts.reader_transitions import INSTRUCTIONS
from scripts.record_decisions import decision_cost

OUT = Path(__file__).resolve().parents[1] / "docs/research/evidence-audit/snli.jsonl"
SNLI = "4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c"
SCITAIL = "3fccd37350a94ca280b75998568df85fc2fc62843a3198d644fcbf858e6943d5"


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected publisher file hash")
    return path


def pairs(path):
    import pyarrow.parquet as pq

    groups = defaultdict(dict)
    for index, row in enumerate(pq.read_table(checked(path, SNLI)).to_pylist()):
        label = row["label"]
        if label in (0, 1, 2):
            groups[row["premise"]].setdefault(label, (index, row["hypothesis"]))
    complete = [(p, g) for p, g in groups.items() if len(g) == 3]
    for group, (premise, items) in enumerate(complete[:24], 1):
        for label, (index, hypothesis) in sorted(items.items()):
            yield (
                group,
                index,
                premise,
                hypothesis,
                ("entailment", "neutral", "contradiction")[label],
            )


def local(premise, hypothesis):
    tokens = set(re.findall(r"[^\W_]+", hypothesis.casefold()))
    shared = tokens.intersection(re.findall(r"[^\W_]+", premise.casefold()))
    return {
        "overlap": bool(tokens) and len(shared) * 2 >= len(tokens),
        "exact": premise.casefold() == hypothesis.casefold(),
        "reject": False,
    }


def run(snli, scitail, live):
    data = list(pairs(snli))
    if len(data) != 72:
        raise ValueError("Incomplete frozen sample")
    records = (
        {r["key"]: r for r in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else {}
    )
    counts = defaultdict(Counter)
    for group, index, p, h, label in data:
        if index == 1:
            # The first live response was lost during cache write. Preserve the
            # frozen 72-request ceiling and score local predictions for this row.
            preds = local(p, h)
            for name, yes in preds.items():
                counts["SNLI", name, label]["yes" if yes else "no"] += 1
            print(json.dumps(dict(group=group, index=index, label=label, predictions=preds)))
            continue
        body = {
            "model": MODEL,
            "input": json.dumps({"evidence": p, "requested premise": h}, ensure_ascii=False),
            "questions": [
                {"type": "predicate", "name": "bridge", "instructions": INSTRUCTIONS["bridge"]}
            ],
        }
        key = request_key(body)
        record = records.get(key)
        client = None
        if not record:
            if not live or os.getenv("BRAINLINT_OFFLINE") == "1":
                raise ValueError(f"Missing recording for row {index}")
            from openai import OpenAI

            spent = 0.001 + sum(decision_cost(r["response"]["usage"]) for r in records.values())
            if (
                len(records) >= 72
                or spent + (2048 + len(json.dumps(body).encode())) * 0.125e-6 > 0.10
            ):
                raise ValueError("Study cap exceeded")
            client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], max_retries=0, timeout=45)
        backend = DecisionsBackend(
            load_config().llm["pricing"],
            client=client,
            recordings={key: record["response"]} if record else None,
        )
        start = monotonic()
        prob = backend.answers(body, ["bridge"], str(index))["bridge"]
        if not record:
            record = dict(
                group=group,
                index=index,
                key=key,
                ms=round(1000 * (monotonic() - start)),
                response=backend.responses[key],
            )
            with OUT.open("a") as f:
                print(json.dumps(record, separators=(",", ":")), file=f)
            records[key] = record
        preds = local(p, h) | {"gate": prob is not None and prob >= 0.5}
        for name, yes in preds.items():
            counts["SNLI", name, label]["yes" if yes else "no"] += 1
        print(json.dumps(dict(group=group, index=index, label=label, predictions=preds)))
    with (
        ZipFile(checked(scitail, SCITAIL)) as z,
        z.open("SciTailV1.1/tsv_format/scitail_1.0_test.tsv") as stream,
    ):
        for p, h, label in csv.reader(
            io.TextIOWrapper(stream), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            for name, yes in local(p, h).items():
                counts["SciTail", name, label]["yes" if yes else "no"] += 1
    for key, count in sorted(counts.items()):
        print(json.dumps(dict(dataset=key[0], method=key[1], label=key[2], counts=count)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snli", type=Path)
    parser.add_argument("scitail", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    run(args.snli, args.scitail, args.record)
