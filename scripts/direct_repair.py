"""Replay both ordinary extraction and the #171 belief-specific comparator."""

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
DATA = ROOT / "docs/research/direct-repair"
PROMPT = """For the given reader belief, classify the final sentence in this prefix.
addresses means it explains the replacement rule clearly enough for the reader to
predict the outcome. This can be a direct explanation without an explicit negation.
contradicts means it exhibits or requires an outcome incompatible with the belief
without explaining the replacement. neutral means neither. A partial description or
a correction about a different subject does not resolve this belief. Judge just the
current sentence using preceding context. Quote an exact substring of the current
sentence supporting your decision; for neutral use an empty quote."""
FORMAT = {
    "type": "json_schema",
    "name": "belief_relation",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "relation": {"type": "string", "enum": ["addresses", "contradicts", "neutral"]},
            "quote": {"type": "string"},
        },
        "required": ["relation", "quote"],
        "additionalProperties": False,
    },
}


def judge(calls, belief, prefix):
    response = calls.create(
        model="gpt-6-luna",
        store=False,
        reasoning={"effort": "none"},
        input=[
            {"role": "system", "content": PROMPT},
            {
                "role": "user",
                "content": json.dumps({"belief": belief, "prefix": prefix}, ensure_ascii=False),
            },
        ],
        text={"format": FORMAT},
    )
    return json.loads(response.output_text)


def compare(calls, case, text, cfg, extractor, belief_id, belief, labels):
    result = lint(make_source(case, text, "markdown"), cfg, extractor, RuleDecider(cfg))
    rows = []
    for i, label in labels.items():
        step = result.analysis.steps[i - 1]
        s = step.sentence
        current = next(
            (m.relation for m in step.extraction.misconceptions if m.id == belief_id), "neutral"
        )
        candidate = judge(calls, belief, text[: s.span[1]])
        rows.append(
            dict(
                case=case,
                sentence=s.id,
                span=s.span,
                text=s.text,
                expected=label,
                ordinary=current,
                candidate=candidate,
                warnings=[
                    d.message
                    for d in result.diagnostics
                    if d.rule_id == "MIS001" and d.start >= s.span[0] and d.start < s.span[1]
                ],
            )
        )
    return rows


def run(live):
    calls = Calls(live, directory=DATA, budget=0.01, max_calls=30)
    qa = ROOT / "qa/samples/readme-event-loop"
    rows = []
    cfg = load_config(str(ROOT / "examples/en/brainlint.yaml"))
    belief = "setTimeout with 0 ms runs the callback immediately."
    for name, doc, rec, labels in [
        (
            "original",
            ROOT / "examples/en/event-loop.md",
            qa / "original-record.json",
            {6: "contradicts", 7: "addresses"},
        ),
        ("edited", qa / "edited.md", qa / "edited-record.json", {6: "contradicts", 7: "addresses"}),
    ]:
        rows += compare(
            calls,
            name,
            doc.read_text(),
            cfg,
            ReplayExtractor(ReplayFixture.load(rec)),
            "timeout_zero_immediate",
            belief,
            labels,
        )
    for c in json.loads((DATA / "controls.json").read_text()):
        cfg = load_config(
            overrides={
                "lang": "en",
                "personas": [
                    {
                        "id": "target",
                        "audience": "primary",
                        "stereotype": "Apprentice",
                        "load_ceiling": 3,
                        "informativeness_floor": 0,
                        "misconceptions": [{"id": "belief", "text": c["belief"]}],
                    }
                ],
            }
        )
        for i, v in enumerate(c["variants"]):
            ext = make_openai_extractor(cfg.llm, client=calls)
            ext.cache = NoCache()
            ext.offline_only = False
            rows += compare(
                calls,
                f"{c['domain']}-{i}",
                c["first"] + "\n\n" + v["text"],
                cfg,
                ext,
                "belief",
                c["belief"],
                {1: c["first_label"], 2: v["label"]},
            )
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    live = parser.parse_args().live
    if live:
        manifest = json.loads((DATA / "hashes.json").read_text())
        for path, digest in manifest.items():
            if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
                raise ValueError("Input differs from frozen protocol")
    run(live)
