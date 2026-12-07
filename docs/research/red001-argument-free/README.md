# RED001 Argument-Free `adds_no_information` (#425 — Shipped; `0` Harmful Cuts, `RED001` Stays `info`)

> **Status: AI-adjudicated (`24/24` = `100%` blind agreement between `pro` and `flash`, SHA-256 locked in `pre-run.sha256`), pending human validation.** Live spend: **`$0.4003`** sealed benchmark + **`~$0.002`** `k=2` golden diff (well within `$1.00` budget).

## Summary & PM Decision

Hiding Stage 2's `reason` and `edit` from `STAGE3_RED001_PREDICATES["adds_no_information"]` ONLY (`candidate_finding = {"rule": "RED001", "quote": signal.quote}`, Variant B from `#410`, leaving `deletion_loses_nothing` and all other rules unchanged):

- **Achieved `0` harmful `RED001` cuts across ALL 93 runs** (`0, 0, 0` across `k = 3` passes on all 24 fresh panel cases + all 7 `#385`/`#403`/`#411` harmful regression replays — down from `4.00 ± 1.00` harmful cuts/pass in `decide-v7`!).
- **Lifted `RED001` helpful share to `100.0% ± 0.0%`** (`[1.0, 1.0, 1.0]`, up from `82.1%`) while holding **`100.0%` expert silence**.
- **Shipped Arm 1 (`arm1_argfree_legacy`)** in `src/brainlint/reader_decider.py` (simpler than Arm 2 with zero new predicates, since `no_later_dependency` in Arm 2 still scored `0.991` / `100%` pass on harmful candidates — confirming 100% of the safety gain comes from hiding Stage 2's argument from `adds_no_information`).
- **PM Severity Decision**: Because sealed positive recall dipped slightly below `decide-v7` (`4.67/8 = 58.3%` on Arm 1 and `5.00/8 = 62.5%` on Arm 2 vs `6.00/8 = 75.0%` before; golden `RED001` hits `6/18 → 5/18` across `k = 2`), **`RED001` stays enabled at `info`** per `#425`'s decision rule (not raised to `warning`, not disabled).

---

## 1. Sealed 5-Arm Results (`24` Fresh EN/RU Cases + `7` `#385`/`#403`/`#411` Harmful Replays, `k = 3` CLI)

| Arm | Positive recall (`k=3`) | Control silence | Expert silence | Helpful share (`RED001`) | Harmful cuts (fresh panel) | Harmful cuts (`#385`/`#403`/`#411` replays) | Total harmful / pass | Cost / pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`before` (`decide-v7`, `info`)** | `6.00/8` (`75.0% ± 0.0%`) | `79.2%` | `100.0%` | `82.1%` | `1.33` (`[1, 1, 2]`) | `2.67` (`[4, 2, 2]`) | **`4.00 ± 1.00`** (`[5, 3, 4]`) | `$0.0138` |
| **`arm1_argfree_legacy` (SHIPPED)** | `4.67/8` (`58.3% ± 7.2%`) | `87.5%` | **`100.0%`** | **`100.0%`** | **`0`** (`[0, 0, 0]`) | **`0`** (`[0, 0, 0]`) | **`0.00 ± 0.00`** (`[0, 0, 0]`) | `$0.0140` |
| **`arm2_argfree_411`** | `5.00/8` (`62.5% ± 0.0%`) | **`100.0%`** | `91.7%` | **`100.0%`** | **`0`** (`[0, 0, 0]`) | **`0`** (`[0, 0, 0]`) | **`0.00 ± 0.00`** (`[0, 0, 0]`) | `$0.0140` |
| `standalone_astra` (`low`, `k=1`) | `8/8` (`100.0%`) | `87.5%` | `25.0%` | `53.3%` | — | — | — | `$0.2158` |
| `standalone_luna` (`low`, `k=1`) | `7/8` (`87.5%`) | `75.0%` | `12.5%` | `41.2%` | — | — | — | `$0.0025` |

## 2. Per-Predicate Calibration Against the Locked Key (`k = 3`)

| Arm | Predicate | Harmful candidates (`n`, mean / median / range / `p >= 0.50`) | Positive filler candidates (`n`, mean / median / range / `p >= 0.50`) |
|---|---|---|---|
| `before` | `adds_no_information` (with arg) | `n=21`: mean `0.541`, med `0.640`, `0.02..0.96`, pass **`57.1%`** | `n=21`: mean `0.991`, med `0.990`, `0.95..1.00`, pass `100.0%` |
| `before` | `deletion_loses_nothing` | `n=21`: mean `0.834`, med `0.970`, `0.00..1.00`, pass **`85.7%`** | `n=21`: mean `1.000`, med `1.000`, `0.99..1.00`, pass `100.0%` |
| **`arm1`** | **`adds_no_information` (arg-free)** | `n=21`: mean **`0.084`**, med **`0.010`**, `0.00..0.40`, pass **`0.0%`** | `n=20`: mean **`0.771`**, med **`0.940`**, `0.30..0.98`, pass **`85.0%`** |
| `arm1` | `deletion_loses_nothing` | `n=21`: mean `0.915`, med `0.980`, `0.01..1.00`, pass `95.2%` | `n=20`: mean `0.999`, med `1.000`, `0.99..1.00`, pass `100.0%` |
| **`arm2`** | **`adds_no_information` (arg-free)** | `n=13`: mean **`0.084`**, med **`0.030`**, `0.00..0.40`, pass **`0.0%`** | `n=21`: mean **`0.781`**, med **`0.940`**, `0.30..0.98`, pass **`85.7%`** |
| `arm2` | `does_not_qualify_remaining` | `n=13`: mean `0.606`, med `0.970`, `0.00..1.00`, pass `61.5%` | `n=21`: mean `0.997`, med `1.000`, `0.98..1.00`, pass `100.0%` |
| `arm2` | `no_later_dependency` | `n=13`: mean `0.991`, med `0.990`, `0.97..1.00`, pass **`100.0%`** | `n=21`: mean `0.992`, med `1.000`, `0.96..1.00`, pass `100.0%` |

## 3. Offline Golden & D9 Diff (`k = 2`, Separate Recording Commit)

- **Goldens (`k = 2` live patch of all `11` `RED001` Stage 3 entries, 100% identical across both runs)**:
  - `RED001`: `6` hits / `12` misses / `2` FP → **`5` hits / `13` misses / `2` FP** (`-1` hit, `0` new FPs).
  - `ok`: `283 / 19` → **`283 / 19`** (unchanged).
  - All other rules: unchanged (`0` diffs).
- **D9 (12 documents)**: `0` `RED001` candidates in `#381` recordings → `15/32` exact, `16/34` overlaps, `9/12` docs, `125` warnings (100% unchanged).
- **Smoke fixture (`ru_ref001_and_red001.json`)**: `adds_no_information = 0.95` → passes cleanly (`4/4` smoke checks green).

## Artifacts & Verification

- Panel & blind keys (`24/24` agreement): [`panel.json`](panel.json), [`panel-key.json`](panel-key.json), [`key-adjudication-pro.json`](key-adjudication-pro.json), [`key-adjudication-flash.json`](key-adjudication-flash.json), [`key-adjudicator-prompt.md`](key-adjudicator-prompt.md)
- Checksums: `(cd docs/research/red001-argument-free && shasum -a 256 -c pre-run.sha256)`
- Runner & results: [`run_eval.py`](run_eval.py), [`sealed-results.json`](sealed-results.json)
