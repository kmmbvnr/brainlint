"""Compare three prefix readers on #185 with offline transport by default."""

import argparse
import hashlib
import json
from pathlib import Path

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.instruction_dependency import FIELDS, PROMPT
from scripts.measurement_extraction import Calls, NoCache

DATA = Path(__file__).resolve().parents[1] / "docs/research/answer-order"
REVISED = """Evaluate the CURRENT sentence at the end of this prefix. Distinguish three
things: asking how to recognize a state, describing an observable sign of a state, and
instructing a reader to perform an action that requires that state. A question or a
description alone is never a blocked action. At an action, identify the precise object
and required state. Search ALL earlier sentences, including those BEFORE the question,
and the reader prior for an observable sign of that exact state of that exact object.
If present, return supported, citing its source ID and exact quote. A question does
not invalidate an earlier answer. A sign on another object, or of another state of
the same object, cannot authorize the action. If an earlier question asks for the
needed observation and it is still missing, return gap at the current action and say
which sign the writer should explain, without inventing a sign. If the current
sentence supplies matching evidence for a previously emitted gap, return repair,
citing the earlier action and the new source. Otherwise abstain. Give observation in
the passage language. Use PRIOR to cite the reader prior. Empty strings for unused fields."""
SCHEMA = {
    **FIELDS,
    "kind": {"type": "string", "enum": ["gap", "supported", "repair", "abstain"]},
    "evidence_id": {"type": "string"},
    "quote": {"type": "string"},
}


def predict(calls, prompt, fields, payload):
    answer = calls.create(
        model="gpt-6-luna",
        reasoning={"effort": "none"},
        store=False,
        input=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "dependency",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": fields,
                    "required": list(fields),
                    "additionalProperties": False,
                },
            }
        },
    )
    try:
        return json.loads(answer.output_text)
    except json.JSONDecodeError:
        return {"kind": "abstain", "error": "invalid JSON response"}


def valid(pred, current, prefix, prior, gaps):
    kind = pred["kind"]
    if kind == "abstain":
        return "error" not in pred
    q = pred["question_id"]
    a = pred["instruction_id"]
    if q not in prefix or q == current:
        return False
    if kind == "gap":
        return a == current and bool(pred["observation"])
    eid = pred["evidence_id"]
    evidence = prior if eid == "PRIOR" else prefix.get(eid, "")
    if not pred["quote"] or pred["quote"] not in evidence:
        return False
    if kind == "supported":
        return a == current and eid != current
    return eid == current and any(g["id"] == a and g["question_id"] == q for g in gaps)


def run(live):
    p = DATA / "inputs.json"
    if hashlib.sha256(p.read_bytes()).hexdigest() != (DATA / "inputs.sha256").read_text().strip():
        raise ValueError("input freeze mismatch")
    calls = Calls(live, directory=DATA, budget=0.03, max_calls=132)
    out = {}
    for case, item in json.loads(p.read_text()).items():
        text = item["text"]
        prior = item["reader_prior"]
        reader = {
            "id": "target",
            "stereotype": prior,
            "audience": "primary",
            "load_ceiling": 3,
            "informativeness_floor": 0,
        }
        cfg = load_config(overrides={"lang": item["lang"], "personas": [reader]})
        ext = make_openai_extractor(cfg.llm, client=calls)
        ext.cache = NoCache()
        ext.offline_only = False
        result = lint(make_source(case, text, "markdown"), cfg, ext, RuleDecider(cfg))
        history = result.analysis.reader_outcomes[0]["history"]
        prefix = {}
        gaps = {"old": [], "revised": []}
        rows = []
        for step in result.analysis.steps:
            s = step.sentence
            prefix[s.id] = s.text
            row = {
                "id": s.id,
                "text": s.text,
                "span": s.span,
                "events": [
                    e
                    for e in history
                    if e["sentence"] == s.id and e["kind"] in ("gap", "connection", "repair")
                ],
                "diagnostics": [
                    d.to_dict() for d in result.diagnostics if d.metrics.get("sentence") == s.id
                ],
            }
            for arm, prompt, fields in [("old", PROMPT, FIELDS), ("revised", REVISED, SCHEMA)]:
                payload = {
                    "reader_prior": prior,
                    "heading": text.splitlines()[0],
                    "sentences": prefix,
                    "earlier_gaps": gaps[arm],
                }
                pred = predict(calls, prompt, fields, payload)
                row[arm] = pred
                if arm == "revised":
                    row["accepted"] = valid(pred, s.id, prefix, prior, gaps[arm])
                if pred["kind"] == "gap" and (arm == "old" or row["accepted"]):
                    gaps[arm].append(
                        {
                            "id": s.id,
                            "question_id": pred["question_id"],
                            "observation": pred["observation"],
                        }
                    )
            rows.append(row)
        out[case] = rows
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    run(p.parse_args().live)
