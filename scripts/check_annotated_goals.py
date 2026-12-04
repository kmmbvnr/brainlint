"""External RED002 recall check on the six independently annotated #8 passages."""

import json
import os

import yaml

from scripts.compare_deciders import ROOT
from scripts.probe_openai import post
from scripts.record_decisions import OUT, PROMPTS

CORPUS = ROOT / "corpus/ai-docs"


def main():
    if os.environ.get("BRAINLINT_OFFLINE") == "1":
        raise RuntimeError("Live recording disabled by BRAINLINT_OFFLINE=1")
    personas = yaml.safe_load((CORPUS / "personas.yaml").read_text())
    path = OUT / "annotated-goals.jsonl"
    done = set()
    if path.exists():
        for line in path.read_text().splitlines():
            done.add(tuple(json.loads(line)["key"]))
    jobs = []
    for file in sorted((CORPUS / "annotations").glob("*.yaml")):
        annotation = yaml.safe_load(file.read_text())
        reader = personas[annotation["persona"]]
        for mark in annotation["marks"]:
            if mark["rule"] != "RED002":
                continue
            for rep in (1, 2):
                key = file.stem, mark["line"], rep
                body = {
                    "model": "gpt-6-luna",
                    "input": json.dumps(
                        {"sentence": mark["quote"], "reader": reader}, ensure_ascii=False
                    ),
                    "questions": [
                        {"type": "predicate", "name": "RED002", "instructions": PROMPTS["RED002"]}
                    ],
                }
                if key not in done:
                    jobs.append((key, body))
    # $0.01 of the issue budget reserved for this small check.
    if sum((len(json.dumps(body)) + 1024) * 0.125e-6 for _, body in jobs) > 0.01:
        raise ValueError("Annotated-goal check exceeds its reservation")
    for key, body in jobs:
        status, response, ms = post("decisions", body, os.environ["OPENAI_API_KEY"])
        if status != 200:
            raise ValueError(status)
        with path.open("a") as f:
            print(json.dumps({"key": key, "ms": round(ms, 2), "response": response}), file=f)


if __name__ == "__main__":
    main()
