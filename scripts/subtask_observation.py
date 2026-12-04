"""Isolated #168 observation on eleven frozen prefixes. Default is offline response replay."""

import argparse
import hashlib
import json
from pathlib import Path

from scripts.measurement_extraction import Calls

DATA = Path("docs/research/purpose-before-mechanism")
STUDY = DATA / "subtask"
RUBRIC = """Read as a first-time reader with only the given prefix. At the current sentence,
can the reader tell why this operation is introduced now? Identify the earlier task,
the operation's immediate result and the entity whose property or state it examines.
Ask how that intermediate result would advance the earlier task. It need not complete
the task. Do not invent a mapping, measurement, intention or missing fact. If there
is no earlier task, or the operation addresses a different property or entity without
an explained connection, choose unmotivated. If the connection is indeterminate,
abstain. Otherwise choose motivated. Quote a unique verbatim task span from the
prefix (empty if none), an operation span and an affected-entity span from the current
sentence. Distinguish the affected entity from the tool performing the operation.
Explain the intermediate result and your reason briefly in the passage language."""
FIELDS = {key: {"type": "string"} for key in ("task", "operation", "entity", "result", "reason")}
FIELDS["decision"] = {"type": "string", "enum": ["motivated", "unmotivated", "abstain"]}


def cases():
    yield from json.loads((STUDY / "inputs.json").read_text()).items()
    readme = json.loads((DATA / "readme-replay.json").read_text())
    yield "README", [r["text"] for r in readme["extractions"]]
    for line in (DATA / "controls.jsonl").read_text().splitlines():
        item = json.loads(line)
        if item["name"] in {"page-shared-numbers", "page-signature"}:
            yield f"{item['lang']}-{item['name']}", [r["text"] for r in item["extractions"]]


def run(live):
    calls = Calls(live, directory=STUDY, budget=0.006, max_calls=11)
    for name, (prior, current) in cases():
        response = calls.create(
            model="gpt-6-luna",
            store=False,
            reasoning={"effort": "none"},
            input=[
                {"role": "system", "content": RUBRIC},
                {
                    "role": "user",
                    "content": json.dumps(
                        {"prefix": prior, "current": current}, ensure_ascii=False
                    ),
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "motivation",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": FIELDS,
                        "required": list(FIELDS),
                        "additionalProperties": False,
                    },
                }
            },
        )
        try:
            answer = json.loads(response.output_text)
        except ValueError:
            answer = {}
        status = "unavailable"
        spans = {}
        if isinstance(answer, dict) and all(isinstance(answer.get(k), str) for k in FIELDS):
            for key, source in (("task", prior), ("operation", current), ("entity", current)):
                quote = answer[key]
                if quote and source.count(quote) == 1:
                    start = source.index(quote)
                    spans[key] = [start, start + len(quote)]
            decision = answer["decision"]
            required = {"operation", "entity"}
            if answer["task"] or decision == "motivated":
                required.add("task")
            if decision == "abstain":
                status = "abstain"
            elif decision in ("motivated", "unmotivated"):
                status = decision if required <= spans.keys() else "ungrounded"
        print(
            json.dumps(
                {"case": name, "observation": answer, "spans": spans, "status": status},
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live:
        if (
            hashlib.sha256((STUDY / "inputs.json").read_bytes()).hexdigest()
            != "601abb81f89b460658e148861ecc5f052461bb63b48633edda3b3d9895420d1d"
        ):
            raise ValueError("Frozen inputs changed")
    run(args.live)
