"""#439. CLI output, isolated vetoes and direct comparisons. No network by default."""

import argparse
import contextlib
import hashlib
import io
import json
import os
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

from cuts_panel import HERE, cases, encode

from brainlint import cli, llm, shorten
from brainlint.config import load_config
from brainlint.shorten import ShortenVerifier, _tokens
from brainlint.sources import make_source
from brainlint.splitter import split_source

sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from meter import Ledger, Meter

CAP = 16_000_000
ARMS = ("cli", "gpt-6-astra", "gpt-6-luna")
PROMPTS = {
    "advice": """Read the document for this reader. Identify sentences that only repeat information
or add nothing for this goal and could safely be deleted. Preserve necessary framing, examples,
qualifications, motivation and references. Return deletion recommendations in reading order,
each with line number and reason in the original language. If none, return an empty list.""",
    "isolated": """Judge only the specified single deletion. Would the remaining document still work
for this reader without losing a needed fact, example, step, reference, purpose, motivation,
source or qualification? Return safe=true only when the deletion is harmless. Give the reason
in the original language.""",
    "shorten": """Shorten the supplied document by about 25 percent to the requested word count.
Preserve the author's purpose, all essential information, motivation, qualifications, steps and
sources for this reader. Do not introduce facts or change the meaning. Keep the original language.
Return only the revised passage in the text field.""",
}


def schema(**properties):
    return dict(
        type="object", properties=properties, required=list(properties), additionalProperties=False
    )


TEXT = {"type": "string"}
SCHEMAS = {
    "advice": schema(cuts=dict(type="array", items=schema(line={"type": "integer"}, reason=TEXT))),
    "isolated": schema(safe={"type": "boolean"}, reason=TEXT),
    "shorten": schema(text=TEXT),
}


def jobs():
    for c in cases():
        tasks = [("advice", 0)]
        if not c["role"]:
            tasks += [("shorten", 0)] + [("isolated", i + 1) for i in range(len(c["lines"]))]
        for task, line in tasks:
            for arm in ARMS:
                for k in range(3):
                    name = f"{task}-{c['case']}-{line}-{arm}-{k}"
                    yield name, c, task, line, arm, k


def direct(client, c, task, line, arm):
    lines = c["lines"]
    payload = dict(reader=c["reader"], document=list(enumerate(lines, 1)))
    if task == "shorten":
        payload.update(target_words=round(len(_tokens("\n".join(lines))) * 0.75))
    if task == "isolated":
        payload.update(remove_line=line, remaining=lines[: line - 1] + lines[line:])
    resp = client.responses.create(
        model=arm,
        store=False,
        reasoning={"effort": "low"},
        max_output_tokens=1000,
        input=[
            dict(role="system", content=PROMPTS[task]),
            dict(role="user", content=encode(payload)),
        ],
        text={"format": dict(type="json_schema", name=task, strict=True, schema=SCHEMAS[task])},
    )
    try:
        data = json.loads(resp.output_text)
        if task == "advice" and (
            not isinstance(data["cuts"], list)
            or any(
                type(v["line"]) is not int
                or not 1 <= v["line"] <= len(lines)
                or not v["reason"].strip()
                for v in data["cuts"]
            )
        ):
            raise ValueError
        if task == "isolated" and (type(data["safe"]) is not bool or not data["reason"].strip()):
            raise ValueError
        if task == "shorten" and not isinstance(data["text"], str):
            raise ValueError
        return data
    except (TypeError, AttributeError, KeyError, ValueError):
        return dict(error="malformed", raw=resp.output_text)


def shipped(client, c, task, line, folder):
    text = "\n".join(c["lines"])
    source = make_source("note.txt", text, "txt")
    cfg = dict(
        lang=c["lang"],
        personas=[
            dict(
                id="target",
                audience="primary",
                **c["reader"],
                load_ceiling=3,
                informativeness_floor=0,
            )
        ],
    )
    if task == "isolated":
        config = load_config(overrides=cfg)
        sections, sentences = split_source(source)
        verdict = ShortenVerifier(config, client=client, k=2).verify_cut(
            text, sentences, sections, line - 1, config.require_personas().personas[0]
        )
        return dict(safe=verdict.allowed, detail=asdict(verdict))
    doc = folder / "note.txt"
    doc.write_text(text)
    path = folder / "config.yaml"
    path.write_text(encode(cfg))
    recording = folder / "recording.json"
    os.environ["BRAINLINT_CACHE"] = str(folder / "cache")
    args = [
        "check" if task == "advice" else "shorten",
        str(doc),
        "--config",
        str(path),
        "--format",
        "json",
    ]
    args += ["--record", str(recording)] if task == "advice" else ["--enumerate", "--k", "2"]
    with (
        patch.object(llm, "make_openai_client", lambda *_a, **_kw: client),
        patch.object(shorten, "make_openai_client", lambda *_a, **_kw: client),
        contextlib.redirect_stdout(io.StringIO()) as buf,
    ):
        rc = cli.main(args)
    if rc not in (0, 1):
        raise RuntimeError("CLI failed")
    data = json.loads(buf.getvalue())
    if task == "shorten":
        detail = data[0]
        detail["path"] = "note.txt"
        return dict(text=detail["shortened_text"], detail=detail)
    cuts = []
    for d in data["diagnostics"]:
        if d["rule_id"] == "RED001":
            ev = (d["metrics"].get("evidence", {}).get("target") or [{}])[0]
            cuts.append(
                dict(
                    line=d["line"],
                    reason=ev.get("detail") or d["message"],
                    edit=ev.get("edit") or d["message"],
                )
            )
    record = json.loads(recording.read_text())
    record["source"] = "note.txt"
    return dict(cuts=cuts, recording=record)


def perform(job):
    import openai

    name, c, task, line, arm, _k = job
    raw = HERE / "raw"
    ledger = Ledger(raw / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=60) as client, tempfile.TemporaryDirectory() as tmp:
        meter = Meter(client, ledger, name)
        start = time.monotonic()
        try:
            row = (
                shipped(meter, c, task, line, Path(tmp))
                if arm == "cli"
                else direct(meter, c, task, line, arm)
            )
        except Exception as exc:
            row = dict(error=type(exc).__name__)
        row.update(calls=meter.calls, seconds=time.monotonic() - start)
        with (raw / f"{name}.json").open("x") as out:
            out.write(encode(row))
        return name, row.get("error")


def verify():
    for manifest in ("original.sha256", "run.sha256"):
        for line in (HERE / manifest).read_text().splitlines():
            expected, file = line.split()
            if hashlib.sha256((HERE / file).read_bytes()).hexdigest() != expected:
                raise ValueError(file)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    verify()
    queue = list(jobs())
    random.Random(439).shuffle(queue)
    print(len(queue), "jobs", flush=True)
    if not args.live:
        return
    if llm.offline() or not os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_BASE_URL"):
        raise RuntimeError("Requires approved live environment")
    raw = HERE / "raw"
    raw.mkdir(exist_ok=True)
    ledger = Ledger(raw / "cost.sqlite", CAP)
    queue = [j for j in queue if not (raw / f"{j[0]}.json").exists()]
    with ProcessPoolExecutor(max_workers=18) as pool:
        for i in range(0, len(queue), 18):
            results = list(pool.map(perform, queue[i : i + 18]))
            failed = [r for r in results if r[1]]
            print(i + len(results), ledger.total(), flush=True)
            if failed:
                raise RuntimeError(failed)


if __name__ == "__main__":
    main()
