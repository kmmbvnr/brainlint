"""Offline reproducible extractor for #390 (golden LOD003 FPs + stratified D9 LOD003 sample).

Runs 100% offline against recorded `decider: luna` CI archives on origin/main:
    env -u OPENAI_API_KEY BRAINLINT_OFFLINE=1 .venv/bin/python \\
        docs/research/lod003-golden-fp/extract_pack.py

Outputs:
- docs/research/lod003-golden-fp/blind-pack.json
    Strictly blind input pack for independent adjudicators (ZERO golden keys,
    expected verdicts, auto-classes, or D9 QA annotations).
- docs/research/lod003-golden-fp/golden-key-lookup.json
    Separate key table used ONLY after blind adjudication to mechanically split
    agreed `d14_true_undefined` rows into Class 1 (`key_predates_d14`) vs
    Class 2 (`rule_competition`).
"""

from __future__ import annotations

import json
import re
import sys
import tarfile
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import read_source  # noqa: E402
from tests.quality_gate import (  # noqa: E402
    CORPUS,
    LUNA_D9_ARCHIVE,
    LUNA_GOLDENS_ARCHIVE,
    REFERENCE,
)

QUOTE_RE = re.compile(r"[“«]([^”»]+)[”»]")


def extract_quote(message: str) -> str:
    m = QUOTE_RE.search(message)
    return m.group(1) if m else ""


def format_numbered(text: str, *, start_line: int = 1, end_line: int | None = None) -> str:
    lines = text.splitlines()
    lo = max(1, start_line)
    hi = min(len(lines), end_line if end_line is not None else len(lines))
    return "\n".join(f"L{i}: {lines[i - 1]}" for i in range(lo, hi + 1))


def format_overlay(persona: dict[str, Any], concepts: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for cid, level in (persona.get("overlay") or {}).items():
        cinfo = concepts.get(cid)
        label = cinfo["label"] if isinstance(cinfo, dict) else (cinfo or cid)
        out[cid] = {"label": label, "level": level}
    return out


def extract_golden_lod003_fps() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    blind_rows: list[dict[str, Any]] = []
    key_lookup: dict[str, dict[str, Any]] = {}
    cases = sorted((ROOT / "tests" / "golden").glob("*.yaml"))
    assert len(cases) == 30

    with tempfile.TemporaryDirectory() as temp:
        g_root = Path(temp)
        with tarfile.open(LUNA_GOLDENS_ARCHIVE) as archive:
            archive.extractall(g_root, filter="data")

        for case_path in cases:
            case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
            cfg = load_config(
                overrides={
                    "lang": case["language"],
                    "decider": "luna",
                    "concepts": case.get("concepts") or {},
                    "personas": case["personas"],
                    "llm": {
                        "backend": "replay",
                        "fixtures": str(g_root / f"{case['id']}.json"),
                    },
                }
            )
            text_path = case_path.parent / case["text"]
            raw_text = text_path.read_text(encoding="utf-8")
            res = lint(read_source(str(text_path), "markdown"), cfg)

            # Map (sentence_num, persona_id) -> list of LOD003 Diagnostic objects
            lod_by_sp: dict[tuple[int, str], list[Any]] = defaultdict(list)
            for d in res.diagnostics:
                if d.rule_id != "LOD003":
                    continue
                anchors = [
                    n
                    for n, s in enumerate(res.analysis.sentences, 1)
                    if d.start < s.span[1] and s.span[0] < d.end
                ]
                for n in anchors:
                    for pid in d.metrics["personas"]:
                        lod_by_sp[(n, pid)].append(d)

            personas_by_id = {p["id"]: p for p in case["personas"]}
            concepts = case.get("concepts") or {}
            seen_windows: set[tuple[str, int, int, str]] = set()
            for row in case["sentences"]:
                for pid, expect in row["expect"].items():
                    n = row["n"]
                    lo, hi = expect.get("window", [n, n])
                    verdict = expect["verdict"]
                    wkey = (pid, lo, hi, verdict)
                    if wkey in seen_windows:
                        continue
                    seen_windows.add(wkey)
                    if expect["strict"] != "hard":
                        continue
                    accepted = {verdict}
                    for entry in case["sentences"][lo - 1 : hi]:
                        accepted.update(entry["expect"][pid].get("alternatives", []))
                    if "LOD003" in accepted:
                        continue

                    # Any LOD003 firing in this hard window counts as an FP per score_golden.
                    for sent_n in range(lo, hi + 1):
                        diags = lod_by_sp.get((sent_n, pid), [])
                        if not diags:
                            continue
                        # Deduplicate rule per sentence-persona (matching score_golden's set)
                        d = diags[0]
                        row_id = f"G{len(blind_rows) + 1:02d}"
                        p = personas_by_id[pid]
                        blind_rows.append(
                            {
                                "row_id": row_id,
                                "lang": case["language"],
                                "passage": format_numbered(raw_text),
                                "persona": {
                                    "id": pid,
                                    "stereotype": p["stereotype"],
                                    "goal": p["goal"],
                                    "overlay": format_overlay(p, concepts),
                                    "misconceptions": [
                                        m["text"] for m in (p.get("misconceptions") or [])
                                    ],
                                },
                                "diagnostic": {
                                    "rule_id": "LOD003",
                                    "line": d.line,
                                    "quote": extract_quote(d.message),
                                    "message": d.message,
                                },
                            }
                        )
                        key_lookup[row_id] = {
                            "case_id": case["id"],
                            "yaml_path": case_path.relative_to(ROOT).as_posix(),
                            "sentence_n": sent_n,
                            "window": [lo, hi],
                            "persona": pid,
                            "expected_verdict": verdict,
                            "existing_alternatives": sorted(accepted - {verdict}),
                            "line": d.line,
                            "quote": extract_quote(d.message),
                        }
    return blind_rows, key_lookup


def extract_d9_lod003_sample(
    target_n: int = 30,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_doc: dict[str, list[dict[str, Any]]] = {}
    doc_counts: dict[str, int] = {}
    total_all_rules = 0
    total_lod003 = 0

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        d9_root, rec_root = root / "d9", root / "rec"
        d9_root.mkdir()
        rec_root.mkdir()
        with tarfile.open(REFERENCE / "runtime.tar.gz") as archive:
            archive.extractall(d9_root, filter="data")
        with tarfile.open(LUNA_D9_ARCHIVE) as archive:
            archive.extractall(rec_root, filter="data")

        for cfg_path in sorted((d9_root / "configs").glob("*.yaml")):
            doc_id = cfg_path.stem
            cfg = load_config(
                str(cfg_path),
                overrides={
                    "decider": "luna",
                    "llm": {
                        "backend": "replay",
                        "fixtures": str(rec_root / f"{doc_id}.json"),
                    },
                    "rules": {
                        "LOD002": {"enabled": True},
                        "LOD003": {"enabled": True},
                        "MIS001": {"enabled": True},
                        "REF001": {"enabled": True},
                        "RED001": {"enabled": True},
                    },
                },
            )
            md_path = CORPUS / f"{doc_id}.md"
            raw_text = md_path.read_text(encoding="utf-8")
            res = lint(read_source(str(md_path), "markdown"), cfg)
            total_all_rules += len(res.diagnostics)

            raw_cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
            concepts = raw_cfg.get("concepts") or {}
            personas_by_id = {p["id"]: p for p in raw_cfg["personas"]}
            rows = []
            for d in res.diagnostics:
                if d.rule_id != "LOD003":
                    continue
                total_lod003 += 1
                pid = d.metrics["personas"][0]
                p = personas_by_id[pid]
                # Provide full reading context up to line + 2 lookahead lines (cap at 80 lines).
                ctx_start = max(1, d.line - 77)
                rows.append(
                    {
                        "doc_id": doc_id,
                        "lang": cfg.lang,
                        "context_window": format_numbered(
                            raw_text, start_line=ctx_start, end_line=d.line + 2
                        ),
                        "context_note": (
                            f"Lines {ctx_start}..{d.line + 2} of {doc_id}.md "
                            f"(flagged line is L{d.line})."
                        ),
                        "persona": {
                            "id": pid,
                            "stereotype": p["stereotype"],
                            "goal": p["goal"],
                            "overlay": format_overlay(p, concepts),
                            "misconceptions": [m["text"] for m in (p.get("misconceptions") or [])],
                        },
                        "diagnostic": {
                            "rule_id": "LOD003",
                            "line": d.line,
                            "quote": extract_quote(d.message),
                            "message": d.message,
                        },
                    }
                )
            doc_counts[doc_id] = len(rows)
            if rows:
                by_doc[doc_id] = rows

    # Deterministic stratified allocation: at least 1 row from every doc with LOD003,
    # remainder allocated proportionally by doc count, sampled evenly across line order.
    docs_with_lod = sorted(by_doc.keys())
    alloc = {doc: 1 for doc in docs_with_lod}
    remaining = target_n - sum(alloc.values())
    assert remaining >= 0
    # Largest-remainder proportional allocation capped by each doc's available rows
    while remaining > 0:
        capacities = {d: len(by_doc[d]) - alloc[d] for d in docs_with_lod}
        eligible = [d for d in docs_with_lod if capacities[d] > 0]
        if not eligible:
            break
        tot_el = sum(len(by_doc[d]) for d in eligible)
        # Pick doc with largest fractional shortfall (target share - current alloc)
        best = max(
            eligible,
            key=lambda d: (len(by_doc[d]) / tot_el * target_n - alloc[d], len(by_doc[d]), d),
        )
        alloc[best] += 1
        remaining -= 1

    sampled: list[dict[str, Any]] = []
    for doc_id in docs_with_lod:
        k = alloc[doc_id]
        items = by_doc[doc_id]
        n = len(items)
        if k == n:
            idxs = list(range(n))
        elif k == 1:
            idxs = [n // 2]
        else:
            idxs = [round(i * (n - 1) / (k - 1)) for i in range(k)]
        for idx in idxs:
            row = dict(items[idx])
            row_id = f"D{len(sampled) + 1:02d}"
            sampled.append({"row_id": row_id, **row})

    meta = {
        "total_d9_warnings_all_rules": total_all_rules,
        "total_d9_lod003_warnings": total_lod003,
        "lod003_by_doc": doc_counts,
        "sample_allocation_by_doc": alloc,
        "sample_size": len(sampled),
    }
    return sampled, meta


def main() -> None:
    golden_rows, key_lookup = extract_golden_lod003_fps()
    d9_rows, d9_meta = extract_d9_lod003_sample(target_n=30)

    blind_pack = {
        "study": "lod003-golden-fp",
        "issue": 390,
        "recorded_prompt_version": "decide-v7",
        "golden_fp_count": len(golden_rows),
        "d9_sample_count": len(d9_rows),
        "golden_rows": golden_rows,
        "d9_rows": d9_rows,
    }
    (HERE / "blind-pack.json").write_text(
        json.dumps(blind_pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (HERE / "golden-key-lookup.json").write_text(
        json.dumps(
            {"golden_key_lookup": key_lookup, "d9_population": d9_meta},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Extracted {len(golden_rows)} golden LOD003 FP rows (decide-v7)")
    print(
        f"D9 population: {d9_meta['total_d9_lod003_warnings']} LOD003 / "
        f"{d9_meta['total_d9_warnings_all_rules']} total"
    )
    print("D9 stratified sample allocation:", d9_meta["sample_allocation_by_doc"])


if __name__ == "__main__":
    main()
