"""Collect #24 Decisions responses for two layouts and two independent repetitions."""

import argparse
import gzip
import json
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import batched

import yaml

from brainlint.rules.decider import RuleDecider
from scripts.compare_deciders import FIXTURES, GOLDEN, ROOT, cases, replay
from scripts.probe_openai import post

OUT = ROOT / "docs/research/decider-comparison"
RECORDS = OUT / "decisions.jsonl.gz"
PROMPTS = {
    "MIS001": "Does the step contradict a belief this reader still holds without addressing it?",
    "LOD003": "Is a term unknown to this reader used as known, without an introduction?",
    "LOD002": "Does this inference need a missing premise beyond the reader's knowledge?",
    "QUD001": "Is this the first unmotivated mechanism in a run, answering no pending question?",
    "MEM001": "Is a previously taught cold concept referred to without a sufficient reminder?",
    "LOD001": "Does distinct unknown, level-one or cold concept count exceed the load ceiling?",
    "RED001": "Is this filler or paraphrase that adds no claim and introduces no concept?",
    "RED002": "Does this step serve no practical purpose for the specified reading goal?",
}


def all_cases(expanded=False):
    if expanded:
        for path in sorted(GOLDEN.glob("*.yaml")):
            yield yaml.safe_load(path.read_text())
        return
    yield from cases()
    for path in sorted(GOLDEN.glob("*-12-*.yaml")):
        yield yaml.safe_load(path.read_text())


def requests(case, expanded=False):
    steps = defaultdict(dict)
    supplement = case["phenomenon"] == "RED002"
    rules = ["RED002"] if supplement else [r for r in PROMPTS if r != "RED002"]

    if expanded:
        rules = list(PROMPTS)

    class Capture(RuleDecider):
        def decide(self, sentence, extraction, persona, state):
            step = steps[sentence.id]
            step["sentence"] = sentence.text
            step["extraction"] = extraction.model_dump(mode="json", exclude_defaults=True)
            step.setdefault("readers", {})[persona.id] = {
                "persona": persona.model_dump(mode="json"),
                "state": state.model_dump(mode="json", exclude_defaults=True),
            }
            return super().decide(sentence, extraction, persona, state)

    replay(case, Capture, fixtures=OUT / "supplement" if supplement and not expanded else FIXTURES)
    for n, step in enumerate(steps.values(), 1):
        for layout in ["shared", *step["readers"]]:
            readers = step["readers"] if layout == "shared" else {layout: step["readers"][layout]}
            body = {
                "model": "gpt-6-luna",
                "input": json.dumps({**step, "readers": readers}, ensure_ascii=False),
                "questions": [
                    {
                        "type": "predicate",
                        "name": f"{p}_{r}",
                        "instructions": f"For reader {p}: {PROMPTS[r]}",
                    }
                    for p in readers
                    for r in rules
                ],
            }
            yield (case["id"], n, layout), body


def recording(expanded):
    return OUT / "expanded.jsonl.gz" if expanded else RECORDS


def read_records(expanded=False):
    if recording(expanded).exists():
        with gzip.open(recording(expanded), "rt") as stream:
            yield from map(json.loads, stream)


def decision_cost(usage):
    details = usage["input_tokens_details"]
    cached = details["cached_tokens"]
    written = details["cache_write_tokens"]
    if (details.get("cache_write_tokens_details") or {}).get("ttl_12h_tokens"):
        raise ValueError("Unexpected long cache lifetime")
    regular = usage["input_tokens"] - cached - written
    return (regular * 0.10 + cached * 0.01 + written * 0.125) / 1e6


def record(expanded):
    if os.environ.get("BRAINLINT_OFFLINE") == "1":
        raise RuntimeError("Live recording disabled by BRAINLINT_OFFLINE=1")
    key = os.environ["OPENAI_API_KEY"]
    jobs = [job for case in all_cases(expanded) for job in requests(case, expanded)]
    done = {tuple(row["key"]) for row in read_records(expanded)}
    pending = [
        ((*idx, rep), body) for rep in (1, 2) for idx, body in jobs if (*idx, rep) not in done
    ]
    # Conservative reservation: one token per serialized byte plus framing, at the
    # cache-write price. Reserve two cents for extractions and the external goal check.
    reserve = sum((len(json.dumps(body).encode()) + 1024) * 0.125e-6 for _, body in pending)
    spent = sum(
        decision_cost(r["response"]["usage"]) for mode in (False, True) for r in read_records(mode)
    )
    if 0.02 + spent + reserve > 2:
        raise ValueError(f"Budget preflight failed: {reserve=:.4f}, {spent=:.4f}")

    def send(job):
        idx, body = job
        status, response, ms = post("decisions", body, key)
        if status != 200:
            return {"key": idx, "error": response.get("error"), "status": status}
        return {"key": idx, "ms": round(ms, 2), "response": response}

    with ThreadPoolExecutor(max_workers=6) as pool:
        for batch in batched(pending, 12):
            errors = []
            with gzip.open(recording(expanded), "at") as output:
                for row in pool.map(send, batch):
                    if "error" in row:
                        errors.append(row)
                    else:
                        print(json.dumps(row, separators=(",", ":")), file=output)
            if errors:
                raise RuntimeError(errors[0])
    print("Complete:", len(done) + len(pending), "responses")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expanded", action="store_true")
    record(parser.parse_args().expanded)
