"""Head-to-head benchmark on all 12 real D9 documents: decide-v7 vs direct whole-doc LLM prompts.

Compares on the exact `qa/reports/d9-evaluation/score.py` `measure()` scorer (34 QA marks across
12 real EN/RU documents, 32 rule-labeled marks):
  0. `decide_v7` (committed #381 recording + #412 3-run range & cost/latency reference)
  1. `direct_luna_5rules`  — 1 call/doc to `gpt-6-luna` (reasoning=low), same 5 active rules
  2. `direct_astra_5rules` — 1 call/doc to `gpt-6-astra` (reasoning=low), same 5 active rules
  3. `direct_astra_11rules`— 1 call/doc to `gpt-6-astra` (reasoning=low), all 11 Brainlint rules

Reports recall (exact, overlaps, docs_hit, per-rule recall), warning volume (noise / SNR),
cost (USD), latency (s), and mark-by-mark overlap/exclusivity between iterative decide-v7 and direct
whole-document prompts.
"""

from __future__ import annotations

import json
import statistics
import sys
import tarfile
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import openai
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS, measure  # noqa: E402

from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.reader_decider import _overlay_partitions  # noqa: E402
from brainlint.sources import read_source  # noqa: E402
from tests.quality_gate import LUNA_D9_ARCHIVE, REFERENCE  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

FIVE_RULES = {
    "MIS001": (
        "Sentence clashes with an active reader misconception without explicitly "
        "addressing or correcting it."
    ),
    "REF001": (
        "Back-reference (pronoun, demonstrative, citation) points to something "
        "never introduced earlier for this reader."
    ),
    "LOD003": (
        "Opaque specialized term, symbol, or domain concept unfamiliar to this reader "
        "(overlay 0 or 1) is used as known without inline or prior definition."
    ),
    "LOD002": (
        "Conclusion, causal claim, or instruction skips a necessary connecting premise "
        "or mechanism this reader cannot supply."
    ),
    "RED001": (
        "Pure empty filler or redundant repetition adding no concrete fact, value, "
        "step, condition, or source."
    ),
}

ELEVEN_RULES = {
    **FIVE_RULES,
    "LOD001": "Too many unfamiliar interacting concepts packed into one sentence for this reader.",
    "MEM001": "Earlier taught concept reused after a long gap without enough reminder.",
    "QUD001": (
        "Detailed mechanism introduced before the reader knows what problem or question it serves."
    ),
    "QUD002": "Substantive question raised in a section that the section never answers.",
    "QUD003": "Too many open questions left unanswered at once.",
    "RED002": "Passage or sentence clearly off this reader's stated reading goal.",
}


def numbered_doc(text: str) -> str:
    return "\n".join(f"L{i}: {line}" for i, line in enumerate(text.splitlines(), 1))


def direct_schema(rule_ids: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["findings"],
        "properties": {
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["rule_id", "line", "quote", "reason", "edit"],
                    "properties": {
                        "rule_id": {"type": "string", "enum": rule_ids},
                        "line": {"type": "integer"},
                        "quote": {"type": "string"},
                        "reason": {"type": "string"},
                        "edit": {"type": "string"},
                    },
                },
            }
        },
    }


def make_system_prompt(rules: dict[str, str], lang: str) -> str:
    lang_name = "Russian" if lang == "ru" else "English"
    rule_lines = "\n".join(f"- {k}: {v}" for k, v in rules.items())
    return (
        "You are a precision-focused prose linter simulating ONE specific reader reading the "
        "document strictly from top to bottom.\n"
        "Report ONLY genuine comprehension blockers, dangling references, unaddressed "
        "misconceptions, or clear rule violations for THIS specific reader — never stylistic "
        "nitpicks or terms the reader already knows (`explicit_known`).\n"
        "Respect `explicit_unknown` (level 0) and `explicit_heard_of_only` (level 1: heard the "
        "name only, still needs explanation) and `active_misconceptions`.\n"
        "Do NOT flag a term if it is already explained earlier, in the same sentence, in the same "
        "table row, or in the immediately following 1–2 sentences. Do NOT repeat the same "
        "undefined term twice in the same section.\n"
        "For each finding, return:\n"
        "- `rule_id`: one of the allowed rule codes below\n"
        "- `line`: exact 1-based line number (matching `L<n>:`) of the first sentence where the "
        "reader hits the problem\n"
        "- `quote`: exact verbatim substring copied from that line\n"
        "- `reason` and `edit`: concise, concrete, written in "
        f"{lang_name}.\n\n"
        f"Allowed rules:\n{rule_lines}"
    )


def anchor_warning(source_text: str, finding: dict[str, Any]) -> dict[str, Any] | None:
    lines = source_text.splitlines(keepends=True)
    line_no = int(finding.get("line") or 0)
    if line_no < 1 or line_no > len(lines):
        return None
    line_start = sum(len(x) for x in lines[: line_no - 1])
    line_str = lines[line_no - 1]
    line_end = line_start + max(1, len(line_str.rstrip("\r\n")))
    quote = (finding.get("quote") or "").strip()
    start, end = line_start, min(len(source_text), line_end)
    if quote:
        pos = line_str.find(quote)
        if pos >= 0:
            start = line_start + pos
            end = start + len(quote)
    if end <= start:
        end = min(len(source_text), start + 1)
    return {
        "rule_id": finding["rule_id"],
        "line": line_no,
        "start": start,
        "end": end,
        "message": f"“{quote}”: {finding.get('reason', '')} Edit: {finding.get('edit', '')}",
        "metrics": {"evidence": {"direct": [{"quote": quote}]}} if quote else {},
    }


def eval_decide_v7_offline(d9_root: Path) -> dict[str, Any]:
    d9_rules = {r: {"enabled": True} for r in FIVE_RULES}
    per_doc: dict[str, Any] = {}
    rule_exact: Counter[str] = Counter()
    rule_overlap: Counter[str] = Counter()
    rule_marks: Counter[str] = Counter()
    rule_warnings: Counter[str] = Counter()
    hit_mark_ids: dict[str, set[str]] = {"exact": set(), "overlap": set()}

    with tempfile.TemporaryDirectory() as rec_tmp:
        with tarfile.open(LUNA_D9_ARCHIVE) as tf:
            tf.extractall(rec_tmp, filter="data")
        for cfg_path in sorted((d9_root / "configs").glob("*.yaml")):
            doc_id = cfg_path.stem
            ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
            cfg = load_config(
                str(cfg_path),
                overrides={
                    "decider": "luna",
                    "llm": {"backend": "replay", "fixtures": str(Path(rec_tmp) / f"{doc_id}.json")},
                    "rules": d9_rules,
                },
            )
            res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg)
            ws = [d.to_dict() for d in res.diagnostics]
            matched, _ = measure(ann, ws, [])
            for w in ws:
                rule_warnings[w["rule_id"]] += 1
            for idx, mark in enumerate(ann["marks"], 1):
                mr = mark["rule"]
                rule_marks[mr] += 1
                mid = f"{doc_id}#m{idx}:{mr}@L{mark['line']}"
                if idx in matched["rule_line"]:
                    rule_exact[mr] += 1
                    hit_mark_ids["exact"].add(mid)
                if idx in matched["overlap"]:
                    rule_overlap[mr] += 1
                    hit_mark_ids["overlap"].add(mid)
            per_doc[doc_id] = {
                "exact": len(matched["rule_line"]),
                "overlaps": len(matched["overlap"]),
                "warnings": len(ws),
                "marks": len(ann["marks"]),
            }

    total_w = sum(d["warnings"] for d in per_doc.values())
    total_ov = sum(d["overlaps"] for d in per_doc.values())
    total_ex = sum(d["exact"] for d in per_doc.values())
    return {
        "arm": "decide_v7",
        "exact": total_ex,
        "overlaps": total_ov,
        "docs_hit": sum(1 for d in per_doc.values() if d["exact"] > 0 or d["overlaps"] > 0),
        "warnings": total_w,
        "overlaps_per_warning": round(total_ov / total_w, 4) if total_w else 0.0,
        "per_rule_marks": dict(rule_marks),
        "per_rule_exact": dict(rule_exact),
        "per_rule_overlap": dict(rule_overlap),
        "per_rule_warnings": dict(rule_warnings),
        "hit_marks_exact": sorted(hit_mark_ids["exact"]),
        "hit_marks_overlap": sorted(hit_mark_ids["overlap"]),
        "per_doc": per_doc,
        # Empirical cost/latency from #412 fresh uncached D9 runs (mean of run1 & run2)
        "usd_total": 0.4918,
        "usd_per_doc": round(0.4918 / 12, 4),
        "wall_s": 446.2,
    }


def run_direct_arm(
    client: openai.OpenAI,
    d9_root: Path,
    arm_name: str,
    model: str,
    rules: dict[str, str],
) -> dict[str, Any]:
    doc_cfgs = sorted((d9_root / "configs").glob("*.yaml"))
    schema = direct_schema(list(rules.keys()))

    def _one_doc(cfg_path: Path) -> tuple[str, dict[str, Any]]:
        doc_id = cfg_path.stem
        ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
        md_text = (CORPUS / f"{doc_id}.md").read_text(encoding="utf-8")
        cfg = load_config(str(cfg_path), overrides={"decider": "luna"})
        p_bundle = cfg.require_personas()
        persona = p_bundle.personas[0]
        known, familiar, unknown, _, _ = _overlay_partitions(persona, p_bundle.concepts)
        payload = {
            "reader": {
                "id": persona.id,
                "stereotype": persona.stereotype,
                "goal": persona.goal,
                "explicit_known": known,
                "explicit_heard_of_only": familiar,
                "explicit_unknown": unknown,
                "active_misconceptions": [
                    {"id": m.id, "belief": m.text} for m in persona.misconceptions
                ],
            },
            "document": numbered_doc(md_text),
        }
        t0 = time.monotonic()
        resp = client.responses.create(
            model=model,
            store=False,
            reasoning={"effort": "low"},
            max_output_tokens=4000,
            input=[
                {"role": "system", "content": make_system_prompt(rules, cfg.lang)},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "d9_direct_lint",
                    "strict": True,
                    "schema": schema,
                }
            },
        )
        lat = time.monotonic() - t0
        u = resp.usage
        in_t = int(getattr(u, "input_tokens", 0) or 0)
        det = getattr(u, "input_tokens_details", None)
        cached_t = int(getattr(det, "cached_tokens", 0) or 0)
        out_t = int(getattr(u, "output_tokens", 0) or 0)
        r_in, r_cache, r_out = RATES[model]
        usd = (max(0, in_t - cached_t) * r_in + cached_t * r_cache + out_t * r_out) / 1_000_000
        parsed = json.loads(resp.output_text or '{"findings":[]}')
        raw_findings = parsed.get("findings") or []
        ws = [w for f in raw_findings if (w := anchor_warning(md_text, f)) is not None]
        matched, _ = measure(ann, ws, [])
        return doc_id, {
            "ann": ann,
            "raw_findings": raw_findings,
            "warnings": ws,
            "matched": matched,
            "usd": round(usd, 6),
            "latency_s": round(lat, 3),
            "input_tokens": in_t,
            "output_tokens": out_t,
        }

    t_wall = time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = dict(pool.map(_one_doc, doc_cfgs))
    wall_s = time.monotonic() - t_wall

    per_doc: dict[str, Any] = {}
    rule_exact: Counter[str] = Counter()
    rule_overlap: Counter[str] = Counter()
    rule_warnings: Counter[str] = Counter()
    hit_mark_ids: dict[str, set[str]] = {"exact": set(), "overlap": set()}

    for doc_id, rec in sorted(rows.items()):
        ann = rec["ann"]
        ws = rec["warnings"]
        matched = rec["matched"]
        for w in ws:
            rule_warnings[w["rule_id"]] += 1
        for idx, mark in enumerate(ann["marks"], 1):
            mr = mark["rule"]
            mid = f"{doc_id}#m{idx}:{mr}@L{mark['line']}"
            if idx in matched["rule_line"]:
                rule_exact[mr] += 1
                hit_mark_ids["exact"].add(mid)
            if idx in matched["overlap"]:
                rule_overlap[mr] += 1
                hit_mark_ids["overlap"].add(mid)
        per_doc[doc_id] = {
            "exact": len(matched["rule_line"]),
            "overlaps": len(matched["overlap"]),
            "warnings": len(ws),
            "marks": len(ann["marks"]),
            "usd": rec["usd"],
            "latency_s": rec["latency_s"],
            "findings": rec["raw_findings"],
        }

    total_w = sum(d["warnings"] for d in per_doc.values())
    total_ov = sum(d["overlaps"] for d in per_doc.values())
    total_ex = sum(d["exact"] for d in per_doc.values())
    total_usd = sum(d["usd"] for d in per_doc.values())
    mean_lat = statistics.mean(d["latency_s"] for d in per_doc.values())
    return {
        "arm": arm_name,
        "model": model,
        "n_rules": len(rules),
        "exact": total_ex,
        "overlaps": total_ov,
        "docs_hit": sum(1 for d in per_doc.values() if d["exact"] > 0 or d["overlaps"] > 0),
        "warnings": total_w,
        "overlaps_per_warning": round(total_ov / total_w, 4) if total_w else 0.0,
        "per_rule_exact": dict(rule_exact),
        "per_rule_overlap": dict(rule_overlap),
        "per_rule_warnings": dict(rule_warnings),
        "hit_marks_exact": sorted(hit_mark_ids["exact"]),
        "hit_marks_overlap": sorted(hit_mark_ids["overlap"]),
        "usd_total": round(total_usd, 6),
        "usd_per_doc": round(total_usd / 12, 6),
        "wall_s": round(wall_s, 2),
        "mean_doc_latency_s": round(mean_lat, 2),
        "per_doc": per_doc,
    }


def main() -> None:
    client = openai.OpenAI(timeout=90.0, max_retries=2)
    with tempfile.TemporaryDirectory() as td:
        d9_root = Path(td)
        with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
            tf.extractall(d9_root, filter="data")

        results: dict[str, Any] = {}
        results["decide_v7"] = eval_decide_v7_offline(d9_root)
        print(
            f"[decide_v7]            exact={results['decide_v7']['exact']}/32 "
            f"overlaps={results['decide_v7']['overlaps']}/34 "
            f"docs={results['decide_v7']['docs_hit']}/12 "
            f"warnings={results['decide_v7']['warnings']} "
            f"snr={results['decide_v7']['overlaps_per_warning']:.3f} "
            f"usd=${results['decide_v7']['usd_total']:.4f}",
            flush=True,
        )

        for name, model, rules in (
            ("direct_luna_5rules", "gpt-6-luna", FIVE_RULES),
            ("direct_astra_5rules", "gpt-6-astra", FIVE_RULES),
            ("direct_astra_11rules", "gpt-6-astra", ELEVEN_RULES),
        ):
            r = run_direct_arm(client, d9_root, name, model, rules)
            results[name] = r
            print(
                f"[{name:21s}] exact={r['exact']}/32 overlaps={r['overlaps']}/34 "
                f"docs={r['docs_hit']}/12 warnings={r['warnings']} "
                f"snr={r['overlaps_per_warning']:.3f} "
                f"usd=${r['usd_total']:.4f} wall={r['wall_s']}s",
                flush=True,
            )

    # Mark-by-mark comparison (decide_v7 vs direct_astra_5rules vs direct_astra_11rules)
    v7_ov = set(results["decide_v7"]["hit_marks_overlap"])
    a5_ov = set(results["direct_astra_5rules"]["hit_marks_overlap"])
    a11_ov = set(results["direct_astra_11rules"]["hit_marks_overlap"])
    l5_ov = set(results["direct_luna_5rules"]["hit_marks_overlap"])

    comparison = {
        "decide_v7_only_vs_astra5": sorted(v7_ov - a5_ov),
        "astra5_only_vs_decide_v7": sorted(a5_ov - v7_ov),
        "both_decide_v7_and_astra5": sorted(v7_ov & a5_ov),
        "decide_v7_only_vs_astra11": sorted(v7_ov - a11_ov),
        "astra11_only_vs_decide_v7": sorted(a11_ov - v7_ov),
        "luna5_only_vs_decide_v7": sorted(l5_ov - v7_ov),
        "decide_v7_only_vs_luna5": sorted(v7_ov - l5_ov),
    }

    live_usd = sum(
        results[k]["usd_total"]
        for k in ("direct_luna_5rules", "direct_astra_5rules", "direct_astra_11rules")
    )
    out = {
        "study": "d9-direct-prompt-baseline",
        "live_usd": round(live_usd, 6),
        "results": results,
        "comparison": comparison,
    }
    (HERE / "results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDONE | live_usd=${live_usd:.4f}")
    print("\n--- Per-rule exact / overlap / warnings ---")
    for arm in ("decide_v7", "direct_luna_5rules", "direct_astra_5rules", "direct_astra_11rules"):
        r = results[arm]
        print(
            f"{arm:22s}: exact={r['per_rule_exact']} | overlap={r['per_rule_overlap']} "
            f"| warnings={r['per_rule_warnings']}"
        )
    print("\n--- Exclusivity ---")
    for k, v in comparison.items():
        print(f"  {k}: ({len(v)}) {v}")


if __name__ == "__main__":
    main()
