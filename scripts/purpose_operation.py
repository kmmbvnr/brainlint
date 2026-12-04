"""Offline replay of the single prospective #196 purpose/operation decision."""

import argparse
import hashlib
import json
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.diagnostics import LineIndex
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls, NoCache

DATA = Path("docs/research/purpose-operation")
PROMPT = """Does the current operation on the identified entity produce evidence for the
specific outcome promised in the prior sentence, for this reader? Compare what is
actually observed or computed with the required property. Related properties of the
same entity can be insufficient. If the promised property or binding is underspecified
and the relation cannot be resolved, abstain. A contribution that directly produces
useful evidence may serve a goal even if more work follows. Return serves, insufficient,
or abstain. Quote the shortest semantically complete, verbatim spans: purpose and its
entity from the prior sentence; operation (including measured property) and its entity
from the current sentence. A context-resolved pronoun is allowed. Empty strings for
unavailable evidence. In the passage language briefly explain the relation to the writer.
Do not invent observations, measurements or reader priors."""
FIELDS = {
    key: {"type": "string"}
    for key in ("purpose", "prior_entity", "operation", "current_entity", "advice")
}
FIELDS["decision"] = {"type": "string", "enum": ["serves", "insufficient", "abstain"]}


def classify(calls, item):
    response = calls.create(
        model="gpt-6-luna",
        store=False,
        reasoning={"effort": "none"},
        input=[
            {"role": "system", "content": PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    {key: item[key] for key in ("lang", "prior", "prefix", "current")},
                    ensure_ascii=False,
                ),
            },
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "operation_evidence",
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
        pred = json.loads(response.output_text)
    except json.JSONDecodeError:
        return {"status": "unavailable", "raw_text": response.output_text, "spans": {}}
    if not isinstance(pred, dict) or any(not isinstance(pred.get(k), str) for k in FIELDS):
        return {"status": "unavailable", "raw": pred, "spans": {}}
    spans = {}
    for field, source in (
        ("purpose", "prefix"),
        ("prior_entity", "prefix"),
        ("operation", "current"),
        ("current_entity", "current"),
    ):
        quote = pred[field]
        sentence = item[source]
        if quote and sentence.count(quote) == 1:
            start = sentence.index(quote)
            spans[field] = [start, start + len(quote)]
    status = pred["decision"]
    if status not in ("serves", "insufficient", "abstain"):
        status = "unavailable"
    elif status != "abstain" and len(spans) != 4:
        status = "ungrounded"
    return dict(status=status, raw=pred, spans=spans)


def run(live):
    path = DATA / "inputs.json"
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "085e668b1ffc766b332024aada864e14284f532daac7acfc13bff68c7e1bd99f"
    ):
        raise ValueError("Frozen input mismatch")
    cases = json.loads(path.read_text())
    fixture = ReplayFixture.load("docs/research/purpose-before-mechanism/readme-replay.json")
    first, second = [r.text for r in fixture.extractions]
    cases["README"] = {
        "lang": "en",
        "prior": "General reader.",
        "prefix": first,
        "current": second,
        "text": "# brainlint\n\n" + first + " " + second + "\n",
    }
    calls = Calls(live, directory=DATA, budget=0.015, max_calls=37)
    result = {}
    for case, item in cases.items():
        reader = {
            "id": "target",
            "audience": "primary",
            "stereotype": item["prior"],
            "load_ceiling": 3,
            "informativeness_floor": 0,
        }
        cfg = load_config(
            overrides={"lang": item["lang"], **({"personas": [reader]} if case != "README" else {})}
        )
        if case == "README":
            ext = ReplayExtractor(fixture)
        else:
            ext = make_openai_extractor(cfg.llm, client=calls)
            ext.cache = NoCache()
            ext.offline_only = False
        actual = lint(make_source(case, item["text"], "markdown"), cfg, ext, RuleDecider(cfg))
        step = actual.analysis.steps[-1]
        if step.sentence.text != item["current"]:
            raise ValueError("Current sentence split unexpectedly")
        pred = classify(calls, item)
        emitted = [d.to_dict() for d in actual.diagnostics if d.rule_id == "QUD001"]
        flags = [
            s.sentence.id
            for s in actual.analysis.steps
            if any(sig.rule_id == "QUD001" for sig in s.personas[0].decision.candidates)
        ]
        sid = step.sentence.id
        emitted_here = any(d["metrics"].get("sentence") == sid for d in emitted)
        index = LineIndex(item["text"])
        result[case] = dict(
            current_span=step.sentence.span,
            current_location=index.position(step.sentence.span[0]),
            role=step.extraction.role,
            qud_candidates=flags,
            ordinary=emitted,
            proposed=[
                d
                for d in emitted
                if not (pred["status"] == "serves" and d["metrics"].get("sentence") == sid)
            ],
            current_ordinary=emitted_here,
            current_proposed=emitted_here and pred["status"] != "serves",
            judgment=pred,
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    run(p.parse_args().live)
