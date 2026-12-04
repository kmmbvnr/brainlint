"""Replay #213, comparing ordinary diagnostics to a prefix-only consequence probe."""

import argparse
import hashlib
import json
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls, NoCache

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/research/consequence"
GIT = ROOT / "qa/samples/published-bridges/ru"
PROMPT = """Read only the supplied prefix. For each named reader and goal, judge the CURRENT
sentence. Use only the stated prior and source, including earlier transcripts. At a concrete
decision where the consequence matters, can this reader predict what would actually happen
under the conditions specified in the prediction goal, and explain why? A command that achieves a
goal may or may not explain the alternative outcome. Allow sufficient implicit explanations.
Earlier setup, a rhetorical question, or merely describing an action need not yet demand
that prediction. A copying goal needs only instructions sufficient to act. When support
is missing at a dependent step, say gap and state the unresolved consequence. If an open
gap exists, say repair only when the current text provides the missing basis, give the
answer and quote the evidence. Never erase earlier gaps. Use supported for an answerable
dependent step and other if no decision is needed here. For supported/repair quote exact
source words or exact words of the reader prior and give the answer with its reason.
Use uncertain for ambiguity. Report separately for each reader-goal combination."""
ARMS = ("novice_predict", "novice_copy", "knowledgeable_predict", "knowledgeable_copy")
STRING = {"type": "string"}
ROW = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["gap", "repair", "supported", "other", "uncertain"]},
        "answer_or_missing": STRING,
        "quote": STRING,
    },
    "required": ["status", "answer_or_missing", "quote"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": dict.fromkeys(("copy", "predict"), ROW),
    "required": ["copy", "predict"],
    "additionalProperties": False,
}


def probe(calls, model, payload):
    response = calls.create(
        model=model,
        store=False,
        reasoning={"effort": "none"},
        input=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {"type": "json_schema", "name": "readers", "strict": True, "schema": SCHEMA}
        },
    )
    try:
        return json.loads(response.output_text)
    except ValueError:
        return {}


def study(key, case, calls, fixture=None):
    lang, text = case["lang"], case["text"]
    config = load_config(overrides={"lang": lang})
    if fixture:
        extractor = ReplayExtractor(ReplayFixture.load(fixture))
    else:
        extractor = make_openai_extractor(config.llm, client=calls)
        extractor.cache = NoCache()
        extractor.offline_only = False
    result = lint(make_source(key, text, "markdown"), config, extractor, RuleDecider(config))
    opened = {}
    rows = []
    for step in result.analysis.steps:
        sentence = step.sentence
        start, end = sentence.span
        line = text.count("\n", 0, start) + 1
        prefix = text[:end]
        judgments = {}
        for reader, description in case["priors"].items():
            response = probe(
                calls,
                config.llm["model"],
                {
                    "prior": description,
                    "goals": case["goals"],
                    "before": text[:start],
                    "current": text[start:end],
                    "open": {
                        k.split("_")[1]: v for k, v in opened.items() if k.startswith(reader + "_")
                    },
                },
            )
            judgments.update({f"{reader}_{goal}": row for goal, row in response.items()})
        decisions = {}
        for arm in ARMS:
            row = judgments.get(arm, {})
            status = row.get("status", "malformed")
            q = row.get("quote", "")
            prior = case["priors"][arm.split("_")[0]]
            if status in ("supported", "repair"):
                valid = bool(q.strip() and row.get("answer_or_missing", "").strip())
                if status == "repair":
                    valid = valid and arm in opened and q in text[start:end]
                else:
                    valid = valid and (q in prefix or q in prior)
                if not valid:
                    status = "invalid"
            decision = {"status": status, "raw": row}
            if status == "gap" and arm not in opened and row.get("answer_or_missing"):
                opened[arm] = {"line": line, "missing": row["answer_or_missing"]}
            if status == "repair":
                decision["repairs"] = opened.pop(arm)["line"]
            decisions[arm] = decision
        rows.append({"line": line, "role": step.extraction.role, "decisions": decisions})
    return {
        "steps": rows,
        "ordinary": [d.to_dict() for d in result.diagnostics],
        "history": result.analysis.reader_outcomes[0]["history"],
    }


def run(live):
    manifest = DATA / "transfer.json"
    if (
        hashlib.sha256(manifest.read_bytes()).hexdigest()
        != (DATA / "transfer.sha256").read_text().strip()
    ):
        raise ValueError("Unapproved transfer controls")
    calls = Calls(live, directory=DATA, budget=0.025, max_calls=100)
    results = {}
    for variant in ("intact", "deleted", "late"):
        source = GIT / f"{variant}.md"
        case = {
            "lang": "ru",
            "text": source.read_text(),
            "priors": {
                "novice": "First contributor; can edit files and run commands. New to staging.",
                "knowledgeable": (
                    "Knows Git commits the version saved in the index at the last add."
                ),
            },
            "goals": {
                "predict": (
                    "Predict which version of the edited file would enter the commit "
                    "if the second add were skipped, and why."
                ),
                "copy": "Follow the listed commands to include the latest edit.",
            },
        }
        results[variant] = study(variant, case, calls, GIT / f"{variant}.json")
    for key, case in json.loads(manifest.read_text()).items():
        results[key] = study(key, case, calls)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
