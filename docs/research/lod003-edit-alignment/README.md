# `LOD003` Edit Alignment Validation (`decide-v6`, #374)

## Problem & Changes

When `LOD003` flagged an undefined term (e.g., `«гармоническое среднее»` beside `F1 = 2·P·R / (P + R)`), `STAGE2_SYSTEM` had no rule-specific edit contract and Stage 3 checked `edit_logically_sound` only for `LOD002`. As a result, `LOD003` edits could route around the quoted term, introduce new undefined jargon, or nudge the author to omit needed domain terms.

General, D27-compliant fixes in `src/brainlint/reader_decider.py` (`decide-v6`):
1. **Explicit `LOD003` edit contract in `STAGE2_SYSTEM`**: Require the edit to explain or gloss the exact quoted term in plain words (without introducing new undefined jargon), keeping the term when needed; recommend removing/replacing only when the reader does not need the term itself, stating why.
2. **Stage 3 `edit_resolves_term` predicate for `LOD003`**: Verifies that the proposed edit directly resolves `quote`. When a valid `LOD003` finding passes `genuine_blocker`, `not_already_covered`, and `not_resolved_immediately` but fails `edit_resolves_term`, `LunaDecider` **preserves the `LOD003` detection** (protecting `LOD003` recall) and replaces the misaligned edit with a targeted plain-language edit referencing `signal.quote`.

## Pre-Locked Panel & Before/After Results

Panel locked prior to live runs ([pre-run.sha256](pre-run.sha256)):
- **Original regression (reported separately)**: `reg_ru_harmonic_mean` (`«гармоническое среднее»` beside `F1 = 2·P·R / (P + R)`).
- **Independent EN/RU panel (10 cases)**: 6 keep-and-define cases with adjacent formulas/symbols (3 EN: Sharpe ratio, reverberation time, exponential backoff; 3 RU: межквартильный размах, число Рейнольдса, чистая приведённая стоимость), 2 remove-or-replace unnecessary-jargon controls (EN: `anionic surfactant`, RU: `анионный тензид`), and 2 inline-defined clean controls (EN + RU).

### Independent Panel Summary (10 cases)

| Metric | BEFORE (`decide-v5`) | AFTER (`decide-v6`) |
|---|---:|---:|
| `LOD003` recall (positives) | 8 / 8 | **8 / 8** |
| Clean control silence | 1 / 2 | **1 / 2** |
| Edit targets quoted term | 8 / 8 | **8 / 8** |
| Keep-and-define keeps term | 6 / 6 *(1 nudged "or omit")* | **6 / 6** *(0 omit nudges)* |
| Remove-or-replace offers plain replacement | 2 / 2 *(RU added jargon "анионными ПАВ")* | **2 / 2** *(both plain language)* |
| **Applying edit clears all `LOD003` on re-lint** | **3 / 8 (37.5%)** | **6 / 8 (75.0%)** |
| Cost (USD, 11 cases) | $0.0073 | **$0.0072** |

### Original Regression (`reg_ru_harmonic_mean`, separate)
- BEFORE (`decide-v5`): `LOD003` on `«гармоническое среднее»`, `targets=True (1.0)`, `keeps=True (1.0)`.
- AFTER (`decide-v6`): `LOD003` on `«гармоническое среднее»`, `targets=True (1.0)`, `keeps=True (1.0)` — edit directly explains `«гармоническое среднее»` (`«то есть способ объединить две метрики, при котором низкое значение одной заметно снижает общий результат»`) instead of explaining `F1`. (After applying only that edit, the subsequent re-lint shifts to the remaining unexplained formula `F1 = 2·P·R / (P + R)`, confirming the original term is resolved.)

### Notes on Remaining Re-Lint Warnings
- In the 2 independent cases where re-lint still emitted `LOD003` (`ind_en_sharpe_ratio`, `ind_ru_reynolds_number`), applying the edit cleanly defined the quoted term (`Sharpe ratio`, `число Рейнольдса`), and the remaining warning shifted to the unglossed symbols in the adjacent formula (`S = (R_p - R_f) / sigma`, `Re = v · D / ν`).
- In `ind_en_clean_control`, `LOD003` fired on the unglossed formula symbols (`S = (R_p - R_f) / sigma`) even though `Sharpe ratio` itself was defined inline.

## Artifacts
- [panel.json](panel.json) · [pre-run.sha256](pre-run.sha256) · [run_eval.py](run_eval.py)
- [results-before.json](results-before.json) · [results-after.json](results-after.json)
