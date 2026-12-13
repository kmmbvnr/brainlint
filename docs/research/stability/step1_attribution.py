"""#423 Step 1: Offline flip attribution on #412's 3 runs (run0, run1, run2).

Analyzes all 30 goldens and 12 D9 documents across run0 (committed #381), run1, and run2 (#412):
  1. Stage 1 trigger flips: fraction sitting within ±0.10 of each screen threshold vs >0.10.
  2. Stage 2 rule-choice flips: rule <-> none vs rule <-> rule vs mixed.
  3. Stage 3 gate-pass flips: fraction within ±0.10 of each exact gate threshold (defaults.yaml:
     gate_blocker=0.30, gate_covered=0.50, gate_resolved=0.50, gate_sound=0.50) vs >0.10, PLUS
     how many Stage 3 flips had different Stage 2 quote/reason/edit text across runs.
  4. Final warning propagation: how many final ever-fired flips originate at Stage 1, Stage 2,
     or locally at Stage 3.
"""

from __future__ import annotations

import json
import re
import sys
import tarfile
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS  # noqa: E402

from brainlint.config import load_config  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.reader_decider import (  # noqa: E402
    LOD002_SCREEN_THRESHOLD,
    MISCONCEPTION_SCREEN_THRESHOLD,
    STAGE3_RED001_PREDICATES,
    LunaDecider,
)
from brainlint.sources import read_source  # noqa: E402
from tests.quality_gate import LUNA_D9_ARCHIVE, LUNA_GOLDENS_ARCHIVE, REFERENCE  # noqa: E402

GOLDEN = ROOT / "tests" / "golden"
D9_BUNDLE = REFERENCE / "runtime.tar.gz"
D9_RULES = {r: {"enabled": True} for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")}
BAND = 0.10


def trace_run(goldens_archive: Path, d9_archive: Path) -> dict[str, Any]:
    s1_trig: dict[tuple[str, str, str, str], bool] = {}
    s1_probs: dict[tuple[str, str, str, str], dict[str, float]] = {}
    s2_rule: dict[tuple[str, str, str, str], str] = {}
    s3_pass: dict[tuple[str, str, str, str, str], bool] = {}
    s3_probs: dict[tuple[str, str, str, str, str], dict[str, float]] = {}
    s3_sig: dict[tuple[str, str, str, str, str], tuple[str, str]] = {}
    final_cells: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)

    cur_suite = ""
    cur_doc = ""
    cur_s2_key: list[tuple[str, str, str, str]] = []
    legacy_red_cache: dict[tuple[str, str], dict[str, Any]] = {}

    orig_answers = DecisionsBackend.answers
    orig_s2 = LunaDecider._call_stage2

    def spy_answers(self: Any, body: dict[str, Any], names: list[str], desc: str) -> Any:
        try:
            res = orig_answers(self, body, names, desc)
        except Exception:
            if names == ["deletion_loses_nothing"]:
                legacy_q = [
                    {"type": "predicate", "name": k, "instructions": v}
                    for k, v in STAGE3_RED001_PREDICATES.items()
                ]
                legacy_body = {**body, "questions": legacy_q}
                both = orig_answers(self, legacy_body, list(STAGE3_RED001_PREDICATES), desc)
                inp = json.loads(body["input"])
                legacy_red_cache[
                    (inp.get("sentence_id", ""), inp.get("reader", {}).get("id", ""))
                ] = both
                res = {"deletion_loses_nothing": both["deletion_loses_nothing"]}
            elif names == ["adds_no_information"]:
                inp = json.loads(body["input"])
                cached = legacy_red_cache.get(
                    (inp.get("sentence_id", ""), inp.get("reader", {}).get("id", ""))
                )
                if cached is not None:
                    res = {"adds_no_information": cached["adds_no_information"]}
                else:
                    raise
            else:
                raise

        m1 = re.match(r"stage1 screen for (\S+), (\S+)", desc)
        if m1:
            sid, pid = m1.group(1), m1.group(2)
            rule_max = max(
                (p for k, p in res.items() if k != "stumble" and p is not None), default=0.0
            )
            stumble_p = res.get("stumble") or 0.0
            mis_p = res.get("MIS001") or 0.0
            lod2_p = res.get("LOD002") or 0.0
            trig = (
                rule_max >= 0.70
                or stumble_p >= 0.70
                or ("MIS001" in res and mis_p >= MISCONCEPTION_SCREEN_THRESHOLD)
                or ("LOD002" in res and lod2_p >= LOD002_SCREEN_THRESHOLD)
            )
            key = (cur_suite, cur_doc, sid, pid)
            s1_trig[key] = trig
            s1_probs[key] = {k: float(v) for k, v in res.items() if v is not None}
            cur_s2_key[:] = [key]
        m3 = re.match(r"stage3 (?:gate|adds) for (\S+), (\S+)", desc)
        if m3:
            sid, pid = m3.group(1), m3.group(2)
            inp = json.loads(body["input"])
            rule = (inp.get("candidate_finding") or {}).get("rule", "")
            if rule:
                k3 = (cur_suite, cur_doc, sid, pid, rule)
                d = s3_probs.setdefault(k3, {})
                for k, v in res.items():
                    if v is not None:
                        d[k] = float(v)
        return res

    def spy_s2(self: Any, payload: Any, enabled_rules: Any, lang: Any, misc_ids: Any) -> Any:
        data = orig_s2(self, payload, enabled_rules, lang, misc_ids)
        if cur_s2_key:
            key = cur_s2_key[0]
            s1_trig[key] = True
            s2_rule[key] = (data or {}).get("rule", "none")
        return data

    DecisionsBackend.answers = spy_answers  # type: ignore[method-assign]
    LunaDecider._call_stage2 = spy_s2  # type: ignore[method-assign]

    import brainlint.reader_decider as rd

    orig_workers = rd.MAX_WORKERS
    rd.MAX_WORKERS = 1
    try:
        cur_suite = "golden"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with tarfile.open(goldens_archive) as tf:
                tf.extractall(root, filter="data")
            for case_path in sorted(GOLDEN.glob("*.yaml")):
                case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
                cur_doc = case["id"]
                cfg = load_config(
                    overrides={
                        "lang": case["language"],
                        "decider": "luna",
                        "concepts": case.get("concepts") or {},
                        "personas": case["personas"],
                        "llm": {"backend": "replay", "fixtures": str(root / f"{case['id']}.json")},
                    }
                )
                res = lint(read_source(str(case_path.parent / case["text"]), "markdown"), cfg)
                for step in res.analysis.steps:
                    sid = step.sentence.id
                    for reader in step.personas:
                        pid = reader.persona_id
                        emitted = {sig.rule_id for sig in reader.decision.signals}
                        for sig in reader.decision.candidates:
                            k3 = ("golden", cur_doc, sid, pid, sig.rule_id)
                            s3_pass[k3] = sig.rule_id in emitted
                            sd = sig.model_dump()
                            s3_sig[k3] = (
                                str(sd.get("quote", "")),
                                json.dumps(sd, sort_keys=True, ensure_ascii=False),
                            )
                        final_cells[("golden", cur_doc, sid, pid)] |= emitted

        cur_suite = "d9"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d9_root = root / "d9"
            rec_root = root / "rec"
            d9_root.mkdir()
            rec_root.mkdir()
            with tarfile.open(D9_BUNDLE) as tf:
                tf.extractall(d9_root, filter="data")
            with tarfile.open(d9_archive) as tf:
                tf.extractall(rec_root, filter="data")
            for cfg_path in sorted((d9_root / "configs").glob("*.yaml")):
                cur_doc = cfg_path.stem
                cfg = load_config(
                    str(cfg_path),
                    overrides={
                        "decider": "luna",
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(rec_root / f"{cur_doc}.json"),
                        },
                        "rules": D9_RULES,
                    },
                )
                res = lint(read_source(str(CORPUS / f"{cur_doc}.md"), "markdown"), cfg)
                for step in res.analysis.steps:
                    sid = step.sentence.id
                    for reader in step.personas:
                        pid = reader.persona_id
                        emitted = {sig.rule_id for sig in reader.decision.signals}
                        for sig in reader.decision.candidates:
                            k3 = ("d9", cur_doc, sid, pid, sig.rule_id)
                            s3_pass[k3] = sig.rule_id in emitted
                            sd = sig.model_dump()
                            s3_sig[k3] = (
                                str(sd.get("quote", "")),
                                json.dumps(sd, sort_keys=True, ensure_ascii=False),
                            )
                        final_cells[("d9", cur_doc, sid, pid)] |= emitted
    finally:
        DecisionsBackend.answers = orig_answers  # type: ignore[method-assign]
        LunaDecider._call_stage2 = orig_s2  # type: ignore[method-assign]
        rd.MAX_WORKERS = orig_workers

    return {
        "s1_trig": s1_trig,
        "s1_probs": s1_probs,
        "s2_rule": s2_rule,
        "s3_pass": s3_pass,
        "s3_probs": s3_probs,
        "s3_sig": s3_sig,
        "final": final_cells,
    }


def s1_threshold(pred: str) -> float:
    if pred == "MIS001":
        return MISCONCEPTION_SCREEN_THRESHOLD
    if pred == "LOD002":
        return LOD002_SCREEN_THRESHOLD
    return 0.70


def s3_threshold(rule: str, pred: str) -> float:
    # Exact defaults.yaml thresholds: gate_blocker=0.30, all others=0.50
    if pred == "genuine_blocker" and rule not in ("MIS001", "RED001", "RED002"):
        return 0.30
    return 0.50


def analyze_suite(runs: list[dict[str, Any]], suite: str) -> dict[str, Any]:
    s1_keys = sorted({k for r in runs for k in r["s1_trig"] if k[0] == suite})
    s1_flips = [k for k in s1_keys if len({r["s1_trig"].get(k) for r in runs}) > 1]
    s1_near = 0
    s1_far = 0
    for k in s1_flips:
        near_any = False
        for r in runs:
            for pred, p in r["s1_probs"].get(k, {}).items():
                if abs(p - s1_threshold(pred)) <= BAND:
                    near_any = True
        if near_any:
            s1_near += 1
        else:
            s1_far += 1

    s2_keys = sorted({k for r in runs for k in r["s2_rule"] if k[0] == suite})
    s2_common = [k for k in s2_keys if sum(k in r["s2_rule"] for r in runs) >= 2]
    s2_flips = [
        k for k in s2_common if len({r["s2_rule"][k] for r in runs if k in r["s2_rule"]}) > 1
    ]
    s2_rule_vs_none = 0
    s2_rule_vs_rule = 0
    s2_both = 0
    for k in s2_flips:
        vals = {r["s2_rule"][k] for r in runs if k in r["s2_rule"]}
        non_none = vals - {"none"}
        if "none" in vals and len(non_none) == 1:
            s2_rule_vs_none += 1
        elif "none" not in vals and len(non_none) >= 2:
            s2_rule_vs_rule += 1
        else:
            s2_both += 1

    s3_keys = sorted({k for r in runs for k in r["s3_pass"] if k[0] == suite})
    s3_common = [k for k in s3_keys if sum(k in r["s3_pass"] for r in runs) >= 2]
    s3_flips = [
        k for k in s3_common if len({r["s3_pass"][k] for r in runs if k in r["s3_pass"]}) > 1
    ]
    s3_near = 0
    s3_far = 0
    s3_pred_flips: Counter[str] = Counter()
    s3_text_drift: Counter[str] = Counter()
    for k in s3_flips:
        rule = k[4]
        near_any = False
        for pred in (
            "genuine_blocker",
            "not_already_covered",
            "not_already_addressed",
            "not_resolved_immediately",
            "edit_logically_sound",
            "adds_no_information",
            "deletion_loses_nothing",
        ):
            ps = [r["s3_probs"].get(k, {}).get(pred) for r in runs if k in r["s3_pass"]]
            ps = [p for p in ps if p is not None]
            if not ps:
                continue
            thr = s3_threshold(rule, pred)
            if len({p >= thr for p in ps}) > 1:
                s3_pred_flips[pred] += 1
                if any(abs(p - thr) <= BAND for p in ps):
                    near_any = True
        if near_any:
            s3_near += 1
        else:
            s3_far += 1
        quotes = {r["s3_sig"][k][0] for r in runs if k in r["s3_sig"]}
        fulls = {r["s3_sig"][k][1] for r in runs if k in r["s3_sig"]}
        if len(quotes) > 1:
            s3_text_drift["different_stage2_quote"] += 1
        elif len(fulls) > 1:
            s3_text_drift["same_quote_diff_stage2_reason_or_edit"] += 1
        else:
            s3_text_drift["identical_stage2_text"] += 1

    active_rules = ("LOD002", "LOD003", "MIS001", "REF001", "RED001")
    all_sp = sorted(
        {k for r in runs for k in (r["s1_trig"].keys() | r["final"].keys()) if k[0] == suite}
    )
    prop: Counter[str] = Counter()
    ever_fired = 0
    repro_3 = 0
    for sp in all_sp:
        for rule in active_rules:
            emitted_vec = [rule in r["final"].get(sp, set()) for r in runs]
            if not any(emitted_vec):
                continue
            ever_fired += 1
            if all(emitted_vec):
                repro_3 += 1
                continue
            s1_vec = [r["s1_trig"].get(sp, False) for r in runs]
            if not all(s1_vec):
                prop["upstream_stage1_flip"] += 1
            else:
                s2_vec = [r["s2_rule"].get(sp, "none") for r in runs]
                if not all(v == rule for v in s2_vec):
                    prop["upstream_stage2_flip"] += 1
                else:
                    s3_vec = [r["s3_pass"].get((*sp, rule)) for r in runs]
                    if len(set(s3_vec)) > 1:
                        prop["local_stage3_flip"] += 1
                    else:
                        prop["other_dedup_or_post"] += 1

    return {
        "suite": suite,
        "stage1": {
            "total": len(s1_keys),
            "flips": len(s1_flips),
            "flip_rate": round(len(s1_flips) / len(s1_keys), 4) if s1_keys else 0.0,
            "near_pm010": s1_near,
            "far_gt010": s1_far,
        },
        "stage2": {
            "common_ge2": len(s2_common),
            "flips": len(s2_flips),
            "flip_rate": round(len(s2_flips) / len(s2_common), 4) if s2_common else 0.0,
            "rule_vs_none": s2_rule_vs_none,
            "rule_vs_rule": s2_rule_vs_rule,
            "mixed_rule_and_none": s2_both,
        },
        "stage3": {
            "common_ge2": len(s3_common),
            "flips": len(s3_flips),
            "flip_rate": round(len(s3_flips) / len(s3_common), 4) if s3_common else 0.0,
            "near_pm010": s3_near,
            "far_gt010": s3_far,
            "flipping_predicates": dict(s3_pred_flips),
            "stage2_text_drift": dict(s3_text_drift),
        },
        "final_propagation": {
            "ever_fired": ever_fired,
            "repro_3of3": repro_3,
            "flips": ever_fired - repro_3,
            "flip_rate": round((ever_fired - repro_3) / ever_fired, 4) if ever_fired else 0.0,
            "repro_rate": round(repro_3 / ever_fired, 4) if ever_fired else 1.0,
            "causes": dict(prop),
        },
    }


def main() -> None:
    runs = [
        trace_run(LUNA_GOLDENS_ARCHIVE, LUNA_D9_ARCHIVE),
        trace_run(
            ROOT / "docs/research/recording-noise/run1-goldens.tar.gz",
            ROOT / "docs/research/recording-noise/run1-d9.tar.gz",
        ),
        trace_run(
            ROOT / "docs/research/recording-noise/run2-goldens.tar.gz",
            ROOT / "docs/research/recording-noise/run2-d9.tar.gz",
        ),
    ]
    out = {
        "study": "issue-423-stability-step1-attribution",
        "d9": analyze_suite(runs, "d9"),
        "golden": analyze_suite(runs, "golden"),
    }
    (HERE / "step1-attribution.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
