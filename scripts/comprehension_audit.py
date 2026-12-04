"""#209 live CLI acquisition and offline matched state-policy comparisons."""

import argparse
import hashlib
import json
import os
import re
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.cli import main as cli
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.reader import advance
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls

DATA = Path("docs/research/comprehension-audit")
OPERATION = re.compile(r"[:÷×=*/]|\b(?:divid\w*|multipli\w*|per|times|ratio|equals?)\b", re.I)
ORDERS = {
    "absent": ["task"],
    "incidental": ["incidental", "task"],
    "worked": ["worked", "task"],
    "late": ["incidental", "task", "premise"],
}


def settings(c):
    return {
        "lang": "en",
        "concepts": {c["id"]: {"label": c["label"]}},
        "personas": [
            {
                "id": reader,
                "audience": "primary" if reader == "novice" else "secondary",
                "stereotype": reader,
                "overlay": {c["id"]: level},
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
            for reader, level in [("novice", 0), ("experienced", 2)]
        ],
    }


def supplied(c, order):
    rows = []
    for key in order:
        t = c[key]
        ref = {"concept": c["id"], "surface": c["label"]}
        e = {
            "role": "example"
            if key in ("incidental", "worked")
            else "instruction"
            if key == "task"
            else "claim",
            "used": [] if key in c.get("no_target", []) else [ref],
            "claims": [t],
        }
        if key == "task":
            e["prerequisites"] = [
                {"concept": c["id"], "stated_in_text": False, "proposition": c["premise"]}
            ]
        rows.append({"text": t, "extraction": e})
    return ReplayFixture(extractions=rows)


def compare(c, order, fixture, alternative):
    trace = {}

    def observe(state, persona, sentence, extraction, end_time, number):
        old = state.level(c["id"])
        if sentence.text == c["task"]:
            trace[persona.id] = {"entry_level": int(old)}
        advance(state, persona, sentence, extraction, end_time, number)
        if (
            alternative
            and extraction.role == "example"
            and c["id"] in extraction.concept_ids()
            and not (
                len(re.findall(r"\d+(?:\.\d+)?", sentence.text)) >= 2
                and OPERATION.search(sentence.text)
            )
        ):
            state.concepts[c["id"]].level = old

    cfg = load_config(overrides=settings(c))
    text = "\n\n".join(c[k] for k in order)
    with patch("brainlint.pipeline.advance", observe):
        result = lint(
            make_source("control", text, "text"), cfg, ReplayExtractor(fixture), RuleDecider(cfg)
        )
    for outcome in result.analysis.reader_outcomes:
        rid = outcome["reader"]
        trace[rid]["history"] = [
            (e["kind"], e["line"], e.get("earlier"), e.get("premise"))
            for e in outcome["history"]
            if e["kind"] in ("gap", "connection", "repair")
        ]
        trace[rid]["warnings"] = [
            (d.rule_id, d.line, d.column)
            for d in result.diagnostics
            if rid in d.metrics.get("personas", [])
        ]
    return trace


def run(live):
    source = DATA / "cases.json"
    if (
        hashlib.sha256(source.read_bytes()).hexdigest()
        != (DATA / "cases.sha256").read_text().strip()
    ):
        raise ValueError("Cases differ from frozen inputs")
    cases = json.loads(source.read_text())
    if live:
        os.environ["BRAINLINT_CACHE"] = "/private/tmp/brainlint209-extraction"
    transport = Calls(live, directory=DATA, budget=0.02, max_calls=28)
    for c in cases:
        for name, variant in ORDERS.items():
            order = c.get("common", []) + variant
            record = DATA / (c["id"] + "-" + name + ".json")
            with TemporaryDirectory() as tmp:
                cfg = Path(tmp) / "config.yaml"
                cfg.write_text(yaml.safe_dump(settings(c)))
                text = Path(tmp) / "control.txt"
                text.write_text("\n\n".join(c[k] for k in order))
                args = ["check", str(text), "--config", str(cfg), "--format", "json"]
                args += (
                    ["--backend", "openai", "--record", str(record)]
                    if live
                    else ["--backend", "replay", "--fixtures", str(record)]
                )
                capture = StringIO()
                with patch("openai.OpenAI", return_value=transport), redirect_stdout(capture):
                    if cli(args) not in (0, 1):
                        raise ValueError(f"CLI failed for {record}")
                payload = json.loads(capture.getvalue())
            actual = ReplayFixture.load(record)
            for arm, fixture in [("supplied", supplied(c, order)), ("ordinary_extraction", actual)]:
                for alt in (False, True):
                    print(
                        json.dumps(
                            dict(
                                topic=c["id"],
                                order=name,
                                evidence=arm,
                                policy="qualified" if alt else "shipped",
                                roles=[r.extraction.role for r in fixture.extractions],
                                trace=compare(c, order, fixture, alt),
                                cli=[
                                    (d["rule_id"], d["line"], d["column"])
                                    for d in payload["diagnostics"]
                                ],
                            ),
                            ensure_ascii=False,
                        )
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
