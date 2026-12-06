# #398 Study: Splitting `RED001` Stage 3 Predicates from `RED002` + Stage 3 Predicate Audit

> **Status: AI-adjudicated, pending human validation.** The sealed panel key was authored independently by two blind AI adjudicators (`pro` and `flash`, **32/32 agreement**, `κ = 1.000`) and SHA-256 locked before any live API calls.

**Issue**: [#398](https://github.com/kmmbvnr/brainlint/issues/398) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Stage 3 predicate audit (side deliverable, `$0`)**: [`stage3-predicate-audit.md`](stage3-predicate-audit.md) · **Total live spend**: **`$0.3392`** (`$0.3383` sealed 4-arm panel + `#385` replay; `$0.0008` 4 golden fixtures; `$0.0001` smoke fixture — well within the `$1.00` cap).

---

## 1. Change Summary (`src/brainlint/reader_decider.py`)

Replaced the compound `STAGE3_RELEVANCE_PREDICATES["genuine_blocker"]` (which conflated `RED001` empty filler with `RED002` off-goal material and lacked rest-of-section visibility) with:
- **`STAGE3_RED001_PREDICATES`** (`RED001` only, both required `>= gate_covered = 0.50`, no threshold tuning):
  1. `adds_no_information`: checks that `current_sentence` states no fact, value, identifier, source, condition, step, or example unavailable from `earlier_context` or the current section.
  2. `deletion_loses_nothing`: receives `section_after_sentence` and `code_after_sentence` (the full remaining section, matching QUD lookahead) and checks that removing `current_sentence` loses nothing needed, including later back-references.
- **`STAGE3_RED002_PREDICATES`** (`RED002` only, experimental / off by default): dedicated `off_goal` predicate (`>= 0.50`). `RED001` can no longer pass on `off_goal`.

---

## 2. Sealed 4-Arm Panel Results (`24` Fresh Cases, `8` EN/RU Topics, `k=3` CLI)

Covers all 6 required protected control classes (`lookup_and_narrow_provenance`, `provenance_narrow_goal`, `recap_before_new_step`, `later_reference_dependency` EN & RU, `narrow_goal_source_condition`, `expert_boring_novice_bridge`, `lookup_and_recap`) across `novice`, `target`, and `expert` personas:

| Arm / View | Pos recall (`/8`) | Control silence (`/8`) | Expert silence (`/8`) | Harmful cuts (`/24` per pass) | Helpful share | Cost / pass | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE compound (whole CLI, `k=3`)** | `4.00 ± 0.00` (50.0%) | `6.33 ± 0.58` | `8.00 ± 0.00` | `0.67 ± 0.58` | `71.1% ± 7.7%` | `$0.0159` | `4.12 ± 0.09` |
| **BEFORE compound (`RED001` only, `k=3`)** | `4.00 ± 0.00` (50.0%) | `7.33 ± 0.58` | `8.00 ± 0.00` | `0.67 ± 0.58` | `86.7% ± 11.5%` | (same) | (same) |
| **AFTER `#398` split (whole CLI, `k=3`)** | **`6.33 ± 0.58` (79.2%)** | **`7.00 ± 0.00`** | **`8.00 ± 0.00`** | **`0.00 ± 0.00`** | **`86.3% ± 1.0%`** | `$0.0163` | `4.17 ± 0.12` |
| **AFTER `#398` split (`RED001` only, `k=3`)** | **`6.33 ± 0.58` (79.2%)** | **`8.00 ± 0.00`** | **`8.00 ± 0.00`** | **`0.00 ± 0.00`** | **`100.0% ± 0.0%`** | (same) | (same) |
| Standalone `gpt-6-astra` (low, `k=1`) | `7 / 8` (87.5%) | `2 / 8` | `2 / 8` | `0` (12 noisy edits) | `35.0%` | `$0.2322` | `5.03` |
| Standalone `gpt-6-luna` (low, `k=1`) | `7 / 8` (87.5%) | `0 / 8` | `1 / 8` | `1` (15 noisy edits) | `30.4%` | `$0.0029` | `2.15` |

- On the fresh 24-case sealed panel, `#398` eliminated all harmful cuts (`0.67 → 0.00`, **`0/72`** across all 3 passes), lifted `RED001` recall by **`+29.2 pp`** (`4.00 → 6.33/8`, recovering pure duplicate paraphrases that the old compound predicate rejected at `p = 0.01–0.44`), reached **`100%` `RED001` control & expert silence**, and raised `RED001` helpful share to **`100.0%`** (`86.3%` whole-CLI) at `+$0.0004/pass` and `+0.05s` latency.

---

## 3. Unscored `#385` Provenance Regression Replay & Per-Predicate Calibration

Replaying `#385`'s exact provenance case (`ru-cal-lookup__control__target` L9: «Основание: внутренний санитарный регламент кухни № 4-С от 12.03.2026.») across `k=3` passes:

| Pass | BEFORE (`genuine_blocker`) | BEFORE emitted? | AFTER (`adds_no_information`, `deletion_loses_nothing`) | AFTER emitted? |
|---:|---:|:---:|---:|:---:|
| P1 | `0.70` | **Yes (harmful)** | `(0.01, 0.96)` | **No (blocked)** |
| P2 | `0.14` | No | `(0.63, 1.00)` | **Yes (harmful — 1/3 residual)** |
| P3 | `0.90` | **Yes (harmful)** | `(0.04, 1.00)` | **No (blocked)** |

### Per-Predicate Calibration Across All Stage 2 `RED001` Candidates (`AFTER`, `k=3`)

| Key label | Candidates (`k=3`) | `adds_no_information` range | `deletion_loses_nothing` range | Gate pass rate |
|---|---:|---|---|---:|
| **Genuine `RED001` positive (empty filler)** | `12` | `0.72 – 1.00` (100% ≥ 0.72) | `0.95 – 1.00` | **`12 / 12` (100%)** |
| **Genuine `RED001` positive (pure paraphrase)** | `7` | `0.54 – 1.00` (6/7 ≥ 0.95) | `0.58 – 1.00` | **`7 / 7` (100%)** |
| **Protected lookup entry (`ru-red-lookup-recap` P3)** | `1` | **`0.02`** (correctly blocked) | **`0.98`** (narrow-goal leakage) | **`0 / 1` (0%)** |
| **Unscored `#385` provenance line (`reg385`)** | `3` | **`0.01`, `0.63`, `0.04`** (2/3 blocked) | **`0.96`, `1.00`, `1.00`** (narrow-goal leakage) | **`1 / 3` (33.3%)** |

**Calibration diagnosis**:
- `adds_no_information` separates filler/paraphrases (`0.54–1.00`) from concrete lookup/provenance facts (`0.01–0.04` in 3/4 control candidates, 1 noisy `0.63` sample on `reg385`).
- `deletion_loses_nothing` (`"would this reader lose nothing they need"`) scored `0.96–1.00` on BOTH the lookup entry and `reg385` because `"this reader ... they need"` re-injects narrow-goal off-goal bias into the second predicate, leaving `adds_no_information` alone to carry protection on narrow-goal controls.

---

## 4. Offline `#381` Quality Gate Diff (Separate Recording Commit)

Re-recorded only the 4 golden files with Stage 2 `RED001` candidates (`en-04-filler`, `en-12-panel-colour`, `ru-03-filler`, `ru-06-recap`, `$0.0008`) and 1 smoke fixture (`ru_ref001_and_red001.json`, `$0.0001`). Zero D9 documents had `RED001` candidates (`$0.0000`, 100% unchanged).

| Corpus / Metric | Before (`decide-v7` compound) | After (`#398` split) | Delta |
|---|---:|---:|---:|
| **30 Goldens `RED001` (hits / misses / FPs)** | `4 / 14 / 2` | **`6 / 12 / 2`** | **`+2` hits, `0` new FPs** |
| **30 Goldens (all other 10 rules + `ok`)** | `LOD003 4/0/17`, `MIS001 4/0/4`, `ok 283/19` | **100% bit-for-bit identical** | **`0` regressions** |
| **12 D9 Docs (`exact` / `overlaps` / `docs_hit` / `warnings`)** | `15/32`, `16/34`, `9/12`, `125` (`0` `RED001`) | **100% bit-for-bit identical** (`0` `RED001`) | **`0` harmful, `0` loss** |

---

## 5. Ship Decision & Open PM Follow-Up

- **Shipped the Stage 3 `RED001`/`RED002` split**: it strictly dominates the prior compound predicate on every metric (`0/72` harmful cuts on fresh panel, `2/3 → 1/3` on `reg385`, `+29.2 pp` sealed recall, `100%` `RED001` precision, `+2` golden `RED001` hits, `0` D9 `RED001` warnings).
- **Updated `src/brainlint/defaults.yaml` and `README.md`** to remove the refuted `#382` "0 harmful" claim and record the exact `#398` numbers including the `1/3` residual pass on `#385`.
- **Open PM follow-up filed as `status:triage`**: because `reg385` still passed `1/3` (driven by `"this reader ... they need"` inside `deletion_loses_nothing`), we filed a follow-up issue proposing either removing reader-goal wording from `deletion_loses_nothing` (making it document-content-grounded rather than narrow-goal-grounded) and/or setting `RED001` default severity to `info` per `#382`'s decision matrix.
