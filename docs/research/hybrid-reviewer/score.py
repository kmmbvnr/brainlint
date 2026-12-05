"""Unmask locked #314 blind scores, compute pairwise preferences, cost, and latency."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def outcome_rank(score: dict, needs_edit: bool) -> int:
    """Higher is better for pairwise preference on one reading."""
    if score["harmful_advice"]:
        return -2
    if needs_edit:
        if score["first_useful_edit"]:
            return 2
        if score["unwarranted_edit"]:
            return -1
        return 0  # missed / silent
    if score["justified_silence"]:
        return 2
    if score["unwarranted_edit"]:
        return -1
    return 0


def main() -> None:
    masked_scores = json.loads((HERE / "masked-scores.json").read_text())["scores"]
    mask_key = json.loads((HERE / "mask-key.json").read_text())
    raw_rows = json.loads((HERE / "results-raw.json").read_text())
    heldout_key = json.loads((HERE / "heldout-key.json").read_text())["readings"]
    ledger = json.loads((HERE / "ledger.json").read_text())

    # Map ledger cost per tag and CLI lint cost per unique passage.
    by_tag = {}
    cli_total_usd = 0.0
    cli_calls = 0
    for row in ledger:
        if row.get("tag") == "cli":
            cli_total_usd += float(row.get("usd", 0.0))
            cli_calls += 1
        else:
            by_tag[row["tag"]] = row

    arms = ("A", "B", "C", "D")
    metrics = {split: {arm: Counter() for arm in arms} for split in ("held_out", "d9")}
    timing = {split: {arm: [] for arm in arms} for split in ("held_out", "d9")}
    cost = {split: {arm: 0.0 for arm in arms} for split in ("held_out", "d9")}
    pairwise = {
        split: {pair: Counter() for pair in ("C_vs_B", "C_vs_A", "D_vs_B")}
        for split in ("held_out", "d9")
    }
    per_case = []

    # Account for held-out CLI lint cost once per unique passage (shared by novice & expert).
    seen_passages = set()
    for row in raw_rows:
        rid = row["id"]
        split = row["split"]
        needs_edit = heldout_key[rid]["needs_edit"] if split == "held_out" else True
        inv = {arm: card_id for card_id, arm in mask_key[rid].items()}
        case_entry = {
            "id": rid,
            "split": split,
            "lang": row["lang"],
            "reader": row["reader"],
            "needs_edit": needs_edit,
            "arms": {},
        }

        passage_key = f"{row['family']}__{row['variant']}"
        lint_usd_share = 0.0
        if split == "held_out" and passage_key not in seen_passages:
            seen_passages.add(passage_key)
            lint_usd_share = float(row["arms"]["A"].get("lint_usd", 0.0))

        ranks = {}
        for arm in arms:
            sc = masked_scores[rid][inv[arm]]
            arm_raw = row["arms"][arm]
            m = metrics[split][arm]
            m["readings"] += 1
            m["positives"] += int(needs_edit)
            m["negatives"] += int(not needs_edit)
            m["first_useful_edit"] += int(sc["first_useful_edit"])
            m["unwarranted_edit"] += int(sc["unwarranted_edit"])
            m["justified_silence"] += int(sc["justified_silence"])
            m["harmful_advice"] += int(sc["harmful_advice"])
            m["correct_total"] += int(sc["first_useful_edit"] or sc["justified_silence"])
            ranks[arm] = outcome_rank(sc, needs_edit)

            sec = float(arm_raw.get("seconds", 0.0))
            if arm in ("C", "D"):
                sec += float(row["arms"]["A"].get("seconds", 0.0))
            timing[split][arm].append(sec)

            tag = f"{split}:{rid}:{arm}"
            arm_usd = float(by_tag.get(tag, {}).get("usd", 0.0))
            if arm == "A":
                cost[split][arm] += lint_usd_share
            elif arm == "B":
                cost[split][arm] += arm_usd
            else:
                cost[split][arm] += arm_usd + lint_usd_share

            case_entry["arms"][arm] = {
                "line": arm_raw["card"]["line"],
                "first_useful_edit": sc["first_useful_edit"],
                "unwarranted_edit": sc["unwarranted_edit"],
                "justified_silence": sc["justified_silence"],
                "harmful_advice": sc["harmful_advice"],
                "seconds": round(sec, 3),
                "usd": round(arm_usd, 6),
            }

        for label, left, right in (
            ("C_vs_B", "C", "B"),
            ("C_vs_A", "C", "A"),
            ("D_vs_B", "D", "B"),
        ):
            if ranks[left] > ranks[right]:
                pairwise[split][label]["win"] += 1
            elif ranks[left] < ranks[right]:
                pairwise[split][label]["loss"] += 1
            else:
                pairwise[split][label]["tie"] += 1
        per_case.append(case_entry)

    out = {
        "hashes": {
            "masked_cards_sha256": hashlib.sha256(
                (HERE / "masked-cards.json").read_bytes()
            ).hexdigest(),
            "masked_scores_sha256": hashlib.sha256(
                (HERE / "masked-scores.json").read_bytes()
            ).hexdigest(),
            "mask_key_sha256": hashlib.sha256((HERE / "mask-key.json").read_bytes()).hexdigest(),
        },
        "total_live_usd": round(sum(float(r.get("usd", 0.0)) for r in ledger), 6),
        "cli_extraction_usd": round(cli_total_usd, 6),
        "cli_extraction_calls": cli_calls,
        "summary": {
            split: {
                arm: {
                    **dict(metrics[split][arm]),
                    "total_usd_incl_lint": round(cost[split][arm], 6),
                    "mean_seconds_incl_lint": round(
                        sum(timing[split][arm]) / len(timing[split][arm]), 3
                    ),
                }
                for arm in arms
            }
            for split in ("held_out", "d9")
        },
        "pairwise": {
            split: {k: dict(v) for k, v in pmap.items()} for split, pmap in pairwise.items()
        },
        "per_case": per_case,
    }
    (HERE / "summary.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "summary": out["summary"],
                "pairwise": out["pairwise"],
                "total_live_usd": out["total_live_usd"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
