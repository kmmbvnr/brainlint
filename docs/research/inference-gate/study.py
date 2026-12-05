"""Controlled switch on frozen full-prefix advice. No future lines in either model input."""

import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import yaml

from brainlint.cli import main as check

OLD = Path(__file__).resolve().parents[1] / "warrant-first"
spec = importlib.util.spec_from_file_location("warrant258", OLD / "run.py")
fixed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixed)

GATE = """Classify what the CURRENT sentence is doing, given only its earlier text.
A supplied fact, observation, definition, condition, setup, question, or instruction to collect
data is premise_only if it does not also draw a result. Do not question a stipulated fact
merely because it could be checked in real life. An inference uses evidence to assert a result,
prediction, recommendation or derived quantity, even without an explicit connective.
A sentence containing a given and a derived claim is mixed: inspect its inferential clause.
Classify a conclusion regardless of whether it is warranted, already explained, or easy.
Return the verbatim inferential clause from current (empty for premise_only) and a brief reason.
Do not issue editorial advice."""
GATE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["kind", "clause", "reason"],
    "properties": {
        "kind": {"type": "string", "enum": ["premise_only", "inference", "mixed"]},
        "clause": {"type": "string"},
        "reason": {"type": "string"},
    },
}


def classify(meter, payload):
    response = meter.create(
        model=fixed.MODEL,
        reasoning={"effort": "none"},
        store=False,
        input=[
            {"role": "system", "content": GATE},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {"type": "json_schema", "name": "gate", "strict": True, "schema": GATE_SCHEMA}
        },
    )
    if response.status != "completed":
        raise ValueError("incomplete classification")
    value = json.loads(response.output_text)
    if value["kind"] == "premise_only":
        if value["clause"].strip():
            raise ValueError("unexpected inferential clause")
    elif not value["clause"].strip() or value["clause"] not in payload["current"]:
        raise ValueError("unanchored clause")
    return value


def observe(meter, out, panel, key, lines, reader, past=None):
    prefix = []
    decisions = []
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        payload = {"earlier": list(prefix), "current": line}
        digest = hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()
        meter.label = f"{panel}:gate/{digest}"
        gate = fixed.once(
            out / f"gate-{digest}.json", lambda payload=payload: classify(meter, payload)
        )
        if past is None:
            meter.label = f"{panel}:warrant/{key}/{line_number}"
            data = {"reader": reader, **payload}
            decision = fixed.once(
                out / f"warrant-{key}-{line_number}.json",
                lambda data=data: fixed.evaluate(meter, data),
            )
        else:
            decision = past[str(line_number)]
        suppressed = gate["status"] == "complete" and gate["response"]["kind"] == "premise_only"
        decisions.append(
            {
                "line": line_number,
                "gate_id": digest,
                "gate": gate,
                "warrant": decision,
                "pass": not suppressed,
            }
        )
        prefix.append(line)
    return decisions


def ordinary(meter, key, text, config, out):
    stream = StringIO()
    with patch("openai.OpenAI", return_value=meter), redirect_stdout(stream):
        rc = check(
            [
                "check",
                str(text),
                "--config",
                str(config),
                "--backend",
                "openai",
                "--record",
                str(out / f"record-{key}.json"),
                "--format",
                "json",
            ]
        )
    if rc not in (0, 1):
        raise ValueError("CLI unavailable")
    return json.loads(stream.getvalue())


def main(panel, source, out):
    out.mkdir(exist_ok=True)
    os.environ["BRAINLINT_CACHE"] = str(out / "cache")
    meter = fixed.Meter(out)
    if panel == "retro":
        data = json.loads(gzip.decompress((OLD / "evidence.json.gz").read_bytes()))
        for key, reading in data["readings"].items():
            text = data["sources"][key.split("-")[0]]
            rows = observe(meter, out, panel, key, text.splitlines(), None, reading["warrant"])
            fixed.save(out / f"retro-{key}.json", rows)
        return
    for config in sorted(source.glob("*.yaml")):
        key = config.stem
        text = source / (key.rsplit("-", 1)[0] + ".txt")
        settings = yaml.safe_load(config.read_text())
        reader = {k: settings.get(k) for k in ("lang", "concepts", "personas")}
        meter.label = "cli/" + key
        fixed.once(
            out / f"cli-{key}.json",
            lambda key=key, text=text, config=config: ordinary(meter, key, text, config, out),
        )
        rows = observe(meter, out, panel, key, text.read_text().splitlines(), reader)
        fixed.save(out / f"fresh-{key}.json", rows)
        print(key, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("panel", choices=["fresh", "retro"])
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    main(args.panel, args.source, args.out)
