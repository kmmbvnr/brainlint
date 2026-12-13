"""Execute one isolated agent per pass. No project cwd, file tools or session history."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import guide
from guide import encode

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
MODELS = {"B": "claude-sonnet-5-5", "C": "claude-sonnet-5-5", "D": "claude-haiku-5-5"}
PLAIN = (
    "Review this text for this reader in one request. "
    + guide.READ.replace("Only flag the current range.", "")
    + " "
    + guide.TERM.replace("only ", "")
    + " "
    + guide.COMMON
    + " "
    + guide.FORMAT
    + " Return JSON only."
)


def session(folder, model, phase, content, limit):
    cmd = [
        "claude",
        "-p",
        "--model",
        model,
        "--effort",
        "low",
        "--tools",
        "",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--setting-sources",
        "",
        "--system-prompt",
        "Execute the user request.",
        "--max-budget-usd",
        str(limit),
        "--output-format",
        "json",
    ]
    if phase != "plain":
        cfg = dict(
            mcpServers=dict(
                review=dict(command=sys.executable, args=[str(HERE / "bridge470.py"), phase])
            )
        )
        cmd += ["--mcp-config", encode(cfg), "--allowedTools", "mcp__review__brainlint"]
    proc = subprocess.run(
        cmd, input=content, text=True, cwd=folder, capture_output=True, timeout=160
    )
    r = json.loads(proc.stdout)
    return dict(
        phase=phase,
        input=content,
        output=r.get("result", ""),
        usage=r["usage"],
        model=r["modelUsage"],
        usd=r["total_cost_usd"],
        error=r["is_error"],
        denied=len(r["permission_denials"]),
        turns=r["num_turns"],
    )


def run(c, arm, call):
    s = guide.init(c["lines"], c["reader"])
    if arm == "B":
        q = (
            PLAIN
            + "\n"
            + encode(dict(reader=c["reader"], text=guide.numbered(c["lines"], len(c["lines"]))))
        )
        raw = call("plain", q)
        try:
            rows = json.loads(
                raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            )
            if not isinstance(rows, list):
                raise ValueError
            for f in rows:
                if not isinstance(f, dict):
                    raise ValueError
                test = guide.init(c["lines"], c["reader"])
                test["ends"] = [len(c["lines"])]
                if f.get("rule") == "LOD003":
                    guide.answer(test, [])
                guide.answer(test, [f])
            return dict(findings=rows, complete=True)
        except (ValueError, TypeError):
            return dict(findings=[], complete=False)
    path = Path("reading.json")
    path.write_text(encode(s))
    for p in ("read", "term", "check"):
        if guide.phase(s) != p:
            break
        call(p, "brainlint start")
        s = json.loads(path.read_text())
    trace = Path("trace")
    return dict(
        s,
        complete=guide.phase(s) == "done",
        trace=[json.loads(x) for x in trace.read_text().splitlines()] if trace.exists() else [],
    )


def execute(c, arm, limit, save):
    start = time.monotonic()
    calls = []
    with tempfile.TemporaryDirectory() as tmp:
        import os

        prev = os.getcwd()
        os.chdir(tmp)

        def call(p, q):
            r = session(tmp, MODELS[arm], p, q, limit)
            calls.append(r)
            save(calls)
            return r["output"]

        try:
            row = run(c, arm, call)
        finally:
            os.chdir(prev)
    return dict(row, calls=calls, seconds=time.monotonic() - start)
