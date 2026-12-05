"""Prefix-only decision over externally supplied source spans and proposition identities."""

import json
import os
import subprocess
import sys


def baseline(source, fixture, config):
    cmd = [
        sys.executable,
        "-m",
        "brainlint",
        "check",
        str(source),
        "--config",
        str(config),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--format",
        "json",
    ]
    report = subprocess.run(
        cmd, capture_output=True, text=True, env={**os.environ, "BRAINLINT_OFFLINE": "1"}
    )
    if report.returncode not in (0, 1):
        raise ValueError(report.stderr or report.stdout)
    return [
        {k: row[k] for k in ("start", "end", "line", "rule_id", "message")}
        for row in json.loads(report.stdout)["diagnostics"]
    ]


def compare(source, events, preview, priors=()):
    facts = {key: {"prior": True} for key in priors}
    findings = []
    trace = []
    for clause in sorted((e for e in events if e["kind"] == "body"), key=lambda e: e["span"]):
        start, end = clause["span"]
        assert 0 <= start < end <= len(source)
        visible = dict(facts)
        if preview:
            for item in events:
                if item["kind"] != "structure" or item["visible_at"] > start:
                    continue
                left, right = item["span"]
                assert 0 <= left < right <= len(source)
                for key in item.get("provides", []):
                    visible[key] = {"structure": [left, right], "visible_at": item["visible_at"]}
        missing = [key for key in clause.get("requires", []) if key not in visible]
        trace.append({"clause": [start, end], "available": visible, "missing": missing})
        if missing:
            findings.append(
                {
                    "start": start,
                    "end": end,
                    "line": 1 + source.count("\n", 0, start),
                    "rule_id": "dependency",
                    "message": clause["prompt"],
                }
            )
        for key in clause.get("provides", []):
            facts[key] = {"prose": [start, end]}
    return {"findings": findings, "trace": trace}
