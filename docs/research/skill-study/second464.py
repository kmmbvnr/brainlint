"""Independent replacement ballot after the provider quota. No project access or tools."""

import json
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from host464 import RAW, encode, verify
from judge464 import PROMPT, packs, valid

MODEL = "claude-haiku-5-5"
BUDGET = 12
STRICT = (
    PROMPT
    + """
Every field must be nonempty. In applied always supply the changed span or precise
request even for an edit you reject. Return JSON only, without Markdown fences."""
)
lock = Lock()


def parsed(text):
    return text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()


def evaluate(i, payload):
    for k in range(3):
        path = RAW / f"second-{i}-{k}.json"
        if not path.exists():
            with lock:
                used = sum(
                    json.loads(p.read_text()).get("usd", 0.12) for p in RAW.glob("second-*.json")
                )
                if used + 0.12 > BUDGET:
                    raise RuntimeError("stop")
                path.write_text("{}")
            with tempfile.TemporaryDirectory() as folder:
                cmd = [
                    "claude",
                    "-p",
                    "--model",
                    MODEL,
                    "--tools",
                    "",
                    "--strict-mcp-config",
                    "--disable-slash-commands",
                    "--no-session-persistence",
                    "--setting-sources",
                    "",
                    "--system-prompt",
                    STRICT,
                    "--max-budget-usd",
                    "0.12",
                    "--output-format",
                    "json",
                ]
                t = time.monotonic()
                proc = subprocess.run(
                    cmd,
                    input=encode(payload),
                    text=True,
                    capture_output=True,
                    cwd=folder,
                    timeout=180,
                    check=True,
                )
                result = json.loads(proc.stdout)
                assert not result["is_error"] and result["num_turns"] == 1
                assert list(result["modelUsage"]) == [MODEL] and not result["permission_denials"]
                usage = result["usage"]
                row = dict(
                    raw=result["result"],
                    model=MODEL,
                    usd=result["total_cost_usd"],
                    seconds=time.monotonic() - t,
                    input=usage["input_tokens"],
                    output=usage["output_tokens"],
                    cached=usage.get("cache_read_input_tokens", 0),
                    written=usage.get("cache_creation_input_tokens", 0),
                )
                with lock:
                    path.write_text(encode(row))
                    print(i, k, row["usd"], flush=True)
        try:
            valid(parsed(json.loads(path.read_text())["raw"]), payload)
            return
        except (AssertionError, ValueError, KeyError, TypeError):
            continue
    raise ValueError(i)


if __name__ == "__main__":
    assert sys.argv[1:] == ["--live"]
    verify()
    work = packs(RAW, 947)
    with ThreadPoolExecutor(4) as pool:
        tasks = [pool.submit(evaluate, i, p) for i, p in enumerate(work)]
        for task in tasks:
            task.result()
