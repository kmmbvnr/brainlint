"""Record offline LunaDecider replay archives for the 30 goldens and 12 D9 docs (#381).

    set -a; . .env; set +a
    uv run python scripts/record_luna_gate.py

Writes compact archives:
- tests/fixtures/luna_gate/goldens.tar.gz (30 golden cases, default 5 rules)
- tests/fixtures/luna_gate/d9.tar.gz      (12 D9 documents, default 5 rules)
"""

from __future__ import annotations

import io
import json
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS  # noqa: E402

from brainlint.backends import (  # noqa: E402
    RecordedExtraction,
    Recorder,
    ReplayFixture,
    build_backends,
)
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import read_source  # noqa: E402

GOLDEN = ROOT / "tests" / "golden"
OUT = ROOT / "tests" / "fixtures" / "luna_gate"
D9_BUNDLE = ROOT / "qa/reports/d9-evaluation/runtime.tar.gz"


def _fixture_bytes(
    *,
    source: str,
    config,
    records: list[RecordedExtraction],
    goal_responses: dict,
    reader_decisions: dict,
) -> bytes:
    provenance = {
        "backend": config.backend,
        "decider": "luna",
        "lang": config.lang,
        "date": date.today().isoformat(),
        "model": str(config.llm["model"]),
        "reasoning_effort": str(config.llm.get("reasoning_effort")),
    }
    fixture = ReplayFixture(
        source=source,
        recorded_with=provenance,
        extractions=records,
        goal_responses=goal_responses,
        reader_decisions=reader_decisions,
    )
    payload = fixture.model_dump(mode="json", exclude_none=True)
    return (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _write_archive(path: Path, entries: list[tuple[str, bytes]]) -> None:
    with tarfile.open(path, "w:gz") as archive:
        for name, raw in sorted(entries):
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            info.mtime = 0
            archive.addfile(info, io.BytesIO(raw))


def record_golden(case_path: Path) -> tuple[str, bytes, float]:
    case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
    cfg = load_config(
        overrides={
            "lang": case["language"],
            "decider": "luna",
            "llm": {"backend": "openai"},
            "concepts": case.get("concepts") or {},
            "personas": case["personas"],
        }
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    records: list[RecordedExtraction] = []
    text_path = case_path.parent / case["text"]
    res = lint(read_source(str(text_path), "markdown"), cfg, Recorder(ext, records), dec)
    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
    raw = _fixture_bytes(
        source=text_path.relative_to(ROOT).as_posix(),
        config=cfg,
        records=records,
        goal_responses=dec.goal.responses if dec.goal else {},
        reader_decisions=dec.responses,
    )
    print(f"golden {case['id']:28s} ${usd:.4f}", flush=True)
    return f"{case['id']}.json", raw, usd


def record_d9(cfg_path: Path) -> tuple[str, bytes, float]:
    doc_id = cfg_path.stem
    md_path = CORPUS / f"{doc_id}.md"
    cfg = load_config(
        str(cfg_path),
        overrides={
            "decider": "luna",
            "llm": {"backend": "openai"},
            "rules": {
                "LOD002": {"enabled": True},
                "LOD003": {"enabled": True},
                "MIS001": {"enabled": True},
                "REF001": {"enabled": True},
                "RED001": {"enabled": True},
            },
        },
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    records: list[RecordedExtraction] = []
    res = lint(read_source(str(md_path), "markdown"), cfg, Recorder(ext, records), dec)
    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
    raw = _fixture_bytes(
        source=f"{doc_id}.md",
        config=cfg,
        records=records,
        goal_responses=dec.goal.responses if dec.goal else {},
        reader_decisions=dec.responses,
    )
    print(
        f"d9     {doc_id:32s} diags={len(res.diagnostics):2d} ${usd:.4f}",
        flush=True,
    )
    return f"{doc_id}.json", raw, usd


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cases = sorted(GOLDEN.glob("*.yaml"))
    with ThreadPoolExecutor(max_workers=6) as pool:
        golden_rows = list(pool.map(record_golden, cases))
    _write_archive(OUT / "goldens.tar.gz", [(n, b) for n, b, _ in golden_rows])
    g_usd = sum(u for _, _, u in golden_rows)

    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(D9_BUNDLE) as tf:
            tf.extractall(tmp, filter="data")
        doc_configs = sorted((Path(tmp) / "configs").glob("*.yaml"))
        with ThreadPoolExecutor(max_workers=4) as pool:
            d9_rows = list(pool.map(record_d9, doc_configs))
    _write_archive(OUT / "d9.tar.gz", [(n, b) for n, b, _ in d9_rows])
    d9_usd = sum(u for _, _, u in d9_rows)

    g_kb = (OUT / "goldens.tar.gz").stat().st_size / 1024
    d9_kb = (OUT / "d9.tar.gz").stat().st_size / 1024
    print(
        f"\nDone: goldens=${g_usd:.4f} ({g_kb:.1f} KiB), "
        f"d9=${d9_usd:.4f} ({d9_kb:.1f} KiB), total=${g_usd + d9_usd:.4f}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
