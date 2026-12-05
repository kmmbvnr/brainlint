"""Evaluate all 8 experimental rules under LunaDecider (#360).

Part A: Fresh controlled EN+RU positive/control pairs for each of the 8 experimental rules.
Part B: Real-world D9 stress test on 4 D9 docs with RED002/REF001/LOD001 marks for Part-A winners.
"""

from __future__ import annotations

import json
import os
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS, measure  # noqa: E402

from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import make_source, read_source  # noqa: E402

BUNDLE = ROOT / "qa/reports/d9-evaluation/runtime.tar.gz"
D9_DOCS = (
    "airlint-reviewer-en-terra",
    "airlint-reviewer-ru-luna",
    "brainlint-reviewer-en-terra",
    "tutorial-tls-handshake-ru-luna",
)


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.strip().startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def eval_pair_case(rule_id: str, item: dict, variant: str) -> dict:
    cfg = load_config(
        overrides={
            "lang": item["lang"],
            "decider": "luna",
            "personas": [item["persona"]],
            "rules": {rule_id: {"enabled": True}},
            "llm": {"backend": "openai"},
        }
    )
    src = make_source(f"{item['id']}-{variant}.md", item[variant], "md")
    extractor, decider = build_backends(cfg, need_extraction=False)
    res = lint(src, cfg, extractor, decider)
    usage = res.analysis.usage or {}
    diags = [{"rule_id": d.rule_id, "line": d.line, "message": d.message} for d in res.diagnostics]
    return {
        "id": item["id"],
        "variant": variant,
        "target_hit": any(d["rule_id"] == rule_id for d in diags),
        "any_hit": bool(diags),
        "diagnostics": diags,
        "usd": float(usage.get("estimated_cost_usd") or 0.0),
    }


def eval_d9_rule(rule_id: str, doc_id: str, cfg_raw: dict) -> dict:
    src = read_source(CORPUS / f"{doc_id}.md")
    cfg = load_config(
        overrides={
            "lang": cfg_raw.get("lang", "en"),
            "decider": "luna",
            "concepts": cfg_raw.get("concepts", {}),
            "personas": cfg_raw["personas"],
            "rules": {rule_id: {"enabled": True}},
            "llm": {"backend": "openai"},
        }
    )
    extractor, decider = build_backends(cfg, need_extraction=False)
    res = lint(src, cfg, extractor, decider)
    usage = res.analysis.usage or {}
    ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
    target_diags = [d for d in res.diagnostics if d.rule_id == rule_id]
    warnings = [
        {
            "rule_id": d.rule_id,
            "line": d.line,
            "start": d.start,
            "end": d.end,
            "metrics": d.metrics,
        }
        for d in target_diags
    ]
    matched, _ = measure(ann, warnings, [])
    return {
        "rule": rule_id,
        "doc_id": doc_id,
        "target_warnings": len(target_diags),
        "target_exact": len(matched["rule_line"]),
        "target_overlap": len(matched["overlap"]),
        "total_warnings": len(res.diagnostics),
        "usd": float(usage.get("estimated_cost_usd") or 0.0),
        "sample": [{"line": d.line, "message": d.message[:140]} for d in target_diags[:3]],
    }


def main() -> None:
    load_env()
    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))

    print("=== PART A: ALL 8 EXPERIMENTAL RULES ON FRESH EN/RU POSITIVE+CONTROL PAIRS ===")
    part_a: dict[str, dict] = {}
    jobs = []
    for rule_id, items in panel["rules"].items():
        for item in items:
            for variant in ("positive", "control"):
                jobs.append((rule_id, item, variant))

    raw_a: dict[str, list[dict]] = {r: [] for r in panel["rules"]}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [(r, pool.submit(eval_pair_case, r, item, var)) for r, item, var in jobs]
        for r, fut in futs:
            raw_a[r].append(fut.result())

    candidates: list[str] = []
    print(
        f"{'Rule':<8} {'PosHit(/2)':>10} {'PosAny(/2)':>10} "
        f"{'CtrlSilTarget(/2)':>18} {'CtrlSilAll(/2)':>15} {'USD':>8}"
    )
    for rule_id, rows in raw_a.items():
        pos_rows = [r for r in rows if r["variant"] == "positive"]
        ctrl_rows = [r for r in rows if r["variant"] == "control"]
        pos_hit = sum(1 for r in pos_rows if r["target_hit"])
        pos_any = sum(1 for r in pos_rows if r["any_hit"])
        ctrl_sil_target = sum(1 for r in ctrl_rows if not r["target_hit"])
        ctrl_sil_all = sum(1 for r in ctrl_rows if not r["any_hit"])
        usd = sum(r["usd"] for r in rows)
        part_a[rule_id] = {
            "pos_hit": pos_hit,
            "pos_any": pos_any,
            "ctrl_sil_target": ctrl_sil_target,
            "ctrl_sil_all": ctrl_sil_all,
            "usd": round(usd, 6),
            "cases": rows,
        }
        print(
            f"{rule_id:<8} {pos_hit:>7}/2  {pos_any:>7}/2  "
            f"{ctrl_sil_target:>15}/2  {ctrl_sil_all:>12}/2  ${usd:>6.4f}"
        )
        if pos_hit >= 2 and ctrl_sil_target >= 2:
            candidates.append(rule_id)

    print(f"\nPart A clean winners (2/2 target recall & 2/2 target silence): {candidates}")

    # Part B: Stress-test Part A winners on real D9 documents
    part_b: dict[str, list[dict]] = {}
    if candidates:
        print("\n=== PART B: REAL-WORLD D9 STRESS TEST (4 D9 docs, ~390 sentences) ===")
        cfgs = {}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with tarfile.open(BUNDLE) as arc:
                arc.extractall(root, filter="data")
            for doc_id in D9_DOCS:
                cfgs[doc_id] = yaml.safe_load((root / "configs" / f"{doc_id}.yaml").read_bytes())

        for rule_id in candidates:
            with ThreadPoolExecutor(max_workers=4) as pool:
                futs = [
                    pool.submit(eval_d9_rule, rule_id, doc_id, cfgs[doc_id]) for doc_id in D9_DOCS
                ]
                rows = [f.result() for f in futs]
            part_b[rule_id] = rows
            tot_w = sum(r["target_warnings"] for r in rows)
            tot_ex = sum(r["target_exact"] for r in rows)
            tot_ov = sum(r["target_overlap"] for r in rows)
            tot_usd = sum(r["usd"] for r in rows)
            print(
                f"  {rule_id:<8} target_warnings={tot_w:>3}  exact_marks={tot_ex}  "
                f"overlap_marks={tot_ov}  usd=${tot_usd:.4f}"
            )

    (HERE / "eval-results.json").write_text(
        json.dumps({"part_a": part_a, "part_b": part_b}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
