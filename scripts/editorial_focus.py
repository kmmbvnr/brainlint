"""Offline scoring by default. Live opt-in is confined to the frozen original passages."""

import argparse
import json
import os
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.goals import DecisionsBackend, request_key
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.record_decisions import decision_cost

DATA = Path(__file__).resolve().parents[1] / "docs/research/editorial-focus"
RECORDS = DATA / "goals.json"
GOALS = {
    "adopter": "Operate the system correctly.",
    "maintainer": "Maintain the system and understand why operators use each step.",
}


CUT_PROMPT = (
    "Should the writer delete this whole sentence for this reader? Answer yes only if removing "
    "it would preserve the task, evidence, qualifications, useful explanation and intended action. "
    "Keep examples and analogies that explain a needed step. Prefer no if the passage belongs in "
    "a shorter form or a note. Pure filler and unrelated details can be deleted."
)


class RecordedGoals(DecisionsBackend):
    def answers(self, body, names, description):
        if self.revised:
            body["questions"][0]["instructions"] = CUT_PROMPT
        key = request_key(body)
        if key in self.saved:
            self.recordings = self.saved
        else:
            if self.client is None or os.getenv("BRAINLINT_OFFLINE") == "1":
                raise ValueError("Missing offline response")
            self.recordings = None
            cost = sum(decision_cost(r["usage"]) for r in self.saved.values())
            if (
                len(self.saved) >= 76
                or cost + (2048 + len(json.dumps(body).encode())) * 0.125e-6 > 0.1
            ):
                raise ValueError("Study cap reached")
        scores = super().answers(body, names, description)
        if key not in self.saved:
            self.saved[key] = self.responses[key]
            RECORDS.write_text(json.dumps(self.saved, sort_keys=True) + "\n")
        return scores


def run(live):
    readers = [
        dict(id=k, stereotype=k, goal=v, load_ceiling=3, informativeness_floor=0)
        for k, v in GOALS.items()
    ]
    readers[0]["audience"] = "primary"
    saved = json.loads(RECORDS.read_text()) if RECORDS.exists() else {}
    client = None
    if live:
        from openai import OpenAI

        client = OpenAI(max_retries=0, timeout=45)
    cases = json.loads((DATA / "cases.json").read_text())
    cases.append(json.loads((DATA / "holdout.json").read_text()))
    for case in cases:
        concepts = {}
        if case["id"] == "scale":
            concepts = {"tare": {"label": "tare"}}
            readers = [
                dict(
                    id=k,
                    stereotype=st,
                    goal="Record a correct shipping weight.",
                    overlay={"tare": lv},
                    load_ceiling=3,
                    informativeness_floor=0,
                )
                for k, st, lv in [
                    ("novice", "First-day dispatcher unfamiliar with tare.", 0),
                    ("experienced", "Dispatcher who routinely calculates net weight.", 3),
                ]
            ]
            readers[0]["audience"] = "primary"
        for mode in ("default", "profiles", "opt-in", "revised"):
            cfg = load_config(
                overrides={}
                if mode == "default"
                else {
                    "personas": readers,
                    "concepts": concepts,
                    "rules": {"RED002": {"enabled": mode in ("opt-in", "revised")}},
                }
            )
            backend = RecordedGoals(cfg.llm["pricing"], client=client)
            backend.revised = mode == "revised"
            backend.saved = saved
            rows = case["rows"]
            fixture = ReplayFixture(
                extractions=[
                    {
                        "text": s,
                        "extraction": {"role": role, "claims": [] if role == "filler" else [s]},
                    }
                    for s, role, *_ in rows
                ]
            )
            result = lint(
                make_source("control.txt", "\n\n".join(r[0] for r in rows), "text"),
                cfg,
                extractor=ReplayExtractor(fixture),
                decider=RuleDecider(cfg, goal=backend if mode in ("opt-in", "revised") else None),
            )
            for step in result.analysis.steps:
                for reader in step.personas:
                    hits = [
                        s.rule_id for s in reader.decision.candidates if s.rule_id.startswith("RED")
                    ]
                    shown = [
                        d.rule_id
                        for d in result.diagnostics
                        if d.rule_id.startswith("RED")
                        and d.metrics.get("sentence") == step.sentence.id
                        and reader.persona_id in d.metrics.get("personas", [])
                    ]
                    print(case["id"], mode, step.sentence.id, reader.persona_id, hits, shown)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    run(parser.parse_args().record)
