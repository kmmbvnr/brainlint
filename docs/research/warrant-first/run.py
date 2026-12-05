"""Run one metered trial over all source positions and the retained triplets."""

import argparse
import hashlib
import json
import os
import time
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import openai
import yaml

from brainlint.cli import main as check

CAP = 0.45
MODEL = "gpt-6-luna"
PROMPT = """Review the CURRENT sentence for the specified reader, using only information
available at this point. First assess what the evidence warrants: identify the entity,
conditions, relevant evidence, and what the current assertion needs. Distinguish a justified
inference from a conclusion the supplied evidence does not establish. Uncertainty does not
establish falsity. A question, setup, observation or hypothesis need not assert its answer.
Then choose the smallest useful author action here. For a justified but unexplained inference
that this reader cannot reconstruct, explain the missing step. If a factual conclusion exceeds
the evidence, qualify it or request the specific check. If already clear or no change is
needed here, choose none. Preserve predictions and demonstrations. Give a short concrete
reason and edit in the passage language, or empty strings for none. Never assume a future line."""
FIELDS = ["entity", "conditions", "evidence", "needed", "action", "reason", "edit"]
SCHEMA = {
    "type": "object",
    "properties": {k: {"type": "string"} for k in FIELDS},
    "additionalProperties": False,
    "required": FIELDS,
}
SCHEMA["properties"]["action"]["enum"] = ["explain", "qualify_or_verify", "none"]


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


class Meter:
    def __init__(self, out):
        self.responses = self
        self.client = openai.OpenAI(max_retries=0, timeout=60)
        self.path = out / "ledger.json"
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else []
        self.label = ""

    def create(self, **params):
        if params["model"] != MODEL or params.get("store") is not False:
            raise ValueError("unexpected request")
        params["max_output_tokens"] = 1400 if self.label.startswith("cli/") else 360
        params["service_tier"] = "default"
        payload = json.dumps(params, sort_keys=True, ensure_ascii=False).encode()
        reserve = ((len(payload) + 1024) * 0.10 + params["max_output_tokens"] * 0.50) / 1e6
        if sum(r["usd"] for r in self.rows) + reserve > CAP:
            raise ValueError("budget reached")
        row = dict(label=self.label, request=hashlib.sha256(payload).hexdigest(), usd=reserve)
        self.rows.append(row)
        save(self.path, self.rows)
        start = time.monotonic()
        res = self.client.responses.create(**params)
        usage = res.usage
        i, c, o = usage.input_tokens, usage.input_tokens_details.cached_tokens, usage.output_tokens
        row.update(
            usd=((i - c) * 0.1 + c * 0.01 + o * 0.5) / 1e6,
            input=i,
            cached=c,
            output=o,
            seconds=time.monotonic() - start,
            status=res.status,
        )
        save(self.path, self.rows)
        return res


def evaluate(meter, context):
    res = meter.create(
        model=MODEL,
        reasoning={"effort": "none"},
        store=False,
        input=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
        ],
        text={
            "format": {"type": "json_schema", "name": "warrant", "strict": True, "schema": SCHEMA}
        },
    )
    if res.status != "completed":
        raise ValueError("incomplete response")
    decision = json.loads(res.output_text)
    if decision["action"] != "none" and not all(decision[k].strip() for k in ("reason", "edit")):
        raise ValueError("missing advice")
    return decision


def once(path, call):
    if not path.exists():
        save(path, {"status": "unavailable"})
        try:
            save(path, {"status": "complete", "response": call()})
        except Exception as exc:
            save(path, {"status": "unavailable", "error": type(exc).__name__})
    return json.loads(path.read_text())


def main(manifest, out):
    out.mkdir(exist_ok=True)
    os.environ["BRAINLINT_CACHE"] = str(out / "cache")
    meter = Meter(out)
    for key, paths in json.loads(manifest.read_text()).items():
        source, config = (Path(paths[k]) for k in ("text", "config"))
        settings = yaml.safe_load(config.read_text())
        reader = {k: settings.get(k) for k in ("lang", "concepts", "personas")}
        record = out / f"{key}-record.json"

        def ordinary(source=source, config=config, record=record):
            output = StringIO()
            with patch("openai.OpenAI", return_value=meter), redirect_stdout(output):
                rc = check(
                    [
                        "check",
                        str(source),
                        "--config",
                        str(config),
                        "--backend",
                        "openai",
                        "--record",
                        str(record),
                        "--format",
                        "json",
                    ]
                )
            if rc not in (0, 1):
                raise ValueError("CLI unavailable")
            return json.loads(output.getvalue())

        meter.label = "cli/" + key
        once(out / f"{key}-cli.json", ordinary)
        lines = source.read_text().splitlines()
        observations = json.loads(record.read_text())["extractions"] if record.exists() else []
        prefix = []
        for i, line in enumerate(lines, 1):
            if not line.strip():
                continue
            for arm in ("warrant", "triplets"):
                if arm == "warrant":
                    data = {"reader": reader, "earlier": prefix, "current": line}
                else:
                    # Frozen extraction records are sentence keyed. Never search future records.
                    matching = [
                        r
                        for r in observations[len(prefix) : len(prefix) + 1]
                        if r["text"].strip() == line.strip()
                    ]
                    if len(matching) != 1:
                        save(out / f"{key}-{arm}-{i}.json", {"status": "no_aligned_observation"})
                        continue
                    parts = matching[0]["extraction"].get("prerequisites", [])
                    triplets = [
                        {k: p.get(k) for k in ("given", "target", "proposition")}
                        for p in parts
                        if all(p.get(k) for k in ("given", "target", "proposition"))
                    ]
                    if not triplets:
                        save(out / f"{key}-{arm}-{i}.json", {"status": "no_triplet"})
                        continue
                    data = {"reader": reader, "current_extracted_prerequisites": triplets}
                meter.label = f"{arm}/{key}/{i}"
                once(out / f"{key}-{arm}-{i}.json", lambda data=data: evaluate(meter, data))
            prefix.append(line)
        print(key, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.manifest, args.out)
