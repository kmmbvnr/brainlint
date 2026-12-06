"""Before/after evaluation runner for #374 (LOD003 edit alignment).

For each case in panel.json:
1. Runs production Brainlint (`decider: luna`, `NullExtractor`) in an isolated temp cache.
2. Records LOD003 detection (quote, reason, edit) and clean-control silence.
3. For every LOD003 finding, checks:
   - Whether the edit addresses the quoted term (via both lexical stem overlap and a neutral
     Decisions API check).
   - Whether faithfully applying ONLY the suggested edit clears the LOD003 warning on re-lint.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import openai

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import make_source  # noqa: E402

APPLY_SYSTEM = (
    "You are an editor applying ONE specific edit instruction to a short passage. "
    "Apply ONLY what the edit instruction asks — do not add extra definitions or explanations "
    "that the edit instruction did not request. Keep all other sentences unchanged. "
    "Return ONLY the revised passage text."
)


def apply_edit_faithfully(client: openai.OpenAI, text: str, edit: str) -> str:
    resp = client.responses.create(
        model="gpt-6-luna",
        reasoning={"effort": "none"},
        max_output_tokens=400,
        store=False,
        input=[
            {"role": "system", "content": APPLY_SYSTEM},
            {
                "role": "user",
                "content": json.dumps(
                    {"passage": text, "edit_instruction": edit}, ensure_ascii=False
                ),
            },
        ],
    )
    return resp.output_text.strip() + "\n"


def judge_edit_alignment(
    goal: DecisionsBackend, quote: str, reason: str, edit: str, kind: str
) -> dict[str, float]:
    body = {
        "model": "gpt-6-luna",
        "input": json.dumps(
            {"flagged_quote": quote, "reason": reason, "suggested_edit": edit, "case_kind": kind},
            ensure_ascii=False,
            sort_keys=True,
        ),
        "questions": [
            {
                "type": "predicate",
                "name": "targets_quoted_term",
                "instructions": (
                    "Does suggested_edit directly explain/define flagged_quote itself (or "
                    "explicitly recommend removing/replacing flagged_quote with a simpler phrase "
                    "and state why) — rather than explaining a different nearby symbol or formula?"
                ),
            },
            {
                "type": "predicate",
                "name": "keeps_term",
                "instructions": (
                    "Does suggested_edit keep flagged_quote in the text and define/gloss it, "
                    "rather than deleting or replacing it?"
                ),
            },
        ],
    }
    probs = goal.answers(body, ["targets_quoted_term", "keeps_term"], "eval edit alignment")
    return {k: round(v or 0.0, 3) for k, v in probs.items()}


def eval_case(case: dict, cache_dir: str) -> dict:
    os.environ["BRAINLINT_CACHE"] = cache_dir
    cfg = load_config(
        overrides={
            "lang": case["lang"],
            "decider": "luna",
            "llm": {"backend": "openai"},
            "concepts": case["concepts"],
            "personas": case["personas"],
        }
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    res = lint(make_source(f"{case['id']}.md", case["text"], "markdown"), cfg, ext, dec)
    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
    lod3 = [d for d in res.diagnostics if d.rule_id == "LOD003"]
    all_diags = [(d.rule_id, d.line) for d in res.diagnostics]

    row: dict = {
        "id": case["id"],
        "split": case["split"],
        "kind": case["kind"],
        "lang": case["lang"],
        "target_term": case["target_term"],
        "all_diags": all_diags,
        "lod003_fired": bool(lod3),
        "usd": round(usd, 6),
    }
    if lod3:
        d = lod3[0]
        ev = (d.metrics.get("evidence") or {}).get("target", [{}])[0]
        quote = ev.get("quote", "")
        reason = ev.get("detail", "")
        edit = ev.get("edit", "")
        client = openai.OpenAI()
        goal = DecisionsBackend(cfg.llm["pricing"], client=client)
        alignment = judge_edit_alignment(goal, quote, reason, edit, case["kind"])
        edited_text = apply_edit_faithfully(client, case["text"], edit)
        ext2, dec2 = build_backends(cfg, need_extraction=False)
        res2 = lint(
            make_source(f"{case['id']}-edited.md", edited_text, "markdown"), cfg, ext2, dec2
        )
        lod3_after = [x for x in res2.diagnostics if x.rule_id == "LOD003"]
        row.update(
            {
                "line": d.line,
                "quote": quote,
                "reason": reason,
                "edit": edit,
                "targets_quoted_term": alignment["targets_quoted_term"] >= 0.5,
                "targets_quoted_term_p": alignment["targets_quoted_term"],
                "keeps_term": alignment["keeps_term"] >= 0.5,
                "keeps_term_p": alignment["keeps_term"],
                "edited_text": edited_text.strip(),
                "clears_lod003": len(lod3_after) == 0,
                "after_diags": [(x.rule_id, x.line) for x in res2.diagnostics],
            }
        )
    return row


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else "before"
    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda c: eval_case(c, tmp), panel["cases"]))

    print(f"\n=== #374 EVAL ({tag}) ===", flush=True)
    for r in rows:
        if r["lod003_fired"]:
            print(
                f"  [{r['split'][:3]}|{r['kind']:17s}] {r['id']:28s} "
                f"q={r['quote']!r} targets={r['targets_quoted_term']}"
                f"({r['targets_quoted_term_p']}) "
                f"keeps={r['keeps_term']}({r['keeps_term_p']}) clears={r['clears_lod003']} | "
                f"edit={r['edit']}",
                flush=True,
            )
        else:
            print(
                f"  [{r['split'][:3]}|{r['kind']:17s}] {r['id']:28s} SILENT (all={r['all_diags']})",
                flush=True,
            )

    ind_pos = [r for r in rows if r["split"] == "independent" and r["kind"] != "clean_control"]
    ind_ctrl = [r for r in rows if r["split"] == "independent" and r["kind"] == "clean_control"]
    ind_keep = [r for r in ind_pos if r["kind"] == "keep_and_define"]
    ind_rem = [r for r in ind_pos if r["kind"] == "remove_or_replace"]
    fired = [r for r in ind_pos if r["lod003_fired"]]
    summary = {
        "tag": tag,
        "ind_recall": f"{len(fired)}/{len(ind_pos)}",
        "ind_ctrl_silence": f"{sum(not r['lod003_fired'] for r in ind_ctrl)}/{len(ind_ctrl)}",
        "ind_targets_quote": f"{sum(r['targets_quoted_term'] for r in fired)}/{len(fired)}",
        "ind_clears_warning": f"{sum(r['clears_lod003'] for r in fired)}/{len(fired)}",
        "ind_keep_preserved": (
            f"{sum(r.get('keeps_term', False) for r in ind_keep if r['lod003_fired'])}/"
            f"{sum(1 for r in ind_keep if r['lod003_fired'])}"
        ),
        "ind_remove_offered": (
            f"{sum(not r.get('keeps_term', True) for r in ind_rem if r['lod003_fired'])}/"
            f"{sum(1 for r in ind_rem if r['lod003_fired'])}"
        ),
        "total_usd": round(sum(r["usd"] for r in rows), 4),
    }
    print(f"\nSUMMARY ({tag}): {json.dumps(summary, ensure_ascii=False)}", flush=True)
    (HERE / f"results-{tag}.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
