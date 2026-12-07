"""Step 1 offline analysis for #409 ($0, zero network).

Measures on the #381 recordings (30 goldens + 12 D9 docs):
1. How often Stage 1 passes >= 2 rules on the same (sentence, persona);
2. When it does, how often the golden key or D9 mark expected a rule that Stage 1 passed
   but Stage 2 did NOT choose (lost second findings);
3. Exact extra Stage 2 calls and estimated cost multiplier per document.
"""

from __future__ import annotations

import json
import re
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS  # noqa: E402

import brainlint.reader_decider as rd  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import read_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402
from tests.quality_gate import (  # noqa: E402
    LUNA_D9_ARCHIVE,
    LUNA_GOLDENS_ARCHIVE,
    REFERENCE,
)
from tests.quality_gate import ROOT as TESTS_ROOT  # noqa: E402

D9_RULES = {r: {"enabled": True} for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")}


def _line_of(text: str, span: tuple[int, int]) -> int:
    return text.count("\n", 0, span[0]) + 1


def run_step1() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    cur: dict[str, Any] = {}
    s1_latest: dict[tuple[str, str, str, str], tuple[list[str], dict[str, float | None]]] = {}

    orig_ans = DecisionsBackend.answers
    orig_s2 = rd.LunaDecider._call_stage2
    orig_mw = rd.MAX_WORKERS
    rd.MAX_WORKERS = 1

    def spy_ans(self, body, names, desc):
        res = orig_ans(self, body, names, desc)
        m = re.match(r"stage1 screen for (\S+), (\S+)", desc)
        if m:
            sid, pid = m.group(1), m.group(2)
            passing = []
            for r, p in res.items():
                if r == "stumble" or p is None:
                    continue
                thr = (
                    rd.MISCONCEPTION_SCREEN_THRESHOLD
                    if r == "MIS001"
                    else (rd.LOD002_SCREEN_THRESHOLD if r == "LOD002" else 0.70)
                )
                if p >= thr:
                    passing.append(r)
            s1_latest[(cur["suite"], cur["doc"], sid, pid)] = (sorted(passing), res)
        return res

    def spy_s2(self, payload, enabled_rules, lang, misconception_ids):
        data = orig_s2(self, payload, enabled_rules, lang, misconception_ids)
        if s1_latest:
            key = next(reversed(s1_latest))
            passing, probs = s1_latest[key]
            # Explicit-unknown LOD003 bypass may enter Stage 2 with passing=[]
            effective = list(passing)
            if not effective and "LOD003" in enabled_rules:
                effective = ["LOD003"]
            records.append(
                {
                    "suite": key[0],
                    "doc": key[1],
                    "sid": key[2],
                    "pid": key[3],
                    "passing_rules": passing,
                    "effective_rules": effective,
                    "chosen_rule": (data or {}).get("rule", "none"),
                    "s1_probs": probs,
                }
            )
        return data

    DecisionsBackend.answers = spy_ans
    rd.LunaDecider._call_stage2 = spy_s2

    golden_exp: dict[tuple[str, str, str], set[str]] = {}
    d9_marks_by_doc_line: dict[tuple[str, int], set[str]] = {}
    d9_sid_line: dict[tuple[str, str], int] = {}

    try:
        # 1. Goldens
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with tarfile.open(LUNA_GOLDENS_ARCHIVE) as tf:
                tf.extractall(root, filter="data")
            for cp in sorted((TESTS_ROOT / "golden").glob("*.yaml")):
                case = yaml.safe_load(cp.read_text(encoding="utf-8"))
                src = read_source(str(cp.parent / case["text"]), "markdown")
                _, sents = split_source(src)
                idx_to_sid = {i + 1: s.id for i, s in enumerate(sents)}
                for s_entry in case.get("sentences", []):
                    sn = int(s_entry["n"])
                    for pid, p_exp in (s_entry.get("expect") or {}).items():
                        rules_set = set()
                        v = p_exp.get("verdict")
                        if v and v != "ok":
                            rules_set.add(v)
                        for alt in p_exp.get("alternatives") or []:
                            if alt != "ok":
                                rules_set.add(alt)
                        if rules_set:
                            win = p_exp.get("window")
                            if win and len(win) == 2:
                                for w_sn in range(int(win[0]), int(win[1]) + 1):
                                    sid_w = idx_to_sid.get(w_sn)
                                    if sid_w:
                                        golden_exp.setdefault(
                                            (case["id"], sid_w, pid), set()
                                        ).update(rules_set)
                            else:
                                sid_b = idx_to_sid.get(sn)
                                if sid_b:
                                    golden_exp.setdefault((case["id"], sid_b, pid), set()).update(
                                        rules_set
                                    )
                cur.update({"suite": "golden", "doc": case["id"]})
                cfg = load_config(
                    overrides={
                        "lang": case["language"],
                        "decider": "luna",
                        "concepts": case.get("concepts") or {},
                        "personas": case["personas"],
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(root / f"{case['id']}.json"),
                        },
                    }
                )
                lint(src, cfg)

        # 2. D9
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d9_r = root / "d9"
            rec_r = root / "rec"
            d9_r.mkdir()
            rec_r.mkdir()
            with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
                tf.extractall(d9_r, filter="data")
            with tarfile.open(LUNA_D9_ARCHIVE) as tf:
                tf.extractall(rec_r, filter="data")
            for cp in sorted((d9_r / "configs").glob("*.yaml")):
                doc_id = cp.stem
                ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
                for mark in ann.get("marks", []):
                    if mark.get("rule") and mark["rule"] != "none":
                        d9_marks_by_doc_line.setdefault((doc_id, int(mark["line"])), set()).add(
                            mark["rule"]
                        )
                src = read_source(str(CORPUS / f"{doc_id}.md"), "markdown")
                _, sents = split_source(src)
                for s in sents:
                    d9_sid_line[(doc_id, s.id)] = _line_of(src.text, s.span)
                cur.update({"suite": "d9", "doc": doc_id})
                cfg = load_config(
                    str(cp),
                    overrides={
                        "decider": "luna",
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(rec_r / f"{doc_id}.json"),
                        },
                        "rules": D9_RULES,
                    },
                )
                lint(src, cfg)
    finally:
        DecisionsBackend.answers = orig_ans
        rd.LunaDecider._call_stage2 = orig_s2
        rd.MAX_WORKERS = orig_mw

    summary: dict[str, Any] = {}
    for suite in ("golden", "d9"):
        sub = [r for r in records if r["suite"] == suite]
        total_s1 = sum(1 for k in s1_latest if k[0] == suite)
        ge2 = [r for r in sub if len(r["passing_rules"]) >= 2]
        per_rule_calls = sum(max(1, len(r["effective_rules"])) for r in sub)
        lost_examples = []
        for r in ge2:
            if suite == "golden":
                expected = golden_exp.get((r["doc"], r["sid"], r["pid"]), set())
            else:
                line = d9_sid_line.get((r["doc"], r["sid"]), 0)
                expected = d9_marks_by_doc_line.get((r["doc"], line), set())
            # A "lost second finding" occurs when Stage 1 passed an expected rule,
            # but Stage 2 picked a DIFFERENT non-none rule (or none) instead.
            passed_expected = expected & set(r["passing_rules"])
            if passed_expected and r["chosen_rule"] not in passed_expected:
                lost_examples.append(
                    {
                        "doc": r["doc"],
                        "sid": r["sid"],
                        "pid": r["pid"],
                        "passing_rules": r["passing_rules"],
                        "chosen_rule": r["chosen_rule"],
                        "expected_rules": sorted(expected),
                        "masked_by_another_rule": r["chosen_rule"] != "none",
                    }
                )
        n_docs = len({r["doc"] for r in sub})
        # Typical Stage 2 call cost on D9 (~$0.039/doc total, ~70% is Stage 2 -> ~$0.0007/S2 call)
        extra_calls = per_rule_calls - len(sub)
        summary[suite] = {
            "n_docs": n_docs,
            "total_s1_cells": total_s1,
            "total_s2_calls": len(sub),
            "multi_rule_s2_cells": len(ge2),
            "multi_rule_pct_of_s2": round(100 * len(ge2) / len(sub), 1) if sub else 0.0,
            "multi_rule_pct_of_s1": round(100 * len(ge2) / total_s1, 1) if total_s1 else 0.0,
            "per_rule_s2_calls": per_rule_calls,
            "extra_s2_calls": extra_calls,
            "extra_s2_calls_per_doc": round(extra_calls / n_docs, 1) if n_docs else 0.0,
            "s2_call_multiplier": round(per_rule_calls / len(sub), 2) if sub else 1.0,
            "est_extra_usd_per_doc": round((extra_calls / n_docs) * 0.00075, 4) if n_docs else 0.0,
            "top_rule_combos": [
                {"combo": list(k), "count": v}
                for k, v in Counter(tuple(r["passing_rules"]) for r in ge2).most_common(8)
            ],
            "lost_expected_on_multi_rule": len(lost_examples),
            "masked_by_other_rule": sum(1 for x in lost_examples if x["masked_by_another_rule"]),
            "lost_examples": lost_examples,
        }

    out = {"study": "stage2-per-rule-step1", "issue": 409, "summary": summary}
    (HERE / "step1-offline.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return out


if __name__ == "__main__":
    run_step1()
