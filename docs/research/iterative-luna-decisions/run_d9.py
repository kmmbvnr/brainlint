"""Phase 2 benchmark for #356: Run iterative Decisions+Luna across all 12 public D9 documents."""

from __future__ import annotations

import json
import os
import sys
import tarfile
import tempfile
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from engine import BudgetLedger, IterativeFinding, run_iterative_reader  # noqa: E402
from score import CORPUS, measure  # noqa: E402

from brainlint.diagnostics import LineIndex  # noqa: E402
from brainlint.models import Misconception, Persona  # noqa: E402
from brainlint.sources import read_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402

ENABLED_RULES = ("MIS001", "LOD002", "LOD003")
BUNDLE = ROOT / "qa/reports/d9-evaluation/runtime.tar.gz"


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.strip().startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _code_maps(sentences, code_blocks, text: str):
    before: dict[str, tuple[str, ...]] = {}
    after: dict[str, tuple[str, ...]] = {}
    if not code_blocks or not sentences:
        return before, after
    starts = [b[0] for b in code_blocks]
    for i, sent in enumerate(sentences):
        prev_end = sentences[i - 1].span[1] if i > 0 else 0
        lo = bisect_left(starts, prev_end)
        hi = bisect_left(starts, sent.span[0])
        if lo < hi:
            before[sent.id] = tuple(text[b[0] : b[1]] for b in code_blocks[lo:hi])
        next_start = sentences[i + 1].span[0] if i + 1 < len(sentences) else 10**9
        lo2 = bisect_left(starts, sent.span[1])
        hi2 = bisect_left(starts, next_start)
        if lo2 < hi2:
            after[sent.id] = tuple(text[b[0] : b[1]] for b in code_blocks[lo2:hi2])
    return before, after


def _heading_map(sentences, sections):
    by_idx = {s.id: s.title for s in sections}
    return {s.id: by_idx.get(s.section) for s in sentences}


def _to_warning_dicts(
    findings: list[IterativeFinding],
    sent_by_id: dict,
    persona_id: str,
) -> list[dict]:
    warnings = []
    for f in findings:
        s = sent_by_id[f.sentence_id]
        warnings.append(
            {
                "rule_id": f.rule,
                "line": f.line,
                "start": s.span[0],
                "end": s.span[1],
                "message": f.reason,
                "metrics": {
                    "sentence": f.sentence_id,
                    "personas": [persona_id],
                    "advice": f.edit,
                    "evidence": {persona_id: [{"quote": f.quote}]},
                },
            }
        )
    return warnings


def run_one_doc(doc_id: str, cfg_raw: dict, ledger: BudgetLedger) -> dict:
    src_path = CORPUS / f"{doc_id}.md"
    source = read_source(src_path)
    sections, sentences = split_source(source)
    index = LineIndex(source.text)
    line_of = {s.id: index.position(s.span[0])[0] for s in sentences}
    sent_by_id = {s.id: s for s in sentences}
    code_before, code_after = _code_maps(sentences, source.code_blocks, source.text)
    headings = _heading_map(sentences, sections)

    p_raw = cfg_raw["personas"][0]
    persona = Persona(
        id=p_raw["id"],
        audience=p_raw.get("audience", "primary"),
        stereotype=p_raw["stereotype"],
        goal=p_raw["goal"],
        overlay=dict(p_raw.get("overlay", {})),
        misconceptions=[Misconception(**m) for m in p_raw.get("misconceptions", [])],
        load_ceiling=p_raw.get("load_ceiling", 3),
        informativeness_floor=p_raw.get("informativeness_floor", 0),
    )
    vocab = cfg_raw.get("concepts", {})
    lang = cfg_raw.get("lang", "en")

    res = run_iterative_reader(
        sentences=sentences,
        line_of=line_of,
        persona=persona,
        vocabulary=vocab,
        lang=lang,
        enabled_rules=ENABLED_RULES,
        ledger=ledger,
        mode="screen_luna_low_gate",
        code_before_by_sid=code_before,
        code_after_by_sid=code_after,
        heading_by_sid=headings,
    )

    # Also evaluate pre-gate (Stage 1 + Stage 2 without Stage 3) at zero extra API cost
    all_s2 = sorted(
        [*res.findings, *res.withdrawn],
        key=lambda f: int(f.sentence_id.lstrip("s")),
    )

    ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
    w_gated = _to_warning_dicts(res.findings, sent_by_id, persona.id)
    w_nogate = _to_warning_dicts(all_s2, sent_by_id, persona.id)
    m_gated, _ = measure(ann, w_gated, [])
    m_nogate, _ = measure(ann, w_nogate, [])

    return {
        "doc_id": doc_id,
        "sentences": len(sentences),
        "marks": len(ann["marks"]),
        "usd": res.usd,
        "calls": res.calls,
        "stage1_calls": res.stage1_calls,
        "stage2_calls": res.stage2_calls,
        "stage3_calls": res.stage3_calls,
        "latency_s": res.latency_s,
        "gated": {
            "warnings": len(res.findings),
            "exact": len(m_gated["rule_line"]),
            "overlaps": len(m_gated["overlap"]),
            "exact_marks": sorted(m_gated["rule_line"].keys()),
            "overlap_marks": sorted(m_gated["overlap"].keys()),
            "findings": [
                {
                    "sentence_id": f.sentence_id,
                    "line": f.line,
                    "rule": f.rule,
                    "quote": f.quote,
                    "reason": f.reason,
                    "edit": f.edit,
                    "stage1_probs": f.stage1_probs,
                    "stage3_probs": f.stage3_probs,
                }
                for f in res.findings
            ],
        },
        "nogate": {
            "warnings": len(all_s2),
            "exact": len(m_nogate["rule_line"]),
            "overlaps": len(m_nogate["overlap"]),
            "exact_marks": sorted(m_nogate["rule_line"].keys()),
            "overlap_marks": sorted(m_nogate["overlap"].keys()),
            "withdrawn": [
                {
                    "sentence_id": f.sentence_id,
                    "line": f.line,
                    "rule": f.rule,
                    "quote": f.quote,
                    "reason": f.reason,
                    "edit": f.edit,
                    "withdrawn_reason": f.withdrawn_reason,
                    "stage1_probs": f.stage1_probs,
                    "stage3_probs": f.stage3_probs,
                }
                for f in res.withdrawn
            ],
        },
    }


def main() -> None:
    load_env()
    ledger = BudgetLedger(HERE / "ledger-d9.json", cap_usd=1.50)

    docs = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(BUNDLE) as arc:
            arc.extractall(root, filter="data")
        manifest = json.loads((root / "manifest.json").read_bytes())
        for row in manifest:
            doc_id = row["id"]
            cfg_raw = yaml.safe_load((root / "configs" / f"{doc_id}.yaml").read_bytes())
            docs.append((doc_id, cfg_raw))

    print(f"Running iterative Decisions+Luna across {len(docs)} D9 documents...")
    rows = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [(doc_id, pool.submit(run_one_doc, doc_id, cfg, ledger)) for doc_id, cfg in docs]
        for doc_id, fut in futs:
            r = fut.result()
            rows.append(r)
            print(
                f"  {doc_id:<34} sents={r['sentences']:>3} "
                f"s1={r['stage1_calls']:>3} s2={r['stage2_calls']:>3} s3={r['stage3_calls']:>2} | "
                f"gated: warn={r['gated']['warnings']:>2} "
                f"ex={r['gated']['exact']}/{r['marks']} ov={r['gated']['overlaps']}/{r['marks']} | "
                f"nogate: warn={r['nogate']['warnings']:>2} "
                f"ex={r['nogate']['exact']}/{r['marks']} "
                f"ov={r['nogate']['overlaps']}/{r['marks']} | "
                f"${r['usd']:.4f}"
            )

    (HERE / "d9-results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    tot_s = sum(r["sentences"] for r in rows)
    tot_usd = sum(r["usd"] for r in rows)
    tot_s1 = sum(r["stage1_calls"] for r in rows)
    tot_s2 = sum(r["stage2_calls"] for r in rows)
    tot_s3 = sum(r["stage3_calls"] for r in rows)
    g_warn = sum(r["gated"]["warnings"] for r in rows)
    g_ex = sum(r["gated"]["exact"] for r in rows)
    g_ov = sum(r["gated"]["overlaps"] for r in rows)
    n_warn = sum(r["nogate"]["warnings"] for r in rows)
    n_ex = sum(r["nogate"]["exact"] for r in rows)
    n_ov = sum(r["nogate"]["overlaps"] for r in rows)

    print("\n=== D9 FULL 12-DOCUMENT SUMMARY (1,056 positions, 34 marks, 32 labeled) ===")
    pct = 100 * tot_s2 / tot_s
    print(f"Total USD: ${tot_usd:.5f} (Stage1={tot_s1}, Stage2={tot_s2} [{pct:.1f}%], S3={tot_s3})")
    print("  Code baseline (#312):       exact= 0/32  overlaps= 3/34  warnings= 79")
    print("  #265 Arm D (Luna none):     exact=13/32  overlaps=18/34  warnings=163  ($2.4098)")
    print(
        f"  I1 No-Gate (S1+Luna low):   exact={n_ex:>2}/32  overlaps={n_ov:>2}/34  "
        f"warnings={n_warn:>3}  (${tot_usd:.4f})"
    )
    print(
        f"  I1 Gated   (S1+Luna+S3):    exact={g_ex:>2}/32  overlaps={g_ov:>2}/34  "
        f"warnings={g_warn:>3}  (${tot_usd:.4f})"
    )


if __name__ == "__main__":
    main()
