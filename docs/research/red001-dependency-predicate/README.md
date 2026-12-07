# RED001 `no_later_dependency` + `does_not_qualify_remaining` (#411 — Hard Gate Failed, `RED001` Stays `info`)

> **Status**: AI-adjudicated (`24/24` = `100%` blind agreement between `pro` and `flash`, SHA-256 locked before live calls), pending human validation. Live spend: **`$0.3785`** (within `$1.00` budget). Zero production code or baseline changes; `RED001` remains enabled at `info` per the `#411` Step 3 decision rule.

## Verdict: **Failed `0`-harmful-cuts hard gate — `RED001` stays `info`**

Replacing `deletion_loses_nothing` with `no_later_dependency` + `does_not_qualify_remaining` (with `next_section_lead`, requiring all three predicates `>= 0.50`) reduced total harmful cuts by `40%` (`3.33 → 2.00` per pass) and eliminated `ru-del-grinder` L5 (`3/3 → 0/3`), while lifting positive recall (`3.33/8 → 4.00/8`) and expert silence (`91.7% → 100.0%`). **However, harmful cuts did NOT reach `0`** (`[0, 3, 3]` across `k = 3`, including `2` harmful cuts on the fresh panel and `4` on the `#403` narrow-goal replays). Per `#411` Step 3, `RED001` stays enabled at `info` and the change is not shipped.

---

## 1. Sealed 4-Arm Results (`24` Fresh EN/RU Cases + `4` `#385`/`#403` Harmful Replays, `k = 3` CLI)

| Arm | Positive recall (mean ± SD) | Control silence | Expert silence | Helpful share (`RED001`) | Harmful cuts (fresh panel) | Harmful cuts (`#385`/`#403` replays) | Total harmful / pass | Cost / pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`before` (`decide-v7`, `info`)** | `3.33/8` (`41.7% ± 7.2%`) | `83.3%` | `91.7%` | `88.9%` | `0.67` (`[0, 2, 0]`) | `2.67` (`[3, 2, 3]`) | **`3.33 ± 0.58`** (`[3, 4, 3]`) | `$0.0146` |
| **`after` (`#411` 3-predicate gate)** | `4.00/8` (`50.0% ± 0.0%`) | `87.5%` | `100.0%` | `86.7%` | `0.67` (`[0, 1, 1]`) | `1.33` (`[0, 2, 2]`) | **`2.00 ± 1.73`** (`[0, 3, 3]`) | `$0.0147` |
| `standalone_astra` (`low`, `k=1`) | `8/8` (`100.0%`) | `37.5%` | `0.0%` | `38.1%` | — | — | — | `$0.2624` |
| `standalone_luna` (`low`, `k=1`) | `7/8` (`87.5%`) | `37.5%` | `0.0%` | `33.3%` | — | — | — | `$0.0030` |

## 2. Per-Predicate Calibration Against the Locked Key (`k = 3`)

| Arm | Predicate | Harmful candidates (`n`, mean / median / `p >= 0.50`) | Positive filler candidates (`n`, mean / median / `p >= 0.50`) |
|---|---|---|---|
| `before` | `adds_no_information` | `n=24`: mean `0.426`, med `0.260`, pass **`41.7%`** | `n=10`: mean `0.988`, med `0.990`, pass `100.0%` |
| `before` | `deletion_loses_nothing` | `n=24`: mean `0.889`, med `0.970`, pass **`91.7%`** | `n=10`: mean `0.994`, med `1.000`, pass `100.0%` |
| `after` | `adds_no_information` | `n=22`: mean `0.431`, med `0.300`, pass **`40.9%`** | `n=12`: mean `0.976`, med `0.990`, pass `100.0%` |
| `after` | **`does_not_qualify_remaining`** | `n=22`: mean **`0.563`**, med `0.875`, pass **`54.6%`** | `n=12`: mean `0.998`, med `1.000`, pass `100.0%` |
| `after` | **`no_later_dependency`** | `n=22`: mean **`0.937`**, med **`1.000`**, pass **`95.5%`** | `n=12`: mean `0.992`, med `0.990`, pass `100.0%` |

## 3. Failure Analysis — Why Harmful Cuts Persisted

Remaining harmful cuts in `after_passes`:
- `ru-dep-tax-deduction__v2__target` L7 (*«Подать декларацию можно через личный кабинет налогоплательщика в течение трёх лет.»*) — passes 2 & 3;
- `reg403__en-del-extinguisher__v1__target` L7 (*"Mount the cylinder near the exit door at waist height."*) — passes 2 & 3;
- `reg403__ru-del-luggage__v1__target` L5 (*«Крупные чемоданы убирайте в нижний багажный рундук...»*) & L7 (*«01.02.2026).»*) — passes 2 & 3.
- (`reg385__ru-cal-lookup` had `0/3` harmful cuts in both arms; `reg403__ru-del-grinder` L5 dropped `3/3 → 0/3`.)

Two structural causes explain the failure:
1. **Standalone concrete instructions are neither later-referenced nor claim-qualifiers.** Lines like *"Mount the cylinder near the exit door"* or *"File within 3 years"* genuinely have `no_later_dependency = 1.00` (nothing later depends on them) and `does_not_qualify_remaining = 0.88–1.00` (they are independent concrete facts, not hedges on another claim).
2. **Stage 2's narrow-goal deletion argument still persuades `adds_no_information`.** As `#410` proved right before this run, keeping Stage 2's `reason` and `edit` in `s3_input["candidate_finding"]` inflates `adds_no_information` on concrete facts (`mean 0.431`, `40.9%` pass here vs `mean 0.040`, `0.0%` pass when Stage 2's argument is hidden in `#410`).

**PM Decision**: Per `#411` Step 3, keep `RED001` enabled at `info`, do NOT ship the partial Stage 3 replacement, and do NOT disable `RED001`. Future `RED001` work should move out of Stage 3 Decisions API into a comparative whole-passage verifier (cf. `#401` plain `gpt-6-luna` comparative check: `90.0%` recall, `0.947` F1) or argument-free `adds_no_information` (`#410`).

## Artifacts & Verification

- Panel & blind keys (`24/24` agreement): [`panel.json`](panel.json), [`panel-key.json`](panel-key.json), [`key-adjudication-pro.json`](key-adjudication-pro.json), [`key-adjudication-flash.json`](key-adjudication-flash.json), [`key-adjudicator-prompt.md`](key-adjudicator-prompt.md)
- Checksums: `(cd docs/research/red001-dependency-predicate && shasum -a 256 -c pre-run.sha256)`
- Runner & results: [`run_eval.py`](run_eval.py), [`sealed-results.json`](sealed-results.json)
