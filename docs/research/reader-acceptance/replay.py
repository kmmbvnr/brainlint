"""Run ordinary or tentative per-reader advance through the offline CLI."""

import argparse
import io
import json
from collections import defaultdict
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint import pipeline
from brainlint.cli import main
from brainlint.models import Mastery, Role
from brainlint.rules.decider import RuleDecider

FAILURES = {"LOD001", "LOD002", "LOD003", "MIS001"}


def norm(text):
    return text.strip(" .").casefold()


def blockers(decider, sentence, extraction, state, candidates):
    result = {}
    for signal in candidates:
        rule = signal.rule_id
        if rule not in FAILURES:
            continue
        if rule == "LOD001":
            items = [r.concept for r in decider.terms.loaded_refs(sentence, extraction, state)]
        elif rule == "LOD003":
            items = signal.concepts
        elif rule == "LOD002":
            items = [norm(signal.detail)]
        else:
            items = [
                m.id
                for m in extraction.misconceptions
                if m.relation == "contradicts" and m.id in state.beliefs
            ]
        result[rule] = set(items) or {None}
    return result


def release(pending, state, sentence, extraction, clock):
    definitions = {r.concept for r in extraction.introduced if r.span}
    demonstrated = definitions.copy()
    if extraction.role == Role.EXAMPLE:
        demonstrated.update(r.concept for r in extraction.used if r.span)
    claims = {norm(c) for c in extraction.claims}
    addressed = {m.id for m in extraction.misconceptions if m.relation == "addresses"}
    links = []
    for row in pending[:]:
        repairs = {
            norm(r.premise)
            for r in extraction.repairs or ()
            if r.earlier == row["earlier"] and r.evidence.strip() and r.evidence in sentence.text
        }
        evidence = {
            "LOD003": definitions,
            "LOD001": demonstrated,
            "MIS001": addressed,
            "LOD002": claims | repairs,
        }
        for rule, needed in row["needed"].items():
            needed.difference_update(evidence[rule])
        if any(row["needed"].values()):
            continue
        state.claims.update(row["claims"])
        for cid, level in row["gains"].items():
            concept = state.concepts[cid]
            if not concept.taught:
                concept.mentions = [clock]
            concept.taught = True
            if concept.level < level:
                concept.level = level
                if level == Mastery.OPERATIONAL:
                    concept.operational_at = sentence
        links.append({"earlier": row["earlier"], "repair": sentence.id})
        pending.remove(row)
    return links


def cli(args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        status = main(args)
    if status not in (0, 1):
        raise RuntimeError(status)
    return json.loads(buf.getvalue())


def replay(args, tentative):
    ordinary = cli(args)
    steps, sources = [], []
    pending = defaultdict(list)
    at = {}
    decide = RuleDecider.decide
    advance = pipeline.advance
    source_advance = pipeline._TextState.advance

    def record_source(source, sentence, extraction):
        source_advance(source, sentence, extraction)
        sources.append({"sentence": sentence.id, "claims": list(source.claims)})

    def record_decision(decider, sentence, extraction, persona, state):
        decision = decide(decider, sentence, extraction, persona, state)
        at[persona.id] = (
            blockers(decider, sentence, extraction, state, decision.candidates),
            [s.rule_id for s in decision.candidates],
        )
        return decision

    def step(state, persona, sentence, extraction, clock, number, names=None):
        blocked, candidates = at[persona.id]
        held = pending[persona.id]
        before = set(state.claims)
        links = []
        if tentative and blocked:
            ids = (
                extraction.concept_ids()
                if extraction.role == Role.EXAMPLE
                else [r.concept for r in extraction.introduced]
            )
            gain = Mastery.OPERATIONAL if extraction.role == Role.EXAMPLE else Mastery.HEARD_OF
            gains = {
                cid: gain
                for cid in ids
                if state.level(cid) < gain
                or not (cid in state.concepts and state.concepts[cid].taught)
            }
            held.append(
                {
                    "earlier": sentence.id,
                    "needed": blocked,
                    "gains": gains,
                    "claims": set(extraction.claims) - before,
                }
            )
            exposure = extraction.model_copy(
                update={
                    "claims": [],
                    "introduced": [],
                    "used": [*extraction.introduced, *extraction.used],
                    "role": None,
                }
            )
            events = advance(state, persona, sentence, exposure, clock, number, names)
            state.previous_role = extraction.role
        else:
            events = advance(state, persona, sentence, extraction, clock, number, names)
            if tentative:
                links = release(held, state, sentence, extraction, clock)
        steps.append(
            {
                "reader": persona.id,
                "sentence": sentence.id,
                "raw_candidates": candidates,
                "accepted_before": sorted(before),
                "accepted": sorted(state.claims),
                "pending": [r["earlier"] for r in held],
                "links": links,
                "concepts": {
                    k: {"level": int(v.level), "taught": v.taught}
                    for k, v in state.concepts.items()
                },
            }
        )
        return events

    with (
        patch.object(RuleDecider, "decide", record_decision),
        patch.object(pipeline, "advance", step),
        patch.object(pipeline._TextState, "advance", record_source),
    ):
        output = cli(args)
    if not tentative and output != ordinary:
        raise ValueError("instrumentation changed CLI result")
    return {"report": output, "steps": steps, "source": sources}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("text", "config", "record", "output"):
        p.add_argument(arg, type=Path)
    p.add_argument("--tentative", action="store_true")
    options = p.parse_args()
    flags = [
        "check",
        str(options.text),
        "--config",
        str(options.config),
        "--fixtures",
        str(options.record),
        "--backend",
        "replay",
        "--format",
        "json",
        "--explain",
        "--reader-summary",
    ]
    options.output.write_text(
        json.dumps(replay(flags, options.tentative), ensure_ascii=False, indent=2)
    )
