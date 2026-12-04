"""Record replay fixtures for the QA golden cases with the live extraction backend (#5).

    set -a; . /path/to/.env; set +a      # OPENAI_API_KEY, never committed
    uv run python scripts/record_golden.py [CASE_ID ...]

Writes tests/fixtures/golden/<case>.json. Responses are cached, so re-running is free unless
the prompt, the model or a case changed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

from brainlint.backends import RecordedExtraction, Recorder, build_backends, save_recording
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import read_source

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "golden"
OUT = ROOT / "tests" / "fixtures" / "golden"


def record(case_path: Path) -> dict:
    case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
    config = load_config(
        overrides={
            "lang": case["language"],
            "concepts": case.get("concepts") or {},
            "personas": case["personas"],
            "llm": {"backend": "openai"},
        }
    )
    extractor, decider = build_backends(config)
    records: list[RecordedExtraction] = []
    text = case_path.parent / case["text"]
    result = lint(read_source(str(text), "markdown"), config, Recorder(extractor, records), decider)
    source = text.relative_to(ROOT).as_posix()
    save_recording(OUT / f"{case['id']}.json", records, source=source, config=config)
    return result.summary["llm"]


def main(argv: list[str]) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cases = sorted(GOLDEN.glob("*.yaml"))
    if argv:
        cases = [c for c in cases if c.stem in argv]
    total = 0.0
    for case in cases:
        usage = record(case)
        total += usage["estimated_cost_usd"] or 0
        print(case.stem, json.dumps({k: usage[k] for k in ("calls", "cache_hits")}), flush=True)
    print(f"estimated cost: ${total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
