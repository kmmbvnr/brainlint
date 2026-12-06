"""Step 0 offline trace & blind-pack extractor for #397 (LunaDecider reader state).

Replays the #381 recorded archives (`tests/fixtures/luna_gate/goldens.tar.gz` and `d9.tar.gz`)
with zero network calls (`BRAINLINT_OFFLINE=1`) to inspect, for every LOD003 FP from #390
(all 23 golden rows and all 30 stratified D9 rows):
1. Whether the warning still fires on current `main` (post-#387, post-#395 `table_row`).
2. Every earlier sentence `s1..s_{k-1}` before the flagged sentence `s_k`: its line, text,
   whether Stage 2 ran on that sentence for that persona, and what `taught_terms` Stage 2 emitted.
3. Exact Stage 2 inputs at `s_k`: `taught_so_far`, `explicit_unknown`, `explicit_heard_of_only`,
   and `explicit_known`.
4. Emits a blind pack (`step0-blind-pack.json`) with numbered sentences (`s1..s_{k+2}`) for two
   independent blind AI adjudicators to classify whether the term was introduced in an EARLIER
   sentence (`s_intro < s_flag`) and how (`named_only | defined | role_described | worked_example`),
   versus `same_sentence`, `next_sentence`, `not_introduced`, or `not_a_term`.
"""

from __future__ import annotations

import json
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import brainlint.reader_decider as rd  # noqa: E402
from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.diagnostics import LineIndex  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import read_source  # noqa: E402
from tests.quality_gate import CORPUS as D9_CORPUS  # noqa: E402
from tests.quality_gate import LUNA_D9_ARCHIVE as D9_ARCHIVE  # noqa: E402
from tests.quality_gate import LUNA_GOLDENS_ARCHIVE as GOLDENS_ARCHIVE  # noqa: E402
from tests.quality_gate import REFERENCE  # noqa: E402

D9_RUNTIME = REFERENCE / "runtime.tar.gz"
COMB_390 = ROOT / "docs/research/lod003-golden-fp/combined-adjudication.json"


def trace_document(source_path: Path, cfg: Any) -> dict[str, Any]:
    """Run offline replay with non-invasive tracing of Stage 2 calls and taught_terms."""
    import threading

    ext, dec = build_backends(cfg, need_extraction=False)
    assert isinstance(dec, rd.LunaDecider)

    stage2_by_sid: dict[tuple[str, str], dict[str, Any]] = {}
    orig_decide = dec.decide
    orig_call_stage2 = dec._call_stage2
    tls = threading.local()

    def _wrapped_decide(sentence: Any, extraction: Any, persona: Any, state: Any) -> Any:
        tls.sid = sentence.id
        tls.pid = persona.id
        tls.called = False
        tls.info = {}
        out = orig_decide(sentence, extraction, persona, state)
        with dec._lock:
            taught_after = list(dec._taught.get(persona.id, []))
            known, familiar, unknown, _, _ = rd._overlay_partitions(persona, dec.vocabulary)
            stage2_by_sid[(persona.id, sentence.id)] = {
                "stage2_called": bool(tls.called),
                "taught_terms_emitted": tls.info.get("taught_terms_emitted", []),
                "taught_so_far_before": tls.info.get("taught_so_far_before"),
                "taught_so_far_after": taught_after,
                "explicit_unknown": unknown,
                "explicit_heard_of_only": familiar,
                "explicit_known": known,
                "stage2_rule": tls.info.get("rule"),
                "stage2_quote": tls.info.get("quote"),
            }
        return out

    def _wrapped_s2(
        payload: dict[str, Any],
        enabled_rules: list[str],
        lang: str,
        misconception_ids: list[str],
    ) -> dict[str, Any] | None:
        res = orig_call_stage2(payload, enabled_rules, lang, misconception_ids)
        tls.called = True
        tls.info = {
            "taught_so_far_before": list(payload.get("taught_so_far", [])),
            "rule": (res or {}).get("rule", "none"),
            "quote": (res or {}).get("quote", ""),
            "taught_terms_emitted": list((res or {}).get("taught_terms", [])),
        }
        return res

    seen_sentences: list[Any] = []
    orig_prep = dec.prepare_step

    def _wrapped_prep(sentence: Any, context: Any) -> None:
        seen_sentences.append(sentence)
        orig_prep(sentence, context)

    dec.prepare_step = _wrapped_prep  # type: ignore[method-assign]
    dec.decide = _wrapped_decide  # type: ignore[method-assign]
    dec._call_stage2 = _wrapped_s2  # type: ignore[method-assign]

    src = read_source(str(source_path), "markdown")
    lidx = LineIndex(src.text)
    res = lint(src, cfg, ext, dec)
    sentences = [
        {
            "id": s.id,
            "idx": i,
            "line": lidx.position(s.span[0])[0],
            "span": list(s.span),
            "text": s.text,
            "protected_table_entry": bool(s.protected_table_entry),
        }
        for i, s in enumerate(seen_sentences)
    ]
    diags = [
        {
            "rule_id": d.rule_id,
            "line": d.line,
            "start": d.start,
            "end": d.end,
            "personas": list(d.metrics.get("personas") or []),
            "sentence": d.metrics.get("sentence"),
            "quote": d.metrics.get("quote", ""),
            "message": d.message,
        }
        for d in res.diagnostics
    ]
    return {
        "sentences": sentences,
        "stage2_by_sid": stage2_by_sid,
        "diagnostics": diags,
    }


def main() -> None:
    comb = json.loads(COMB_390.read_text(encoding="utf-8"))
    golden_traces: dict[str, dict[str, Any]] = {}
    d9_traces: dict[str, dict[str, Any]] = {}

    # 1. Replay all golden cases referenced in #390
    needed_goldens = {r["case_id"]: r["yaml_path"] for r in comb["golden_rows"]}
    with tempfile.TemporaryDirectory() as tmp:
        g_root = Path(tmp)
        with tarfile.open(GOLDENS_ARCHIVE) as arch:
            arch.extractall(g_root, filter="data")
        for case_id, rel_yaml in sorted(needed_goldens.items()):
            case_path = ROOT / rel_yaml
            case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
            cfg = load_config(
                overrides={
                    "lang": case["language"],
                    "decider": "luna",
                    "concepts": case.get("concepts") or {},
                    "personas": case["personas"],
                    "llm": {
                        "backend": "replay",
                        "fixtures": str(g_root / f"{case['id']}.json"),
                    },
                }
            )
            golden_traces[case_id] = {
                "case": case,
                "trace": trace_document(case_path.parent / case["text"], cfg),
            }

    # 2. Replay all D9 docs referenced in #390
    needed_d9 = sorted({r["doc_id"] for r in comb["d9_rows"]})
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        d9_root = root / "d9"
        rec_root = root / "rec"
        d9_root.mkdir()
        rec_root.mkdir()
        with tarfile.open(D9_RUNTIME) as arch:
            arch.extractall(d9_root, filter="data")
        with tarfile.open(D9_ARCHIVE) as arch:
            arch.extractall(rec_root, filter="data")
        for doc_id in needed_d9:
            cfg_path = d9_root / "configs" / f"{doc_id}.yaml"
            cfg = load_config(
                str(cfg_path),
                overrides={
                    "decider": "luna",
                    "llm": {
                        "backend": "replay",
                        "fixtures": str(rec_root / f"{doc_id}.json"),
                    },
                    "rules": {
                        "LOD002": {"enabled": True},
                        "LOD003": {"enabled": True},
                        "MIS001": {"enabled": True},
                        "REF001": {"enabled": True},
                        "RED001": {"enabled": True},
                    },
                },
            )
            src_path = D9_CORPUS / f"{doc_id}.md"
            d9_traces[doc_id] = {
                "cfg": cfg,
                "trace": trace_document(src_path, cfg),
            }

    # 3. Build rich trace records + blind pack for Step 0 adjudication
    trace_rows: dict[str, list[dict[str, Any]]] = {"golden": [], "d9": []}
    blind_pack: dict[str, list[dict[str, Any]]] = {"golden": [], "d9": []}

    def _build_row(
        corpus: str,
        row: dict[str, Any],
        trace: dict[str, Any],
        persona_id: str,
        persona_meta: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        sents = trace["sentences"]
        s2_map = trace["stage2_by_sid"]
        # Match the LOD003 diagnostic in current replay
        matching = [
            d
            for d in trace["diagnostics"]
            if d["rule_id"] == "LOD003"
            and d["line"] == row["line"]
            and (not persona_id or persona_id in d["personas"] or not d["personas"])
            and (row["quote"] in d["message"] or row["quote"] == d.get("quote"))
        ]
        if not matching:
            matching = [
                d
                for d in trace["diagnostics"]
                if d["rule_id"] == "LOD003"
                and d["line"] == row["line"]
                and (not persona_id or persona_id in d["personas"] or not d["personas"])
            ]
        still_active = bool(matching)
        flag_sid = matching[0]["sentence"] if matching else None
        if flag_sid is None and matching:
            # Map diagnostic span to sentence span
            d0 = matching[0]
            cand = [
                s
                for s in sents
                if s["span"][0] <= d0["start"] < s["span"][1]
                or (s["line"] == d0["line"] and row["quote"] in s["text"])
            ]
            flag_sid = cand[0]["id"] if cand else None
        if flag_sid is None:
            cand = [s for s in sents if s["line"] == row["line"] and row["quote"] in s["text"]]
            if not cand:
                cand = [s for s in sents if s["line"] == row["line"]]
            flag_sid = cand[0]["id"] if cand else None

        flag_idx = next((s["idx"] for s in sents if s["id"] == flag_sid), -1)
        pid = persona_id or (
            matching[0]["personas"][0] if matching and matching[0]["personas"] else ""
        )

        # Earlier sentences with stage2 trace
        earlier = []
        for s in sents[: max(flag_idx, 0)]:
            st = s2_map.get((pid, s["id"]), {})
            earlier.append(
                {
                    "id": s["id"],
                    "line": s["line"],
                    "text": s["text"],
                    "stage2_called": st.get("stage2_called", False),
                    "taught_terms_emitted": st.get("taught_terms_emitted", []),
                }
            )
        flag_st = s2_map.get((pid, flag_sid), {}) if flag_sid else {}
        flag_sent = sents[flag_idx] if 0 <= flag_idx < len(sents) else None
        next_sents = sents[flag_idx + 1 : flag_idx + 3] if flag_idx >= 0 else []

        # Compact blind context: s1..flag_idx+2 (capped at first 10 + last 40 earlier sents)
        blind_earlier = [
            {"id": s["id"], "line": s["line"], "text": s["text"]} for s in sents[: max(flag_idx, 0)]
        ]
        if len(blind_earlier) > 50:
            blind_earlier = [
                *blind_earlier[:10],
                {"id": "...", "line": -1, "text": "..."},
                *blind_earlier[-40:],
            ]

        tr = {
            "row_id": row["row_id"],
            "corpus": corpus,
            "doc_or_case": row.get("case_id") or row.get("doc_id"),
            "persona": pid,
            "line": row["line"],
            "flag_sentence_id": flag_sid,
            "flag_sentence_text": flag_sent["text"] if flag_sent else "",
            "quote": row["quote"],
            "still_active_on_main": still_active,
            "protected_table_entry": bool(flag_sent["protected_table_entry"])
            if flag_sent
            else False,
            "prior_390_class": row.get("final_class") or row.get("agreed_class"),
            "prior_390_utility": row.get("agreed_utility"),
            "prior_390_intro_lines": [row.get("pro_intro_line"), row.get("flash_intro_line")],
            "taught_so_far_at_flag": flag_st.get("taught_so_far_before")
            or flag_st.get("taught_so_far_after", []),
            "explicit_unknown_at_flag": flag_st.get("explicit_unknown", []),
            "explicit_heard_of_only_at_flag": flag_st.get("explicit_heard_of_only", []),
            "explicit_known_at_flag": flag_st.get("explicit_known", []),
            "n_earlier_sentences": len(earlier),
            "n_earlier_stage2_called": sum(1 for e in earlier if e["stage2_called"]),
            "earlier_sentences": earlier,
            "next_sentences": [
                {"id": s["id"], "line": s["line"], "text": s["text"]} for s in next_sents
            ],
        }
        bp = {
            "row_id": row["row_id"],
            "corpus": corpus,
            "quote": row["quote"],
            "persona": persona_meta,
            "flag_sentence": {
                "id": flag_sid,
                "line": row["line"],
                "text": flag_sent["text"] if flag_sent else "",
            },
            "earlier_sentences": blind_earlier,
            "next_sentences": [
                {"id": s["id"], "line": s["line"], "text": s["text"]} for s in next_sents
            ],
        }
        return tr, bp

    for r in comb["golden_rows"]:
        g = golden_traces[r["case_id"]]
        pm = next(p for p in g["case"]["personas"] if p["id"] == r["persona"])
        tr, bp = _build_row(
            "golden",
            r,
            g["trace"],
            r["persona"],
            {
                "id": pm["id"],
                "stereotype": pm["stereotype"],
                "goal": pm["goal"],
                "overlay": pm.get("overlay", {}),
            },
        )
        trace_rows["golden"].append(tr)
        blind_pack["golden"].append(bp)

    for r in comb["d9_rows"]:
        d = d9_traces[r["doc_id"]]
        p = d["cfg"].require_personas().personas[0]
        tr, bp = _build_row(
            "d9",
            r,
            d["trace"],
            p.id,
            {
                "id": p.id,
                "stereotype": p.stereotype,
                "goal": p.goal,
                "overlay": dict(p.overlay),
            },
        )
        trace_rows["d9"].append(tr)
        blind_pack["d9"].append(bp)

    (HERE / "step0-trace.json").write_text(
        json.dumps(trace_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (HERE / "step0-blind-pack.json").write_text(
        json.dumps(blind_pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Print summary of active vs #395-eliminated and Stage 2 coverage
    g_active = sum(1 for r in trace_rows["golden"] if r["still_active_on_main"])
    d_active = sum(1 for r in trace_rows["d9"] if r["still_active_on_main"])
    n_d9 = len(trace_rows["d9"])
    print(f"Golden rows traced: {len(trace_rows['golden'])} (active on main: {g_active})")
    print(f"D9 rows traced:     {n_d9} (active on main: {d_active}, eliminated: {n_d9 - d_active})")
    for r in trace_rows["d9"]:
        if not r["still_active_on_main"]:
            rid, doc, ln, q, tbl = (
                r["row_id"],
                r["doc_or_case"],
                r["line"],
                r["quote"],
                r["protected_table_entry"],
            )
            print(f"  [eliminated by #395] {rid} {doc} L{ln} quote={q!r} table={tbl}")


if __name__ == "__main__":
    main()
