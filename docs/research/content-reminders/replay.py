"""Offline decision-point interventions using a fixed panel directory and research coding."""

import argparse
import contextlib
import io
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from brainlint.cli import main
from brainlint.rules.decider import RuleDecider

HERE = Path(__file__).resolve().parent
ARMS = ("clock", "gloss", "count", "competition", "section", "event")


def run(root, paths, arm, codes):
    decide = RuleDecider.decide
    trace = []
    visits = {}
    entities = {}
    sentences = {}
    output = io.StringIO()

    def intercept(decider, sentence, extraction, persona, state):
        prior_visits = visits.setdefault(persona.id, {})
        seen = entities.setdefault(persona.id, [])
        history = sentences.setdefault(persona.id, [])
        candidate = state.model_copy(deep=True)
        for ref in extraction.used:
            concept = candidate.concepts.get(ref.concept)
            if concept is None or ref.concept not in prior_visits:
                continue
            index, section = prior_visits[ref.concept]
            intervening = set().union(*seen[index + 1 :]) if seen[index + 1 :] else set()
            conditions = {
                "gloss": codes.get("gloss") == sentence.text,
                "count": bool(intervening - {ref.concept}),
                "competition": any(
                    text == codes.get("competition") for text in history[index + 1 :]
                ),
                "section": section != sentence.section,
                "event": any(text == codes.get("event") for text in history[index + 1 :]),
            }
            if conditions.get(arm):
                concept.cold = arm != "gloss"
            trace.append(
                {
                    "text": sentence.text,
                    "id": sentence.id,
                    "cold_before": state.concepts[ref.concept].cold,
                    "taught": concept.taught,
                    "cold_after": concept.cold,
                    "named_between": sorted(intervening - {ref.concept}),
                    "previous": concept.last_seen,
                    "conditions": conditions,
                }
            )
        if not trace or trace[-1]["id"] != sentence.id:
            trace.append({"text": sentence.text, "id": sentence.id})
        named = {
            ref.concept
            for ref in (*extraction.introduced, *extraction.used)
            if ref.named and ref.span
        }
        seen.append(named)
        history.append(sentence.text)
        for concept_id in named:
            prior_visits[concept_id] = (len(seen) - 1, sentence.section)
        return decide(decider, sentence, extraction, persona, candidate)

    args = [
        "check",
        str(root / paths["source"]),
        "--backend",
        "replay",
        "--fixtures",
        str(root / paths["record"]),
        "--config",
        str(root / paths["config"]),
        "--format",
        "json",
    ]
    with (
        patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
        contextlib.redirect_stdout(output),
        patch.object(RuleDecider, "decide", intercept)
        if arm != "native"
        else contextlib.nullcontext(),
    ):
        status = main(args)
    if status not in (0, 1):
        raise ValueError(output.getvalue())
    diagnostics = [
        {k: d[k] for k in ("rule_id", "line", "message")}
        for d in json.loads(output.getvalue())["diagnostics"]
    ]
    return {"findings": diagnostics, "trace": trace}


def replay(root, long_gap=False):
    manifest = json.loads((root / "manifest.json").read_bytes())
    coding = json.loads((HERE / "coding.json").read_bytes())
    results = {}
    for name, paths in manifest.items():
        rows = json.loads((root / paths["record"]).read_bytes())["extractions"]
        codes = {kind: rows[n - 1]["text"] for kind, n in coding.get(name, {}).items()}
        with tempfile.TemporaryDirectory() as temp:
            current = root
            if long_gap:
                current = Path(temp)
                lang = json.loads((root / paths["config"]).read_bytes())["lang"]
                phrase = "paper on the desk" if lang == "en" else "бумага лежит на столе"
                filler = ", ".join([phrase] * 150) + "."
                source = (root / paths["source"]).read_text()
                target = rows[-1]["text"]
                before, marker, after = source.rpartition(target)
                assert marker
                (current / paths["source"]).write_text(before + filler + "\n\n" + target + after)
                padded = [*rows[:-1], {"text": filler, "extraction": {"role": "claim"}}, rows[-1]]
                (current / paths["record"]).write_text(json.dumps({"extractions": padded}))
                (current / paths["config"]).write_bytes((root / paths["config"]).read_bytes())
            results[name] = {arm: run(current, paths, arm, codes) for arm in ARMS}
            native = run(current, paths, "native", codes)
            assert native["findings"] == results[name]["clock"]["findings"]
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", type=Path)
    parser.add_argument("--long-gap", action="store_true")
    args = parser.parse_args()
    print(json.dumps(replay(args.panel, args.long_gap), ensure_ascii=False, indent=2))
