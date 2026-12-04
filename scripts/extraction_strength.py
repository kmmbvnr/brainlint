"""Run #236 ordinary CLI arms one document at a time with a shared spend ledger."""

import argparse
import hashlib
import json
import os
import time
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import yaml

from brainlint.cli import main as cli
from scripts.measurement_extraction import dump

BASE = Path(__file__).resolve().parents[1] / "docs/research"
DATA = BASE / "extraction-strength"
PANEL = ("B07", "B10", "B09", "B03", "B17", "B18", "B01", "B14", "P01")
EXTRA = ("B07", "B10", "B09", "B03", "P01", "B17", "B18", "B01", "B14")
MODELS = {
    "none": "gpt-6-luna",
    "luna": "gpt-6-luna",
    "sol": "gpt-6.2-sol",
    "astra": "gpt-6.2-astra",
}
RATES = {"gpt-6-luna": (0.1, 0.01, 0.5), "gpt-6.2-sol": (2, 0.1, 10), "gpt-6.2-astra": (8, 0.4, 40)}
LIMIT = 0.50
FIX = DATA / "fixtures"


class Meter:
    def __init__(self):
        from openai import OpenAI

        self.client = OpenAI(max_retries=0, timeout=90)
        self.responses = self
        self.path = DATA / "ledger.json"
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else {}

    def create(self, **kw):
        kw["max_output_tokens"] = 1100
        model = kw["model"]
        rates = RATES[model]
        payload = json.dumps(kw, ensure_ascii=False, sort_keys=True).encode()
        key = hashlib.sha256(payload).hexdigest()
        if key not in self.rows:
            reserve = ((len(payload) + 2048) * rates[0] + 1100 * rates[2]) / 1e6
            if sum(r["charge"] for r in self.rows.values()) + reserve > LIMIT:
                raise ValueError("aggregate reservation limit")
            self.rows[key] = {"charge": reserve, "model": model, "first_case": self.case}
            dump(self.path, self.rows)
            start = time.monotonic()
            result = self.client.responses.create(**kw)
            elapsed = time.monotonic() - start
            u = result.usage
            cached = u.input_tokens_details.cached_tokens
            charge = (
                (u.input_tokens - cached) * rates[0]
                + cached * rates[1]
                + u.output_tokens * rates[2]
            ) / 1e6
            self.rows[key].update(
                text=result.output_text,
                charge=charge,
                seconds=round(elapsed, 3),
                input=u.input_tokens,
                cached=cached,
                output=u.output_tokens,
                reasoning_tokens=u.output_tokens_details.reasoning_tokens,
                actual_model=result.model,
            )
            dump(self.path, self.rows)
        r = self.rows[key]
        return SimpleNamespace(
            output_text=r["text"],
            usage=SimpleNamespace(
                input_tokens=r["input"],
                output_tokens=r["output"],
                input_tokens_details=SimpleNamespace(cached_tokens=r["cached"]),
            ),
        )


def case_data(k):
    folder = "example-ablation" if k == "P01" else "operation-binding"
    return json.loads((BASE / folder / "inputs.json").read_text())[k]


def invoke(args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli(args)
    if code not in (0, 1):
        raise ValueError(err.getvalue() or out.getvalue())
    return out.getvalue()


def document(k, arm, work, meter):
    c = case_data(k)
    model = MODELS[arm]
    known = [next(iter(c["concepts"]))] if k == "P01" else list(c["concepts"])
    cfg = {
        "lang": c["lang"],
        "llm": {"model": model, "reasoning_effort": "none" if arm == "none" else "low"},
        "concepts": {i: {"label": v} for i, v in c["concepts"].items()},
        "personas": [
            dict(
                id=r,
                goal=c["goal"],
                stereotype=p,
                audience="primary" if r == "novice" else "secondary",
                overlay={i: 2 for i in known} if r == "knowledgeable" else {},
                load_ceiling=3,
                informativeness_floor=0,
            )
            for r, p in c["priors"].items()
        ],
    }
    text = Path(k + ".txt")
    text.write_text(c["text"])
    config = work / "config.yaml"
    config.write_text(yaml.safe_dump(cfg))
    args = ["check", str(text), "--config", str(config)]
    fixture = FIX / f"{k}-{arm}.json"
    if meter and not fixture.exists():
        meter.case = k
        pending = work / "pending.json"
        with patch("openai.OpenAI", return_value=meter):
            live = invoke([*args, "--backend", "openai", "--record", str(pending)])
        data = json.loads(pending.read_text())
        data["source"] = k
        dump(fixture, data)
    else:
        live = None
    replay = [*args, "--backend", "replay", "--fixtures", str(fixture)]
    warnings = invoke(replay)
    if live is not None and live != warnings:
        raise ValueError("live/replay mismatch")

    def replace(s):
        return s.replace(str(text), k)

    return {
        "warnings": replace(warnings),
        "summary": replace(invoke([*replay, "--reader-summary", "--explain"])),
        "diagnostics": json.loads(invoke([*replay, "--format", "json"]))["diagnostics"],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--arm", choices=MODELS)
    p.add_argument("--case", choices=PANEL)
    a = p.parse_args()
    meter = Meter() if a.live else None
    with TemporaryDirectory() as tmp, chdir(tmp), patch.dict(os.environ, {"BRAINLINT_CACHE": tmp}):
        for k in [a.case] if a.case else EXTRA if a.arm == "astra" else PANEL:
            for arm in [a.arm] if a.arm else ["none", "luna", "sol"]:
                if not a.live and not (FIX / f"{k}-{arm}.json").exists():
                    continue
                result = document(k, arm, Path(tmp), meter)
                for d in result["diagnostics"]:
                    d["path"] = k
                print(json.dumps({"case": k, "arm": arm, **result}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
