"""Replay the frozen #178 identifier and source-span comparison."""

import argparse
import hashlib
import json
from pathlib import Path

from brainlint.backends import Recorder, ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls, NoCache

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/research/constrained-beliefs"
PROMPT = """Only evaluate the explicitly marked current sentence. Prior text resolves references
but a relation expressed only earlier is not a current relation. Select the single watch-list
ID whose belief the current sentence specifically addresses or contradicts. If ambiguous
between beliefs or no applicable belief, abstain. An explanation of the correct rule that
settles the mistaken prediction addresses it, even without an explicit negation. Showing
an incompatible outcome without explaining the replacement contradicts it. Quote the smallest
complete exact clause of the current sentence establishing the relation. For abstention
return NONE, neutral and an empty quote."""


def judge(calls, beliefs, prior, current, offset):
    ids = [b["id"] for b in beliefs]
    fields = {
        "id": {"type": "string", "enum": [*ids, "NONE"]},
        "relation": {"type": "string", "enum": ["addresses", "contradicts", "neutral"]},
        "quote": {"type": "string"},
    }
    response = calls.create(
        model="gpt-6-luna",
        store=False,
        reasoning={"effort": "none"},
        input=[
            {"role": "system", "content": PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    {"beliefs": beliefs, "prior": prior, "current": current}, ensure_ascii=False
                ),
            },
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "watch_id",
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
    raw = json.loads(response.output_text)
    quote = raw["quote"]
    hits = []
    if raw["id"] in ids and raw["relation"] != "neutral" and quote and current.count(quote) == 1:
        start = offset + current.index(quote)
        hits.append(
            {"id": raw["id"], "relation": raw["relation"], "span": [start, start + len(quote)]}
        )
    return {"raw": raw, "hits": hits}


def compare(case, text, cfg, extractor, calls, target):
    records = []
    source = make_source(case, text, "markdown")
    result = lint(source, cfg, Recorder(extractor, records), RuleDecider(cfg))
    step = result.analysis.steps[target]
    start, end = step.sentence.span
    beliefs = [{"id": x.id, "text": x.text} for x in cfg.require_personas().misconceptions()]
    ordinary = [m.model_dump() for m in step.extraction.misconceptions]
    candidate = judge(calls, beliefs, text[:start], text[start:end], start)
    fixture = ReplayFixture(extractions=records)
    replacement = [{k: v for k, v in h.items() if k != "span"} for h in candidate["hits"]]
    fixture.extractions[target].extraction = type(step.extraction).model_validate(
        {**step.extraction.model_dump(), "misconceptions": replacement}
    )
    applied = lint(source, cfg, ReplayExtractor(fixture), RuleDecider(cfg))

    def warnings(r):
        return [
            {"line": d.line, "column": d.column, "message": d.message}
            for d in r.diagnostics
            if d.rule_id == "MIS001" and start <= d.start < end
        ]

    return {
        "sentence_span": [start, end],
        "current": text[start:end],
        "ordinary_raw": (records[target].raw or {}).get("misconceptions"),
        "ordinary": ordinary,
        "candidate": candidate,
        "ordinary_warnings": warnings(result),
        "substituted_warnings": warnings(applied),
    }


def run(live):
    inputs = DATA / "inputs.json"
    if (
        hashlib.sha256(inputs.read_bytes()).hexdigest()
        != (DATA / "inputs.sha256").read_text().strip()
    ):
        raise ValueError("input freeze mismatch")
    calls = Calls(live, directory=DATA, budget=0.01, max_calls=50)
    outputs = {}
    for case, row in json.loads(inputs.read_text()).items():
        cfg = load_config(
            overrides={
                "lang": row["lang"],
                "personas": [
                    {
                        "id": "target",
                        "stereotype": "Reader with the listed beliefs",
                        "load_ceiling": 3,
                        "informativeness_floor": 0,
                        "misconceptions": row["beliefs"],
                    }
                ],
            }
        )
        ext = make_openai_extractor(cfg.llm, client=calls)
        ext.cache = NoCache()
        ext.offline_only = False
        text = "\n\n".join([*row["prefix"], row["current"]])
        outputs[case] = compare(case, text, cfg, ext, calls, -1)
        if outputs[case]["current"] != row["current"]:
            raise ValueError("unaligned current sentence")
    qa = ROOT / "qa/samples/readme-event-loop"
    cfg = load_config(str(ROOT / "examples/en/brainlint.yaml"))
    fixture = ReplayFixture.load(qa / "edited-record.json")
    outputs["README"] = compare(
        "README", (qa / "edited.md").read_text(), cfg, ReplayExtractor(fixture), calls, 6
    )
    print(json.dumps(outputs, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    run(p.parse_args().live)
