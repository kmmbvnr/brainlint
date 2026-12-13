"""Offline by default. Invoke only on the frozen panel in an approved research worktree."""

import argparse
import contextlib
import io
import json
import os
import random
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from meter import Ledger, Meter
from panel import HERE, digest, encode, readings

from brainlint import cli, llm

ARMS = ("cli", "gpt-6-astra", "gpt-6-luna")
PROMPT = """Read the numbered document for this specific reader. Their prior is reliable.
Report author-facing edits in document order in the language of the passage.
Use LOD002 for a necessary missing inference or premise and LOD003 for an
unexplained term used as known. Use OTHER for other blocking problems.
Give the line of first difficulty, why it blocks this reader and a minimal
safe edit. Consider subsequent explanations when advising the author.
Do not invent facts. Return an empty findings list if no edit is needed."""
FIELDS = {
    "line": {"type": "integer"},
    "rule": {"type": "string", "enum": ["LOD002", "LOD003", "OTHER"]},
    "reason": {"type": "string"},
    "edit": {"type": "string"},
}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["findings"],
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": FIELDS,
                "additionalProperties": False,
                "required": list(FIELDS),
            },
        }
    },
}


def direct(client, model, c):
    payload = {"reader": c["reader"], "text": list(enumerate(c["lines"], 1))}
    response = client.responses.create(
        model=model,
        store=False,
        reasoning={"effort": "low"},
        max_output_tokens=1000,
        input=[{"role": "system", "content": PROMPT}, {"role": "user", "content": encode(payload)}],
        text={
            "format": {"type": "json_schema", "name": "findings", "strict": True, "schema": SCHEMA}
        },
    )
    raw = response.output_text
    try:
        findings = json.loads(raw)["findings"]
        if not isinstance(findings, list):
            raise ValueError
        for f in findings:
            if (
                type(f["line"]) is not int
                or not 1 <= f["line"] <= len(c["lines"])
                or f["rule"] not in FIELDS["rule"]["enum"]
                or not f["reason"].strip()
                or not f["edit"].strip()
            ):
                raise ValueError
    except (KeyError, TypeError, ValueError, AttributeError):
        return {"error": "invalid output", "raw": raw}
    return {"findings": findings}


def production(client, c, folder, replay=None):
    doc = folder / "text.txt"
    cfg = folder / "config.yaml"
    rec = folder / "recording.json"
    doc.write_text("\n".join(c["lines"]) + "\n")
    cfg.write_text(
        encode(
            dict(
                lang=c["lang"],
                concepts={"background": c["reader"]["prior"]},
                personas=[
                    dict(
                        id="target",
                        audience="primary",
                        stereotype=c["reader"]["stereotype"],
                        goal=c["reader"]["goal"],
                        load_ceiling=3,
                        informativeness_floor=0,
                        overlay={"background": 3},
                    )
                ],
            )
        )
    )
    args = ["check", str(doc), "--config", str(cfg), "--format", "json", "--decider", "luna"]
    if replay is None:
        args += ["--record", str(rec)]
    else:
        rec.write_text(encode(replay))
        args += ["--backend", "replay", "--fixtures", str(rec)]
    trace = []
    original = cli.lint

    def capture(*a, **kw):
        result = original(*a, **kw)
        for step in result.analysis.steps:
            decision = step.personas[0].decision
            trace.append(
                dict(withdrawn=decision.withdrawn, signals=[s.rule_id for s in decision.signals])
            )
        return result

    os.environ["BRAINLINT_CACHE"] = str(folder / "cache")
    with (
        patch.object(cli, "lint", capture),
        patch.object(llm, "make_openai_client", lambda *_a, **_kw: client),
        contextlib.redirect_stdout(io.StringIO()) as buf,
    ):
        rc = cli.main(args)
    if rc not in (0, 1):
        raise RuntimeError("CLI error")
    if len(trace) != len(c["lines"]):
        raise ValueError("Sentence alignment changed")
    findings = []
    for d in json.loads(buf.getvalue())["diagnostics"]:
        ev = (d["metrics"].get("evidence", {}).get("target") or [{}])[0]
        findings.append(
            dict(
                rule=d["rule_id"],
                line=d["line"],
                reason=ev.get("detail") or d["message"],
                edit=ev.get("edit") or "",
                message=d["message"],
            )
        )
    recording = json.loads(rec.read_text())
    recording["source"] = "text.txt"
    return dict(findings=findings, trace=trace, recording=recording)


def run(job):
    import openai

    name, arm, c, folder = job
    ledger = Ledger(folder / "cost.sqlite")
    with openai.OpenAI(max_retries=0, timeout=60) as sdk, tempfile.TemporaryDirectory() as tmp:
        meter = Meter(sdk, ledger, name)
        t = time.monotonic()
        try:
            data = production(meter, c, Path(tmp)) if arm == "cli" else direct(meter, arm, c)
        except Exception as exc:
            data = dict(error=type(exc).__name__)
        data.update(seconds=time.monotonic() - t, calls=meter.calls)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(data))
        return name, data.get("error"), ledger.total()


def verify(manifest):
    for line in (HERE / manifest).read_text().splitlines():
        expected, name = line.split()
        if digest((HERE / name).read_text()) != expected:
            raise ValueError(f"Lock mismatch: {name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    verify("first.sha256")
    verify("run.sha256")
    folder = HERE / "raw"
    jobs = [
        (f"{rep}-{arm}-{c['case']}", arm, c, folder)
        for c in readings()
        for arm in ARMS
        for rep in range(3)
    ]
    random.Random(438).shuffle(jobs)
    print(len(jobs), "jobs", flush=True)
    if not args.live:
        return
    if llm.offline() or not os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_BASE_URL"):
        raise RuntimeError("Requires approved online environment")
    folder.mkdir(exist_ok=True)
    ledger = Ledger(folder / "cost.sqlite")
    pending = [job for job in jobs if not (folder / f"{job[0]}.json").exists()]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for offset in range(0, len(pending), args.workers):
            batch = pending[offset : offset + args.workers]
            results = list(pool.map(run, batch))
            if any(err for _, err, _ in results):
                raise RuntimeError(results)
            print(offset + len(batch), ledger.total(), flush=True)


if __name__ == "__main__":
    main()
