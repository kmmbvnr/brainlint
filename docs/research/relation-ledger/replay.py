"""Offline replay: ordinary CLI vs single predicate vs per-reader relation ledger (#271)."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from ledger import run_relation_ledger, run_single_predicate

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

HERE = Path(__file__).resolve().parent
PANEL = HERE / "panel.json"
ALL_CODE_RULES = {
    r: {"enabled": True}
    for r in (
        "LOD001",
        "LOD002",
        "LOD003",
        "MEM001",
        "RED001",
        "MIS001",
        "QUD001",
        "QUD002",
        "QUD003",
        "REF001",
    )
}


def run_ordinary_cli(case: dict, *, enable_experimental: bool = True) -> dict:
    reader = case["reader"]
    persona = {
        "id": reader["id"],
        "audience": "primary",
        "stereotype": reader["stereotype"],
        "goal": reader.get("goal_kind", "general"),
        "overlay": reader.get("overlay", {}),
        "load_ceiling": 3,
        "informativeness_floor": reader.get("informativeness_floor", 0),
    }
    text = "\n\n".join(step["text"] for step in case["steps"])
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": step["text"], "extraction": step["extraction"]} for step in case["steps"]
            ]
        }
    )
    overrides = {
        "lang": case["lang"],
        "personas": [persona],
        "windows": {"min_section_sentences": 1, "boring_run_sentences": 1},
    }
    if enable_experimental:
        overrides["rules"] = ALL_CODE_RULES
    cfg = load_config(overrides=overrides)
    res = lint(
        make_source(f"{case['id']}.md", text, "markdown"),
        cfg,
        ReplayExtractor(fixture),
        RuleDecider(cfg),
    )
    first = None
    red001_fp = 0
    for d in res.diagnostics:
        if d.rule_id == "RED001" and any(
            s.get("all_words_known") and not s.get("is_paraphrase_of_accepted", False)
            for s in case["steps"]
        ):
            red001_fp += 1
        if first is None:
            action = _classify_cli_action(d)
            first = {
                "anchor": d.metrics.get("sentence"),
                "action": action,
                "rule_id": d.rule_id,
                "message": d.message,
                "relocation_authorized": action == "move_repair",
            }
    outcome = res.analysis.reader_outcomes[0]
    open_qs = sorted(
        q.get("id") or q.get("sentence") or q.get("text", "")
        for q in outcome.get("open_questions", ())
    )
    return {
        "first_edit": first,
        "downstream_wrong_connections": _cli_wrong_connections(case, res),
        "duplicate_downstream_warnings": 0,
        "red001_false_alarms": red001_fp,
        "reader_open_questions": open_qs,
        "author_open_questions": open_qs,
    }


def _classify_cli_action(d) -> str:
    msg = d.message.casefold()
    if d.rule_id == "LOD002":
        if "move the explanation" in msg or "перенесите объяснение" in msg:
            return "move_repair"
        return "add_premise"
    if d.rule_id in ("QUD002", "QUD003"):
        return "answer_question"
    if d.rule_id == "RED001":
        return "cut_redundant"
    return d.rule_id


def _cli_wrong_connections(case: dict, res) -> int:
    flagged = {d.metrics.get("sentence") for d in res.diagnostics if d.rule_id == "LOD002"}
    wrong = 0
    for step in case["steps"]:
        if (
            any(r.get("should_block") for r in step.get("requires", ()))
            and step["id"] not in flagged
            and not any(r.get("depends_on") for r in step.get("requires", ()))
        ):
            wrong += 1
    return wrong


def score_arm(case: dict, out: dict) -> dict:
    exp = case["expected"]
    fe = out["first_edit"]
    actual_anchor = fe["anchor"] if fe else None
    actual_action = fe["action"] if fe else "quiet"
    first_ok = actual_anchor == exp["first_anchor"] and actual_action == exp["first_action"]

    repair_link_ok = None
    relocation_ok = None
    if "link_verified" in exp:
        repairs = out.get("repair_results", [])
        if repairs:
            repair_link_ok = repairs[-1]["link_verified"] == exp["link_verified"]
            relocation_ok = repairs[-1]["relocation_authorized"] == exp["relocation_authorized"]
        else:
            # Ordinary CLI does not emit repair_results; infer from move_repair wording.
            moved = actual_action == "move_repair"
            repair_link_ok = moved == exp["link_verified"]
            relocation_ok = moved == exp["relocation_authorized"]

    citation_ok = None
    if "must_cite_earlier" in exp:
        citation_ok = exp["must_cite_earlier"] in out.get("cited_spans", [])

    return {
        "first_ok": first_ok,
        "actual_anchor": actual_anchor,
        "actual_action": actual_action,
        "downstream_wrong": out.get("downstream_wrong_connections", 0),
        "duplicate_warnings": out.get("duplicate_downstream_warnings", 0),
        "repair_link_ok": repair_link_ok,
        "relocation_ok": relocation_ok,
        "citation_ok": citation_ok,
        "red001_false_alarms": out.get("red001_false_alarms", 0),
    }


def evaluate() -> dict:
    raw = PANEL.read_bytes()
    panel_sha = hashlib.sha256(raw).hexdigest()
    panel = json.loads(raw)
    arms = ("ordinary_cli", "ordinary_cli_defaults", "single_predicate", "relation_ledger")
    summary = {
        split: {arm: Counter() for arm in arms} for split in ("all", "known_regression", "held_out")
    }
    per_case = []
    for case in panel["cases"]:
        split = case["split"]
        runs = {
            "ordinary_cli": run_ordinary_cli(case, enable_experimental=True),
            "ordinary_cli_defaults": run_ordinary_cli(case, enable_experimental=False),
            "single_predicate": run_single_predicate(case),
            "relation_ledger": run_relation_ledger(case),
        }
        scored = {arm: score_arm(case, runs[arm]) for arm in arms}
        per_case.append(
            {
                "id": case["id"],
                "split": split,
                "family": case["family"],
                "lang": case["lang"],
                "scores": scored,
            }
        )
        for bucket in ("all", split):
            for arm in arms:
                c = summary[bucket][arm]
                sc = scored[arm]
                c["cases"] += 1
                c["first_ok"] += int(sc["first_ok"])
                c["downstream_wrong"] += sc["downstream_wrong"]
                c["duplicate_warnings"] += sc["duplicate_warnings"]
                c["red001_false_alarms"] += sc["red001_false_alarms"]
                if sc["repair_link_ok"] is not None:
                    c["repair_cases"] += 1
                    c["repair_link_ok"] += int(sc["repair_link_ok"])
                    c["relocation_ok"] += int(sc["relocation_ok"])
                if sc["citation_ok"] is not None:
                    c["citation_cases"] += 1
                    c["citation_ok"] += int(sc["citation_ok"])
    return {
        "panel_sha256": panel_sha,
        "cost_usd": 0.0,
        "summary": {
            split: {arm: dict(counter) for arm, counter in arm_map.items()}
            for split, arm_map in summary.items()
        },
        "per_case": per_case,
    }


if __name__ == "__main__":
    result = evaluate()
    (HERE / "results.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result["summary"], indent=2, ensure_ascii=False))
