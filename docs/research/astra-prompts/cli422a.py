"""Shipped CLI with the Markdown parser and an explicit belief when supplied."""

import contextlib
import io
import json
import os
from json import dumps as encode
from unittest.mock import patch

from brainlint import cli, llm


def production(client, c, folder, replay=None):
    doc = folder / ("text.rst" if c["rst"] else "text.md")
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
                        misconceptions=[dict(id="expectation", text=c["reader"]["belief"])]
                        if c["reader"]["belief"]
                        else [],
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
    assert trace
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
    recording["source"] = "text.rst" if c["rst"] else "text.md"
    return dict(findings=findings, trace=trace, recording=recording)
