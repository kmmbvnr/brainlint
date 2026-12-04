"""Replay the frozen #214 per-concept acquisition study."""

import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.reader import advance
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls, NoCache

DATA = Path(__file__).resolve().parents[1] / "docs/research/worked-concepts"
DIGEST = "a9e102ab08ce360eb4dd58306a89a2df9d7f875644076a03d036c5022c2e5e2a"
PROMPT = """Identify the one operation this sentence teaches among the supplied concepts.
A worked operation shows inputs, a transformation connecting them and its result for
the relevant entity. Numbers or names alone do not demonstrate a method. A general
executable rule may teach the operation without working an instance. If multiple
interpretations are plausible choose uncertain. If neither is taught choose none.
For worked, quote exact contiguous text separately for inputs, transformation,
result, and entity. For rule quote the operation and entity. Copy in the original
language. Use empty strings for inapplicable fields. Return the concept ID exactly."""
FIELDS = ("concept", "inputs", "operation", "result", "entity")


def evidence(calls, model, vocab, sentence):
    properties = {k: {"type": "string"} for k in FIELDS}
    properties["kind"] = {"type": "string", "enum": ["worked", "rule", "none", "uncertain"]}
    response = calls.create(
        model=model,
        reasoning={"effort": "none"},
        store=False,
        input=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps([vocab, sentence], ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "operation",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": properties,
                    "required": list(properties),
                    "additionalProperties": False,
                },
            }
        },
    )
    try:
        row = json.loads(response.output_text)
        kind = row["kind"]
        if kind in ("none", "uncertain"):
            return {"status": kind, "response": row}
        required = ("operation", "entity") if kind == "rule" else FIELDS[1:]
        valid = (
            kind in ("worked", "rule")
            and row["concept"] in vocab
            and all(row[k].strip() and row[k] in sentence for k in required)
        )
        return {"status": kind if valid else "invalid evidence", "response": row}
    except (KeyError, ValueError, TypeError, AttributeError):
        return {"status": "malformed", "raw": response.output_text}


def study(case, c, calls):
    vocab = c["watch_vocabulary"]
    target = c["task_target"]
    aliases = {
        "число_промежутков": "gap_count",
        "запас_разделителей": "divider_stock",
        "чистая_длительность": "net_duration",
        "запас_плёнки": "tape_stock",
    }
    ids = {k: aliases.get(k, k) for k in vocab}
    config = load_config(
        overrides={
            "lang": c["lang"],
            "concepts": {ids[k]: {"label": v} for k, v in vocab.items()},
            "personas": [
                {
                    "id": rid,
                    "audience": "primary" if rid == "novice" else "secondary",
                    "stereotype": description,
                    "overlay": {ids[target]: 0 if rid == "novice" else 2},
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                }
                for rid, description in c["priors"].items()
            ],
        }
    )
    levels = {rid: [] for rid in c["priors"]}

    def observe(state, persona, sentence, extraction, end_time, number):
        advance(state, persona, sentence, extraction, end_time, number)
        levels[persona.id].append([k for k in vocab if state.level(ids[k]) >= 2])

    extractor = make_openai_extractor(config.llm, client=calls)
    extractor.cache = NoCache()
    extractor.offline_only = False
    with patch("brainlint.pipeline.advance", observe):
        result = lint(make_source(case, c["text"], "text"), config, extractor, RuleDecider(config))
    steps = result.analysis.steps
    assert [s.sentence.text for s in steps] == c["text"].split("\n\n")
    proofs = [evidence(calls, config.llm["model"], vocab, steps[i].sentence.text) for i in (0, 2)]
    predictions = {}
    for rid in c["priors"]:
        prior = {target} if rid == "knowledgeable" else set()
        acquired = [
            ({p["response"]["concept"]} if p["status"] in ("worked", "rule") else set())
            for p in proofs
        ]
        for arm, entry, end in [
            ("prior", prior, prior),
            ("shipped", set(levels[rid][0]), set(levels[rid][2])),
            ("grounded", prior | acquired[0], prior | acquired[0] | acquired[1]),
        ]:
            predictions[f"{arm}/{rid}"] = {
                "usable": sorted(entry),
                "new": sorted(entry - prior),
                "gap": 3 if target not in entry else None,
                "repair": 5 if target not in entry and target in end else None,
            }
    return {
        "proofs": proofs,
        "levels": levels,
        "predictions": predictions,
        "steps": [s.extraction.model_dump(mode="json") for s in steps],
        "histories": {o["reader"]: o["history"] for o in result.analysis.reader_outcomes},
        "warnings": [d.to_dict() for d in result.diagnostics],
    }


def main(live):
    source = DATA / "inputs.json"
    if hashlib.sha256(source.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unapproved input")
    calls = Calls(live, directory=DATA, budget=0.03, max_calls=30)
    cases = json.loads(source.read_text())
    print(
        json.dumps({k: study(k, c, calls) for k, c in cases.items()}, ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    main(parser.parse_args().live)
