# Stage 2 One Call Per Passing Rule (#409 — Negative Result, Reverted)

> **Status**: AI-adjudicated (`24/24` = `100%` blind agreement between `pro` and `flash`, SHA-256 locked before live calls), pending human validation. Live spend: **`$0.4219`** (within `$1.50` budget). Experimental flag reverted cleanly from `src/`; zero changes to `decide-v7` or `qa/baseline/quality.json`.

## Verdict: **Negative result — REVERTED**

Splitting Stage 2 into one isolated call per Stage 1-passing rule (`[rule, "none"]`) **degraded every primary metric** relative to `decide-v7`: positive recall dropped (`100.0% → 85.2%`), control silence fell (`76.2% → 52.4%` verbatim / `66.7%` with `LOD003` D14 definition), helpful share fell (`84.6% → 62.0% / 67.7%`), cost rose `+26–30%`, `LOD003` FPs did not decrease (`3.67 → 4.33 / 4.00`), and same-sentence co-occurring recovery was `0/2` across all runs.

---

## Step 1: Offline Multi-Rule Frequency & Cost Estimate (`$0`, `#381` Recordings)

| Suite | Docs | Stage 1 cells | Stage 2 calls | Multi-rule (`≥2`) cells | Per-rule S2 calls (multiplier) | Est. extra USD/doc | Lost expected on multi-rule | Directly masked by another rule |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Golden** | 30 | 432 | 185 | `75` (`40.5%` of S2 / `17.4%` of S1) | `290` (`1.57×`, `+3.5`/doc) | `+$0.0026` | `1` (`en-02-missing-bridge` s3 novice) | `1` |
| **D9** | 12 | 1,056 | 451 | `117` (`25.9%` of S2 / `11.1%` of S1) | `609` (`1.35×`, `+13.2`/doc) | `+$0.0099` | `5` (2 masked + 3 S2=`none`) | `2` (`airlint-reviewer-en-astra` s71, `tutorial-event-loop-en-terra` s9) |

Top multi-rule Stage 1 combinations on D9: `(LOD003, MIS001)` = 41, `(LOD003, REF001)` = 21, `(LOD002, LOD003, MIS001, REF001)` = 9, `(LOD002, LOD003)` = 7. Full output: [`step1-offline.json`](step1-offline.json).

---

## Step 3: Sealed 5-Arm Benchmark (`24` Fresh EN/RU Cases, `8` Topics, `k = 3` CLI)

Panel built from real failure relations (`#390`/`#397` `not_a_term` & `same_sentence` glosses, `#395` `table_row`, `#401`/D9 co-occurring `REF001+LOD003`, `MIS001+LOD003`, `LOD002+LOD003`, `#376`/`#392` literal `LOD002`/`LOD003` positives, and 8 expert silence controls).

| Arm | Positive recall (mean ± SD) | Control silence (mean ± SD) | Expert silence | Helpful share | Same-sent 2nd recovered | Cost / pass | Mean latency / case |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`decide_v7` (baseline)** | **`100.0% ± 0.0%`** | **`76.2% ± 8.2%`** | **`100.0%`** | **`84.6% ± 4.7%`** | `0 / 2` | **`$0.0149`** | `4.53s` |
| `per_rule_verbatim` | `85.2% ± 17.0%` | `52.4% ± 8.2%` | `100.0%` | `62.0% ± 10.4%` | `0 / 2` | `$0.0187` (`+26%`) | `4.33s` |
| `per_rule_lod003_def` | `85.2% ± 6.4%` | `66.7% ± 8.3%` | `100.0%` | `67.7% ± 4.6%` | `0 / 2` | `$0.0194` (`+30%`) | `4.47s` |
| `standalone_astra` (`low`, `k=1`) | `77.8%` | `14.3%` | `50.0%` | `36.8%` | — | `$0.2593` (`17.4×`) | `5.15s` |
| `standalone_luna` (`low`, `k=1`) | `100.0%` | `0.0%` | `12.5%` | `39.1%` | — | `$0.0039` | `2.40s` |

### Per-Rule Breakdown (Mean over `k = 3` passes)

| Rule (`expected` count) | `decide_v7` hits / FP | `per_rule_verbatim` hits / FP | `per_rule_lod003_def` hits / FP |
|---|---:|---:|---:|
| **`LOD002`** (`3`) | **`3.00` / `0.00`** | `2.33` / `2.00` | `2.67` / `1.67` |
| **`LOD003`** (`6`) | **`4.67` / `3.67`** | `4.33` / `4.33` | `3.67` / `4.00` |
| **`MIS001`** (`1`) | **`1.00` / `0.00`** | `0.33` / `0.00` | `0.67` / `0.00` |
| **`REF001`** (`2`) | `1.33` / **`0.00`** | **`1.67`** / `1.00` | **`1.67`** / `1.00` |

## Why Per-Rule Stage 2 Failed

1. **Loss of cross-rule mutual exclusion created "shoehorning" FPs.** In `decide_v7`, seeing all enabled rules together allows Stage 2 to assign a sentence to its best-fitting category (`0.00` FP on `LOD002`, `REF001`, `MIS001`). Asking `[LOD002, "none"]` or `[REF001, "none"]` in isolation pushed `gpt-6-luna` to force borderline or `LOD003`-type sentences into `LOD002` (`0.00 → 2.00` FP) and `REF001` (`0.00 → 1.00` FP).
2. **Isolating `LOD003` with D14 definition text still did not reduce `LOD003` FPs (`3.67 → 4.00`)**, while lowering `LOD003` recall (`4.67 → 3.67`). Combined with `#394` (shared Stage 2 prompt), `#404` (Stage 3 predicates), and `#410` (argument-free Stage 3), this confirms `LOD003` precision is a `gpt-6-luna` model-capacity ceiling on distinguishing subtle inline glosses/ordinary phrases from bare domain terms, not a prompt-interference artifact alone.
3. **Recall regressed on 3 of 4 rules** (`LOD002`, `LOD003`, `MIS001`), failing the `#409` acceptance bar ("No rule loses recall versus `decide-v7`"). Golden/D9 re-recording was therefore skipped (saving `~$0.60`), and the prototype flag was reverted cleanly from `src/`.

## Artifacts & Verification

- Panel & blind keys (`24/24` agreement): [`panel.json`](panel.json), [`panel-key.json`](panel-key.json), [`key-adjudication-pro.json`](key-adjudication-pro.json), [`key-adjudication-flash.json`](key-adjudication-flash.json), [`key-adjudicator-prompt.md`](key-adjudicator-prompt.md)
- Checksums: `(cd docs/research/stage2-per-rule && shasum -a 256 -c pre-run.sha256)`
- Step 1 & Step 3 runners/results: [`step1_offline.py`](step1_offline.py), [`step1-offline.json`](step1-offline.json), [`run_eval.py`](run_eval.py), [`sealed-results.json`](sealed-results.json)
