"""Run the published passage study through the ordinary CLI, offline by default."""

import argparse
import hashlib
import json
import os
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from brainlint.backends import build_backends
from brainlint.cli import main
from brainlint.config import load_config
from brainlint.diagnostics import LineIndex
from brainlint.linter import lint
from brainlint.passage import passage_review, review_status
from brainlint.sources import read_source
from scripts.measurement_extraction import dump
from scripts.record_decisions import decision_cost

DATA = Path("docs/research/publication-transfer")
CASES = ["rust-old.md", "django-old.rst", "rust-control.md", "rust-new.md", "django-new.rst"]


class Meter:
    """Reserve each transport request before dispatch, retaining failed reservations."""

    def __init__(self, client):
        self.client = client
        self.responses = self
        self.path = DATA / "usage.json"
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else []

    def reserve(self, kind, body):
        rate = 1.25e-7 if kind == "decisions" else 1e-7
        reservation = (len(json.dumps(body, ensure_ascii=False).encode()) + 2048) * rate
        if kind == "responses":
            reservation += 1400 * 5e-7
        if sum(r["cost"] for r in self.rows) + reservation > 0.03:
            raise ValueError("Study budget exhausted")
        self.rows.append({"kind": kind, "cost": reservation, "pending": True})
        dump(self.path, self.rows)

    def settle(self, usage, cost):
        self.rows[-1].update(usage=usage, cost=cost, pending=False)
        dump(self.path, self.rows)

    def create(self, **kwargs):
        kwargs["max_output_tokens"] = 1400
        self.reserve("responses", kwargs)
        res = self.client.responses.create(**kwargs)
        u = res.usage
        cached = u.input_tokens_details.cached_tokens
        self.settle(
            {
                "input_tokens": u.input_tokens,
                "cached_tokens": cached,
                "output_tokens": u.output_tokens,
            },
            (u.input_tokens - cached) * 1e-7 + cached * 1e-8 + u.output_tokens * 5e-7,
        )
        return res

    def post(self, path, **kwargs):
        if path != "/decisions":
            raise ValueError("Unexpected endpoint")
        self.reserve("decisions", kwargs["body"])
        res = self.client.post(path, **kwargs)
        self.settle(res["usage"], decision_cost(res["usage"]))
        return res


def execute(live):
    folder = DATA / "records"
    folder.mkdir(exist_ok=True)
    for filename in CASES:
        source = DATA / "texts" / filename
        profile = filename.split("-")[0]
        fixture = folder / (source.stem + ".json")
        argv = [
            "check",
            str(source),
            "--config",
            str(DATA / (profile + ".yaml")),
            "--passage-review",
        ]
        argv += (
            ["--backend", "openai", "--record", str(fixture)]
            if live
            else ["--backend", "replay", "--fixtures", str(fixture)]
        )
        buffer = StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        if code not in (0, 1):
            raise ValueError(f"CLI failed on {filename} with exit {code}")
        print(buffer.getvalue(), end="")


def audit():
    for filename in CASES:
        path = DATA / "texts" / filename
        cfg = load_config(
            str(DATA / (filename.split("-")[0] + ".yaml")),
            overrides={
                "llm": {
                    "backend": "replay",
                    "fixtures": str(DATA / "records" / (path.stem + ".json")),
                }
            },
        )
        extractor, decider = build_backends(cfg)
        result = lint(read_source(str(path)), cfg, extractor, decider)
        index = LineIndex(result.source_text)
        candidates = []
        for step in result.analysis.steps:
            decision = step.personas[0].decision
            if any(signal.rule_id == "RED002" for signal in decision.candidates):
                s = step.sentence
                candidates.append(
                    {
                        "sentence": s.id,
                        "line": index.position(s.span[0])[0],
                        "span": s.span,
                        "role": step.extraction.role,
                        "text": s.text,
                    }
                )
        print(
            json.dumps(
                {
                    "file": filename,
                    "sentences": len(result.analysis.steps),
                    "evaluated": review_status(result, cfg, decider),
                    "candidates": candidates,
                    "displayed": passage_review(result),
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--live", action="store_true")
    modes.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    if args.audit:
        audit()
    elif args.live:
        import openai

        if os.environ.get("BRAINLINT_OFFLINE") == "1":
            raise ValueError("Offline mode requested")
        for name, sha in json.loads((DATA / "hashes.json").read_text()).items():
            if hashlib.sha256((DATA / name).read_bytes()).hexdigest() != sha:
                raise ValueError("Frozen input changed")
        os.environ["BRAINLINT_CACHE"] = "/private/tmp/brainlint-193-public-cache"
        meter = Meter(openai.OpenAI(max_retries=0))
        with patch.object(openai, "OpenAI", return_value=meter):
            execute(True)
    else:
        execute(False)
