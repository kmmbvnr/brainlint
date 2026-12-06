"""Step 0 offline analyzer for #397 (LunaDecider reader state go/no-go decision).

Combines:
- Two independent blind AI adjudications (`step0-adjudication-pro.json` and
  `step0-adjudication-flash.json`), pre-locked with `step0-pre-run.sha256`
- Exact `#381` offline recording traces (`step0-trace.json`, zero API calls)

Computes:
- Inter-adjudicator agreement & Cohen's kappa on `is_genuine_fp` and `intro_timing`
- Exact breakdown of genuine LOD003 FPs by `intro_timing` (`earlier_sentence`,
  `same_sentence`, `next_sentence`, `not_a_term`)
- For every `earlier_sentence` case: whether Stage 2 ran on the introducing sentence,
  whether `taught_terms` captured the term, and whether `explicit_unknown` still held it
- Exact go/no-go share against the #397 threshold (>= 30% of genuine LOD003 FPs
  explained by "introduced earlier, not in `taught` at the time of the flag").
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


def cohens_kappa(a: list[Any], b: list[Any]) -> float:
    n = len(a)
    assert n == len(b) and n > 0
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    ca = Counter(a)
    cb = Counter(b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    return 1.0 if pe == 1.0 else round((po - pe) / (1.0 - pe), 4)


def analyze_corpus(
    name: str,
    traces: list[dict[str, Any]],
    pro: dict[str, dict[str, Any]],
    flash: dict[str, dict[str, Any]],
    *,
    active_only: bool = False,
) -> dict[str, Any]:
    rows = [t for t in traces if not active_only or t["still_active_on_main"]]
    fp_a = [pro[r["row_id"]]["is_genuine_fp"] for r in rows]
    fp_b = [flash[r["row_id"]]["is_genuine_fp"] for r in rows]
    tm_a = [pro[r["row_id"]]["intro_timing"] for r in rows]
    tm_b = [flash[r["row_id"]]["intro_timing"] for r in rows]

    agreed_genuine_fps: list[dict[str, Any]] = []
    earlier_details: list[dict[str, Any]] = []
    timing_counts: Counter[str] = Counter()

    for tr in rows:
        rid = tr["row_id"]
        pa = pro[rid]
        pb = flash[rid]
        both_fp = pa["is_genuine_fp"] and pb["is_genuine_fp"]
        either_fp = pa["is_genuine_fp"] or pb["is_genuine_fp"]
        if both_fp:
            agreed_genuine_fps.append(tr)
            if pa["intro_timing"] == pb["intro_timing"]:
                timing_counts[pa["intro_timing"]] += 1
            else:
                timing_counts[f"disagreed:{pa['intro_timing']}/{pb['intro_timing']}"] += 1

        if pa["intro_timing"] == "earlier_sentence" or pb["intro_timing"] == "earlier_sentence":
            by_sid = {e["id"]: e for e in tr["earlier_sentences"]}
            sids = sorted({s for s in (pa["earlier_intro_sid"], pb["earlier_intro_sid"]) if s})
            intro_trace = []
            for sid in sids:
                e = by_sid.get(sid)
                intro_trace.append(
                    {
                        "sid": sid,
                        "line": e["line"] if e else None,
                        "stage2_called": e["stage2_called"] if e else None,
                        "taught_terms_emitted": e["taught_terms_emitted"] if e else None,
                    }
                )
            in_taught = any(
                tr["quote"].casefold() in t.casefold() or t.casefold() in tr["quote"].casefold()
                for t in tr["taught_so_far_at_flag"]
            )
            earlier_details.append(
                {
                    "row_id": rid,
                    "doc_or_case": tr["doc_or_case"],
                    "line": tr["line"],
                    "quote": tr["quote"],
                    "still_active_on_main": tr["still_active_on_main"],
                    "both_fp": both_fp,
                    "either_fp": either_fp,
                    "pro_timing": pa["intro_timing"],
                    "flash_timing": pb["intro_timing"],
                    "pro_sid": pa["earlier_intro_sid"],
                    "flash_sid": pb["earlier_intro_sid"],
                    "pro_how": pa["earlier_intro_how"],
                    "flash_how": pb["earlier_intro_how"],
                    "intro_trace": intro_trace,
                    "taught_so_far_at_flag": tr["taught_so_far_at_flag"],
                    "explicit_unknown_at_flag": tr["explicit_unknown_at_flag"],
                    "term_in_taught_so_far": in_taught,
                    "substantive_both": (
                        pa["intro_timing"] == "earlier_sentence"
                        and pb["intro_timing"] == "earlier_sentence"
                        and pa["earlier_intro_how"]
                        in ("defined", "role_described", "worked_example")
                        and pb["earlier_intro_how"]
                        in ("defined", "role_described", "worked_example")
                    ),
                    "any_earlier_both": (
                        pa["intro_timing"] == "earlier_sentence"
                        and pb["intro_timing"] == "earlier_sentence"
                    ),
                }
            )

    n_fp = len(agreed_genuine_fps)
    n_substantive_not_learned = sum(
        1
        for d in earlier_details
        if d["both_fp"] and d["substantive_both"] and not d["term_in_taught_so_far"]
    )
    n_any_earlier_agreed = sum(
        1
        for d in earlier_details
        if d["both_fp"] and d["any_earlier_both"] and not d["term_in_taught_so_far"]
    )
    n_any_earlier_union = sum(
        1 for d in earlier_details if d["either_fp"] and not d["term_in_taught_so_far"]
    )

    return {
        "corpus": name,
        "active_only": active_only,
        "total_rows": len(rows),
        "fp_agreement": {
            "exact": sum(x == y for x, y in zip(fp_a, fp_b, strict=True)),
            "total": len(rows),
            "rate": round(sum(x == y for x, y in zip(fp_a, fp_b, strict=True)) / len(rows), 4),
            "kappa": cohens_kappa(fp_a, fp_b),
        },
        "timing_agreement": {
            "exact": sum(x == y for x, y in zip(tm_a, tm_b, strict=True)),
            "total": len(rows),
            "rate": round(sum(x == y for x, y in zip(tm_a, tm_b, strict=True)) / len(rows), 4),
            "kappa": cohens_kappa(tm_a, tm_b),
        },
        "agreed_genuine_fp_count": n_fp,
        "agreed_genuine_fp_timing_breakdown": dict(timing_counts),
        "introduced_earlier_substantive_not_in_taught": {
            "count": n_substantive_not_learned,
            "denominator": n_fp,
            "share": round(n_substantive_not_learned / n_fp, 4) if n_fp else 0.0,
        },
        "introduced_earlier_any_agreed_not_in_taught": {
            "count": n_any_earlier_agreed,
            "denominator": n_fp,
            "share": round(n_any_earlier_agreed / n_fp, 4) if n_fp else 0.0,
        },
        "introduced_earlier_upper_bound_union": {
            "count": n_any_earlier_union,
            "denominator": n_fp,
            "share": round(n_any_earlier_union / n_fp, 4) if n_fp else 0.0,
        },
        "earlier_details": earlier_details,
    }


def main() -> None:
    traces = json.loads((HERE / "step0-trace.json").read_text(encoding="utf-8"))
    pro = json.loads((HERE / "step0-adjudication-pro.json").read_text(encoding="utf-8"))
    flash = json.loads((HERE / "step0-adjudication-flash.json").read_text(encoding="utf-8"))

    report = {
        "status": "AI-adjudicated, pending human validation",
        "golden_all_23": analyze_corpus("golden", traces["golden"], pro["golden"], flash["golden"]),
        "d9_all_30": analyze_corpus("d9", traces["d9"], pro["d9"], flash["d9"], active_only=False),
        "d9_active_post_395": analyze_corpus(
            "d9", traces["d9"], pro["d9"], flash["d9"], active_only=True
        ),
    }
    (HERE / "step0-summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
