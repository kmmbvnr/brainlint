"""#228 prefix-only task and support binding, metered acquisition and offline replay."""

import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.models import ConceptState, Mastery, Prerequisite
from brainlint.procedure import ProcedureHistory
from brainlint.reader import advance, prepare
from brainlint.report import format_reader_summary, format_text
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls, NoCache

BASE = Path(__file__).resolve().parents[1] / "docs/research"
DATA = BASE / "operation-binding"
HASH = "7f88573182e6876b745b5db53179af75b2a462660ababb17fda12965ccca8221"
PROMPT = """Classify the current sentence only. 'task' asks the reader to derive a specified
local result for an entity from inputs; choose its convention ID from the labels, even
when the local rule is missing. 'direct' is a fully specified copy/action needing no
local convention. 'ambiguous' is a requested task with unclear result or owner. 'teaches'
explains a usable rule or demonstrates one instance linking inputs to the requested
result for the SAME owner. Naming a field or computing a neighboring result does not teach
the operation. 'other' is scene-setting, observation or mention. Copy short verbatim
contiguous quotes for owner, inputs and result from current (exact punctuation/case).
For teaches also quote the transformation from current. For task: identify required
output without inventing a local formula. If earlier text teaches the SAME operation
for the SAME owner and result, give its sentence ID in support; else leave empty.
When teaching a missing rule later give the earlier task sentence ID in repairs.
Never use a future sentence. If no ID fits, use empty. Use empty strings for
inapplicable fields. The labels define vocabulary only and do not establish a rule."""
FIELDS = {
    k: {"type": "string"}
    for k in ("id", "owner", "inputs", "result", "transformation", "support", "repairs")
}
FIELDS["kind"] = {"type": "string", "enum": ["task", "direct", "ambiguous", "teaches", "other"]}


def settings(c, known):
    return load_config(
        overrides={
            "lang": c["lang"],
            "concepts": {k: {"label": v} for k, v in c["concepts"].items()},
            "personas": [
                dict(
                    id=k,
                    stereotype=v,
                    goal=c["goal"],
                    overlay={cid: 2 for cid in known} if k == "knowledgeable" else {},
                    audience="primary" if k == "novice" else "secondary",
                    load_ceiling=3,
                    informativeness_floor=0,
                )
                for k, v in c["priors"].items()
            ],
        }
    )


def observation(calls, model, c, prefix, s):
    # Alphabetical IDs avoid preserving a target-first input ordering.
    payload = {
        "vocabulary": dict(sorted(c["concepts"].items())),
        "before": prefix,
        "current": {s.id: s.text},
    }
    response = calls.create(
        model=model,
        store=False,
        reasoning={"effort": "none"},
        input=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "binding",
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
        raw = json.loads(response.output_text)
        kind = raw["kind"]
        if kind in ("teaches", "task"):
            keys = ["owner", "inputs", "result"]
            if kind == "teaches":
                keys.append("transformation")
            if raw["id"] not in c["concepts"] or not all(
                raw[k].strip() and raw[k] in s.text for k in keys
            ):
                kind = "invalid"
        return {"status": kind, "raw": raw}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {"status": "malformed", "raw": {}}


def render(k, c, cfg, records, obs, arm):
    source = make_source(k, c["text"], "text")
    replay = ReplayExtractor(ReplayFixture(extractions=records))
    extract = replay.extract
    observe = ProcedureHistory.observe
    recent = {}
    active = {}
    restore = {}
    requirements = {}
    priors = {p.id: p.overlay for p in cfg.require_personas().personas}

    def read(s, context):
        e = extract(s, context)
        o = obs[s.id]
        raw = o["raw"]
        if arm == "shipped":
            return e
        if o["status"] == "task":
            cid = raw["id"]
            reason = (
                f"Как по данным «{raw['inputs']}» получить результат «{raw['result']}» "
                f"для «{raw['owner']}»?"
                if c["lang"] == "ru"
                else f"How do the inputs “{raw['inputs']}” determine “{raw['result']}” "
                f"for “{raw['owner']}”?"
            )
            requirements[s.id] = (cid, reason)
            p = Prerequisite(concept=cid, proposition=reason, stated_in_text=False)
            evidence = recent.get(raw["support"])
            active.clear()
            active.update(cid=cid, stamp=evidence[1] if evidence and evidence[0] == cid else None)
            return e.model_copy(update={"prerequisites": [p]})
        active.clear()
        if o["status"] == "teaches":
            recent[s.id] = (raw["id"], s)
        if o["status"] in ("direct", "ambiguous") or (
            o["status"] == "invalid" and raw.get("kind") == "task"
        ):
            return e.model_copy(update={"prerequisites": []})
        return e

    def prepare_step(state, e, now, number, memory):
        if arm == "both" and active:
            cid = active["cid"]
            item = state.concepts.setdefault(cid, ConceptState(level=Mastery.UNKNOWN))
            restore[id(state)] = (cid, item.level, item.operational_at)
            # Configured knowledge is independent of acquired example credit.
            level = priors[state.persona_id].get(cid, 0)
            item.level = Mastery.OPERATIONAL if level >= 2 or active["stamp"] else Mastery.UNKNOWN
            item.operational_at = None if level >= 2 else active["stamp"]
        prepare(state, e, now, number, memory)

    def finish(state, persona, s, e, end, number):
        if saved := restore.pop(id(state), None):
            cid, level, stamp = saved
            state.concepts[cid].level = level
            state.concepts[cid].operational_at = stamp
        advance(state, persona, s, e, end, number)

    def match(history, s, e, state, index, text, previous):
        o = obs[s.id]
        if arm == "both" and o["status"] == "teaches":
            ref = o["raw"]["repairs"]
            req = requirements.get(ref)
            if req and req[0] == o["raw"]["id"]:
                key = req[1].strip(" .").casefold()
                gap = history.pending.get(key)
                if gap and gap["sentence"] == ref:
                    a, b = s.span
                    history.events.append(
                        dict(
                            kind="repair",
                            earlier=ref,
                            premise=req[1],
                            text=req[1],
                            source=s.text,
                            sentence=s.id,
                            section=s.section,
                            start=a,
                            end=b,
                            line=index.position(a)[0],
                        )
                    )
                    del history.pending[key]
        observe(history, s, e, state, index, text, previous)

    with (
        patch.object(replay, "extract", read),
        patch("brainlint.pipeline.prepare", prepare_step),
        patch("brainlint.pipeline.advance", finish),
        patch.object(ProcedureHistory, "observe", match),
    ):
        result = lint(source, cfg, replay, RuleDecider(cfg))
    return {
        "warnings": format_text([result]),
        "summary": format_reader_summary([result], detailed=True),
        "diagnostics": [
            [d.line, d.rule_id, d.message, d.metrics.get("personas", [])]
            for d in result.diagnostics
        ],
        "history": {
            o["reader"]: [e for e in o["history"] if e["kind"] in ("gap", "repair", "connection")]
            for o in result.analysis.reader_outcomes
        },
    }


def run(live):
    inputs = DATA / "inputs.json"
    if hashlib.sha256(inputs.read_bytes()).hexdigest() != HASH:
        raise ValueError("unapproved cases")
    cases = json.loads(inputs.read_text())
    old = BASE / "example-ablation"
    oldcases = json.loads((old / "inputs.json").read_text())
    oldrows = json.loads((old / "recordings.json").read_text())
    cases.update({k: oldcases[k] for k in ("P01", "P04", "P06")})
    calls = Calls(live, directory=DATA, budget=0.035, max_calls=150)
    out = {}
    for k, c in cases.items():
        cfg = settings(c, list(c["concepts"]) if k.startswith("B") else [next(iter(c["concepts"]))])
        rows = []
        extractor = (
            ReplayExtractor(ReplayFixture(extractions=oldrows[k]))
            if k in oldrows
            else make_openai_extractor(cfg.llm, client=calls)
        )
        if k not in oldrows:
            extractor.cache = NoCache()
            extractor.offline_only = False
        grab = extractor.extract

        def capture(s, context, grab=grab, rows=rows):
            e = grab(s, context)
            rows.append({"text": s.text, "extraction": e.model_dump(mode="json")})
            return e

        with patch.object(extractor, "extract", capture):
            shipped = lint(make_source(k, c["text"], "text"), cfg, extractor, RuleDecider(cfg))
        prefix = {}
        obs = {}
        for s in shipped.analysis.sentences:
            obs[s.id] = observation(calls, cfg.llm["model"], c, prefix, s)
            prefix[s.id] = s.text
        arms = {arm: render(k, c, cfg, rows, obs, arm) for arm in ("shipped", "task", "both")}
        assert arms["shipped"]["warnings"] == format_text([shipped])
        out[k] = {"observations": obs, "records": rows, "arms": arms}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
