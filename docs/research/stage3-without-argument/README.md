# Stage 3 Without Stage 2's Argument (#410 Step 1 — NO-GO)

> **Status**: AI-adjudicated / existing keys only (Step 1 replay, zero production code changes). Live spend: **`$0.2630`** (`1,984` Decisions API calls, `0` errors, `97.5s`, well within the `$0.50` budget).

## Verdict: **NO-GO** for Step 2

Pre-written `#410` criterion: Variant B (`rule + quote` only, dropping Stage 2's `reason` and `edit`) must lower the pass rate on harmful or genuine-FP candidates by **`>= 30%` relative** while retaining **`>= 90%` of positives**.

| Cohort | Items (`n`) | Variant A (today: `rule+quote+reason+edit`) | Variant B (no argument: `rule+quote`) | Variant C (blind: `rule` only) | B vs A rel Δ |
|---|---:|---:|---:|---:|---:|
| **Harmful `RED001`** (`#403`, `#398`, `#385`) | 6 | `50.0%` | **`0.0%`** | `0.0%` | **`-100.0%`** |
| **Agreed genuine `LOD003` FPs** (all) | 42 | `88.1%` | **`40.5%`** | `23.8%` | **`-54.1%`** |
| — D9 `#390` agreed unnecessary/harmful | 13 | `92.3%` | `38.5%` | `15.4%` | `-58.3%` |
| — Golden `#390` agreed `not_a_term`/`introduced_in_context` | 14 | `100.0%` | `50.0%` | `50.0%` | `-50.0%` |
| **All genuine positives** | **79** | **`92.4%`** | **`58.2%`** | `54.4%` | **`-37.0%` (`63.0%` retention — FAILS `>= 90%`)** |
| — `RED001` positives | 20 | `95.0%` | `60.0%` | `60.0%` | `-36.8%` (`63.2%` retention) |
| — `LOD003` positives | 46 | `91.3%` | `56.5%` | `43.5%` | `-38.1%` (`61.9%` retention) |
| — Other positives (`LOD002`/`MIS001`/`REF001`) | 13 | `92.3%` | `61.5%` | `84.6%` | `-33.3%` (`66.7%` retention) |
| All D9 Stage 3 candidates | 180 | `69.4%` | `28.3%` | `20.6%` | `-59.2%` |
| All Golden Stage 3 candidates | 95 | `64.2%` | `51.6%` | `46.3%` | `-19.7%` |

## Per-Predicate Probability Distributions (`k = 2`)

| Predicate | Cohort | Variant A mean (med / p10–p90 / pass) | Variant B mean (med / p10–p90 / pass) | Variant C mean (med / p10–p90 / pass) |
|---|---|---|---|---|
| `adds_no_information` | `harmful_red001` | `0.425` (`0.505` / `0.01–0.58` / `50.0%`) | **`0.040`** (`0.030` / `0.00–0.07` / **`0.0%`**) | `0.077` (`0.025` / `0.00–0.09` / `0.0%`) |
| `adds_no_information` | `all_positives` | `0.915` (`0.965` / `0.82–0.99` / `95.0%`) | `0.631` (`0.860` / `0.01–0.98` / `65.0%`) | `0.520` (`0.600` / `0.00–0.95` / `60.0%`) |
| `deletion_loses_nothing` | `harmful_red001` | `0.807` (`0.960` / `0.10–1.00` / `83.3%`) | `0.533` (`0.550` / `0.00–0.97` / `50.0%`) | `0.630` (`0.830` / `0.01–1.00` / `66.7%`) |
| `deletion_loses_nothing` | `all_positives` | `0.957` (`0.985` / `0.93–1.00` / `95.0%`) | `0.717` (`0.950` / `0.01–0.99` / `75.0%`) | `0.768` (`0.950` / `0.04–0.99` / `80.0%`) |
| `genuine_blocker` | `genuine_fp_lod003` | `0.573` (`0.540` / `0.28–0.89` / `88.1%`) | `0.406` (`0.360` / `0.07–0.86` / `61.9%`) | `0.373` (`0.230` / `0.07–0.71` / `45.5%`) |
| `genuine_blocker` | `all_positives` | `0.700` (`0.750` / `0.33–0.96` / `96.6%`) | `0.560` (`0.560` / `0.21–0.91` / `76.3%`) | `0.516` (`0.550` / `0.10–0.91` / `63.6%`) |
| `not_already_covered` | `genuine_fp_lod003` | `0.918` (`0.955` / `0.75–0.99` / `100.0%`) | **`0.717`** (`0.870` / `0.27–0.99` / **`76.2%`**) | `0.858` (`0.910` / `0.58–1.00` / `92.9%`) |
| `not_already_covered` | `all_positives` | `0.907` (`0.980` / `0.64–1.00` / `96.4%`) | **`0.639`** (`0.650` / `0.21–0.99` / **`65.4%`**) | `0.793` (`0.890` / `0.46–0.99` / `85.5%`) |
| `not_resolved_immediately` | `genuine_fp_lod003` | `0.948` (`0.990` / `0.84–1.00` / `100.0%`) | `0.726` (`0.845` / `0.14–0.99` / `76.5%`) | `0.627` (`0.735` / `0.06–0.98` / `67.6%`) |
| `not_resolved_immediately` | `all_positives` | `0.976` (`1.000` / `0.95–1.00` / `98.2%`) | `0.869` (`0.950` / `0.62–1.00` / `96.3%`) | `0.799` (`0.890` / `0.54–1.00` / `90.7%`) |
| `not_already_addressed` | `all_positives` | `0.970` (`0.970` / `0.95–0.99` / `100.0%`) | `0.958` (`0.955` / `0.93–0.99` / `100.0%`) | `0.835` (`0.855` / `0.64–0.99` / `100.0%`) |
| `edit_logically_sound` | `all_positives` | `0.940` (`0.965` / `0.82–0.97` / `100.0%`) | `0.917` (`0.950` / `0.72–0.96` / `100.0%`) | — |

## Key Findings

1. **Stage 2's argument genuinely causes persuasion bias on `RED001` (`adds_no_information`).**
   Hiding `reason` and `edit` collapsed `adds_no_information` on harmful concrete-fact cuts from mean **`0.425` (`50%` pass) → `0.040` (`0%` pass)** — a `10×` drop. On `RED001` positives, mean fell less sharply (`0.915 → 0.631`), preserving separation (`0.631` vs `0.040`), though `35%` of filler positives dropped below the fixed `0.50` threshold.
2. **`deletion_loses_nothing` stays uninformative even without Stage 2's argument.**
   On `harmful_red001`, `deletion_loses_nothing` still averaged `0.533` (`50%` pass, `p90 = 0.97`) in Variant B and `0.630` (`66.7%` pass) in Variant C (blind). This confirms the `#403` finding that the predicate itself — not only Stage 2 persuasion — is broken.
3. **For `LOD003`, hiding Stage 2's argument does NOT separate FPs from positives.**
   In Variant B, `not_already_covered` actually scored agreed genuine `LOD003` FPs **higher** than genuine positives (`0.717` / `76.2%` pass vs `0.639` / `65.4%` pass), and `genuine_blocker` shifted both cohorts downward by nearly the same amount (`-0.167` vs `-0.140`). Dropping `reason`/`edit` acts primarily as a blanket conservatism shift (`all_positives` retention `63.0%`), failing the `>= 90%` gate.

## Artifacts & Reproduction

- Script: [`run_eval.py`](run_eval.py)
- Raw results (325 items × 3 variants × `k = 2`): [`step1-results.json`](step1-results.json)
- Dry-run check (offline): `.venv/bin/python docs/research/stage3-without-argument/run_eval.py --dry-run`
