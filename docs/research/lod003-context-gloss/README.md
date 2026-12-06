# #383 Study: Blind Re-adjudication of `#376` Novice Controls and Stage 3 `glossed_in_context` Evaluation

**Issue**: [#383](https://github.com/kmmbvnr/brainlint/issues/383) · **Total live spend**: **`$0.7342`** (within the `$1.00` cap) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Production outcome**: **Candidate rejected and reverted (`decide-v6` kept intact; zero recall regression).**

---

## 1. Step 1 — Independent Blind Re-adjudication of the `#376` Novice Control Alarms (`$0`)

An independent blind reviewer read ONLY the 6 control texts, novice reader profiles, and 14 emitted diagnostics across the 13 alarmed `(topic, pass)` runs from `docs/research/luna-recall-recovery/sealed-results.json` (zero access to `panel-key.json` or `#383`). Full record: [`step1-blind-adjudication.json`](step1-blind-adjudication.json).

| Topic (`#376` novice control) | Lang | Alarms (`k=3`) | `blocks_the_step` (key defect) | `described_enough_in_context` (genuine FP) | `helpful_non_blocking` |
|---|---|---:|---:|---:|---:|
| `en-bicycle-preload` | en | 1 | 1 | 0 | 0 |
| `ru-postgres-vacuum` | ru | 4 (3 runs) | 3 (2 runs) | 0 | 1 |
| `en-sourdough-hydration` | en | 3 | 0 | **3** | 0 |
| `en-heatpump-defrost` | en | 1 | 0 | **1** | 0 |
| `en-dns-ttl` | en | 2 | 0 | 0 | 2 |
| `ru-battery-cold` | ru | 3 | 0 | 0 | 3 |
| **Total** | — | **14 (13 runs)** | **4 (3 runs)** | **4 (4 runs)** | **6 (6 runs)** |

### Old vs Corrected `#376` Novice Control Silence (`k=3`)

| Metric | Pass 1 | Pass 2 | Pass 3 | Mean ± SD |
|---|---:|---:|---:|---:|
| Original `#376` key (`8` controls) | `3/8` | `5/8` | `3/8` | **`3.67 ± 1.15 / 8` (45.8%)** |
| Strict silence on the `6` genuinely clean controls (excluding key defects `bicycle`, `postgres`) | `3/6` | `4/6` | `2/6` | **`3.00 ± 1.00 / 6` (50.0%)** |
| **No-genuine-FP rate on the `6` clean controls** (only `described_enough_in_context` = FP) | `5/6` | `5/6` | `4/6` | **`4.67 ± 0.58 / 6` (77.8%)** |
| **No-genuine-FP rate across all `8` controls** (reclassifying `blocks_the_step` as true hits) | `7/8` | `7/8` | `6/8` | **`6.67 ± 0.58 / 8` (83.3%)** |

Key finding: **100% (`4/4`) of the genuine false positives** (`en-sourdough-hydration` ×3, `en-heatpump-defrost` ×1) were `LOD003` firing on terms already described inline.

---

## 2. Step 2 — Pre-locked 4-Arm Evaluation of Stage 3 `glossed_in_context` (Negative Result)

### Panel & Independent Blind Key
- **8 distinct non-mirrored EN/RU topics** (`4 EN + 4 RU`, zero overlap with any prior study): `en-gloss-backpressure`, `en-gloss-torque-yield`, `en-gloss-ephemeral-port`, `en-gloss-thermal-bridge`, `ru-gloss-hydrohammer`, `ru-gloss-deadlock`, `ru-gloss-cold-joint`, `ru-gloss-impedance`.
- **4 shuffled variants (`v1..v4`) per topic**: `(a)` explicit definition, `(b)` role gloss in context, `(c)` bare level 0–1 blocker, `(d)` partly described, plus **8 expert controls** on `(c)` and **all 8 `#376` positive cases** (`48` total cases per pass).
- **Blind key authorship**: An independent blind reviewer read ONLY `panel.json` (with shuffled `v1..v4` labels, no access to `variant-map.json`) and authored [`panel-key.json`](panel-key.json) with **40/40 (100%) exact agreement** with `variant-map.json`. All files were locked with SHA-256 in [`pre-run.sha256`](pre-run.sha256) prior to live calls.
- **Candidate tested**: Adding a Stage 3 Decisions API predicate `glossed_in_context` for `LOD003` (withdrawing with `withdrawn["LOD003"] = ["glossed_in_context"]` when `p >= 0.50`).

### Whole-Document Results (48 Cases, `k=3` CLI vs Standalone Baselines)

| Arm | `(a)` explicit silence (`/8`) | `(b)` role-gloss silence (`/8`) | `(a)+(b)` silence (`/16`) | `(c)` bare recall (`/8`) | `(d)` partly fired (`/8`) | Expert silence (`/8`) | `#376` pos recall (`/8`) | Helpful share | Harmful edits | Cost (USD) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE (`decide-v6`, `k=3`)** | `3.33 ± 0.58` | `2.00 ± 1.00` | `5.33 ± 1.15` | **`7.33 ± 1.15` (91.7%)** | `7.67 ± 0.58` | **`8.00 ± 0.00`** | **`6.33 ± 1.15`** | `43.1% ± 3.3%` | `0` | `$0.0320 ± $0.0011` | `4.99 ± 0.27` |
| **AFTER (`+glossed_in_context`, `k=3`)** | `5.00 ± 1.73` | `4.00 ± 1.00` | `9.00 ± 1.00` | **`4.00 ± 1.00` (50.0% ❌)** | `6.33 ± 1.53` | **`8.00 ± 0.00`** | `5.67 ± 1.53` | `46.7% ± 3.6%` | `0` | `$0.0342 ± $0.0012` | `4.92 ± 0.17` |
| Standalone `gpt-6-astra` (low, `k=1`) | `1 / 8` | `1 / 8` | `2 / 16` | `8 / 8` | `8 / 8` | `3 / 8` | `8 / 8` | `45.7%` | `0` | `$0.5287` | `5.74` |
| Standalone `gpt-6-luna` (low, `k=1`) | `0 / 8` | `0 / 8` | `0 / 16` | `6 / 8` | `8 / 8` | `1 / 8` | `7 / 8` | `33.3%` | `0` | `$0.0065` | `2.35` |

### Target-Term (L4 `LOD003`) Isolation — Why the Candidate Failed

Separating warnings on the target term (L4) from secondary terms elsewhere in the paragraph exposes the failure starkly:

| Target-term L4 category (`/8`) | BEFORE (`decide-v6`, `k=3`) | AFTER (`+glossed_in_context`, `k=3`) | Delta |
|---|---:|---:|---:|
| `(a)` explicit_def silence | **`7.67 ± 0.58`** (95.8%) | `7.67 ± 0.58` (95.8%) | **`0.00`** |
| `(b)` role_gloss silence | `4.00 ± 1.00` (50.0%) | `5.00 ± 0.00` (62.5%) | **`+1.00`** |
| `(c)` bare_blocker recall | **`7.33 ± 1.15`** (91.7%) | **`4.00 ± 1.00`** (50.0%) | **`-3.33` (-41.7 pp)** |
| `(d)` partly_described fired | `7.33 ± 0.58` | `5.33 ± 2.52` | `-2.00` (SD jumps `0.58 → 2.52`) |
| Expert clean silence | **`8.00 ± 0.00`** (100%) | **`8.00 ± 0.00`** (100%) | `0.00` |

### Root Cause of the Recall Crash
- `glossed_in_context` is an inverted-polarity (`YES = suppress`) predicate sent to the lightweight Decisions API classifier.
- On bare-term imperative sentences (`"Не допускайте образования холодного шва..."`, `"Установите защиту от гидроудара..."`, `"Install a brand-new set of torque-to-yield bolts..."`, `"не берите модели с импедансом 250 Ом"`), the Decisions classifier exhibited **pragmatic-followability / acquiescence bias**: because the sentence gives a concrete action around the bare term, it answered `glossed_in_context >= 0.50` and withdrew genuine level 0–1 `LOD003` blockers (`3/3` passes on `cold-joint` and `hydrohammer`, `2/3` on `torque-yield` and `impedance`).
- Meanwhile, on actual `(b)` role-glossed sentences (`ephemeral ports`, `thermal bridge`, `холодный шов`), Stage 2 still flagged them and Stage 3 often answered `glossed_in_context < 0.50`, yielding only `+1.00/8` net target-term gain on `(b)` at the cost of `-3.33/8` recall on `(c)`.

---

## 3. Decisions Recorded for `#383` (Steps 2 & 3)

1. **Step 2 (`glossed_in_context` Stage 3 predicate) — REJECTED & REVERTED**: Fails `#383`'s explicit non-regression criterion (*"Recall on (c) does not drop compared with decide-v6"*). Reverted from `src/brainlint/reader_decider.py` so shipping `decide-v6` keeps its `91.7%` `(c)` recall and `95.8%` `(a)` explicit-definition silence unchanged. Baseline `#381` Luna golden (`LOD003`: `3` hits / `1` miss / `25` FP) and D9 (`127` warnings) remain unchanged.
2. **Step 3 (dynamic `info`/`warning` severity split on primary persona, touching D17) — DEFERRED**: Because Stage 3 `glossed_in_context` could not cleanly separate `(b)`/`(d)` from `(c)` (and inflated `(d)` variance to SD `2.52`), changing D17 severity semantics on top of an unreliable discriminator would add noise rather than clarity.
3. **Next hypothesis (filed as a separate `status:triage` issue)**: Since `decide-v6` already achieves `7.67/8` target-term silence on `(a)` explicit definitions and the remaining `(b)` role-gloss FPs originate in Stage 2 (`gpt-6-luna`), future work should test teaching **Stage 2** (which has full reasoning capacity) to distinguish inline role-glosses from bare uses and optionally emit a calibrated `blocking` judgment, rather than adding an acquiescence-prone Stage 3 Decisions withdrawal predicate.

*(Note: `run_eval.py` is preserved unmodified under `pre-run.sha256` as the historical benchmark runner that invoked the reverted `enable_context_gloss` prototype.)*
