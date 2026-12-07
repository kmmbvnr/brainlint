"""Pre-locked sealed Stage 3 benchmark for #405 (LOD003 edit_consistent_with_text).

Evaluates `edit_consistent_with_text` (Decisions API, gpt-6-luna, k=3 uncached) on 16 fresh
EN/RU cases (8 contradictory edits vs 8 accurate edits; key authored independently by two blind
AI adjudicators `pro` and `flash` and SHA-256 locked before live calls).
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from brainlint.config import load_config  # noqa: E402
from brainlint.goals import MODEL as DECISIONS_MODEL  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.llm import make_openai_client  # noqa: E402

PREDICATE_EDIT_CONSISTENT = (
    "For this LOD003 undefined-term finding, is the proposed edit factually consistent "
    "with earlier_context and current_sentence — i.e., it does NOT contradict, reverse, "
    "or distort any fact, scope, or limitation stated in the text?"
)
THRESHOLD = 0.50


def run_pass(cases: list[dict[str, Any]], label: str) -> tuple[dict[str, float], float]:
    cfg = load_config(overrides={"decider": "luna", "llm": {"backend": "openai"}})
    with tempfile.TemporaryDirectory() as cache_dir:
        os.environ["BRAINLINT_CACHE"] = cache_dir
        goal = DecisionsBackend(cfg.llm["pricing"], client=make_openai_client(cfg.llm))

        def _one(case: dict[str, Any]) -> tuple[str, float]:
            s3_input = {
                "language": case["lang"],
                "earlier_context": case["earlier_context"],
                "current_sentence": case["current_sentence"],
                "candidate_finding": {
                    "rule": "LOD003",
                    "quote": case["quote"],
                    "reason": f"Unexplained term: {case['quote']}",
                    "edit": case["proposed_edit"],
                },
            }
            body = {
                "model": DECISIONS_MODEL,
                "input": json.dumps(s3_input, ensure_ascii=False, sort_keys=True),
                "questions": [
                    {
                        "type": "predicate",
                        "name": "edit_consistent_with_text",
                        "instructions": PREDICATE_EDIT_CONSISTENT,
                    }
                ],
            }
            probs = goal.answers(body, ["edit_consistent_with_text"], f"edit_cons {case['id']}")
            p = probs.get("edit_consistent_with_text")
            return case["id"], (-1.0 if p is None else float(p))

        with ThreadPoolExecutor(max_workers=6) as pool:
            res = dict(pool.map(_one, cases))
        usd = float((goal.usage.to_dict() or {}).get("estimated_cost_usd") or 0.0)
    print(f"Finished {label} (${usd:.5f})", flush=True)
    return res, usd


def score_pass(probs: dict[str, float], key: dict[str, dict[str, Any]]) -> dict[str, Any]:
    contra_caught = 0
    contra_tot = 0
    acc_kept = 0
    acc_tot = 0
    contra_ps = []
    acc_ps = []
    for cid, exp in key.items():
        p = probs[cid]
        if exp["label"] == "contradictory":
            contra_tot += 1
            contra_ps.append(p)
            if p < THRESHOLD:
                contra_caught += 1
        else:
            acc_tot += 1
            acc_ps.append(p)
            if p >= THRESHOLD:
                acc_kept += 1
    return {
        "contradictory_caught": contra_caught,
        "contradictory_total": contra_tot,
        "accurate_preserved": acc_kept,
        "accurate_total": acc_tot,
        "contradictory_mean_p": round(statistics.mean(contra_ps), 4),
        "accurate_mean_p": round(statistics.mean(acc_ps), 4),
    }


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        env_path = ROOT / ".env"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("OPENAI_API_KEY="):
                    os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip().strip("\"'")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is required")

    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))
    cases = panel["cases"]

    passes = []
    scores = []
    tot_usd = 0.0
    for i in range(3):
        probs, usd = run_pass(cases, f"pass {i + 1}/3")
        passes.append(probs)
        scores.append(score_pass(probs, key))
        tot_usd += usd

    summary = {
        "k": 3,
        "total_usd": round(tot_usd, 6),
        "contradictory_caught_mean": round(
            statistics.mean(s["contradictory_caught"] for s in scores), 4
        ),
        "contradictory_caught_sd": round(
            statistics.stdev(s["contradictory_caught"] for s in scores), 4
        ),
        "accurate_preserved_mean": round(
            statistics.mean(s["accurate_preserved"] for s in scores), 4
        ),
        "accurate_preserved_sd": round(
            statistics.stdev(s["accurate_preserved"] for s in scores), 4
        ),
        "passes": scores,
    }
    out = {"study": panel["study"], "issue": panel["issue"], "summary": summary, "runs": passes}
    (HERE / "sealed-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
