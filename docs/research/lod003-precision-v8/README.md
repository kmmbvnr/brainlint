# #394 & #395 Study: `LOD003` Precision — Shipping `table_row` (#395) and Closing `not_a_term` Prompt Bloat (#394)

**Issues**: [#394](https://github.com/kmmbvnr/brainlint/issues/394) (`not_a_term` — closed without prompt change) · [#395](https://github.com/kmmbvnr/brainlint/issues/395) (structural `table_row` context — **shipped**) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Live spend**: `$0.5142` (Phase A 4-arm sealed panel) + `$0.5459` (Phase B `decide-v8` diagnostic) + `$0.3349` (pure `table_row` D9 archive re-record).

## 1. Phase A — Pre-locked 4-Arm Sealed Panel (`$0.5142`, Blind Key 30/30)

10 distinct non-mirrored EN/RU topics (`30` fresh cases + `8` `#376` positives = `38` cases, independent blind-authored key with 30/30 agreement on shuffled `v1`/`v2` variants):

| Arm | `not_a_term` silence (`/4`) | `structural_gloss` silence (`/6`) | Bare `LOD003` recall (`/10`) | `#376` pos recall (`/8`) | Expert silence (`/10`) | Helpful share | Cost/pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE (`decide-v7`, `k=3`)** | `2.67 ± 0.58` | `5.00 ± 0.00` | `10.00 ± 0.00` | `7.33 ± 1.15` | `9.00 ± 1.00` | `75.3% ± 2.8%` | `$0.0247` |
| **Candidate `decide-v8` (`table_row` + `not_a_term` prompt, `k=3`)** | `3.33 ± 1.15` | `5.33 ± 0.58` | `10.00 ± 0.00` | `6.33 ± 0.58` | `9.00 ± 0.00` | `83.1% ± 2.7%` | `$0.0215` |
| Standalone `gpt-6-astra` (low, `k=1`) | `0 / 4` | `3 / 6` | `10 / 10` | `8 / 8` | `6 / 10` | `62.1%` | `$0.3707` |
| Standalone `gpt-6-luna` (low, `k=1`) | `1 / 4` | `2 / 6` | `10 / 10` | `8 / 8` | `2 / 10` | `54.6%` | `$0.0050` |

- On `ru-str-table__v1__novice`, adding horizontal `table_row` context cut bare table-key `LOD003` FPs (`STD`/`AGM`/`RECOND`) from **`5 → 0`** across 3 passes (100% eliminated).
- On `#376` positives, `LOD003` recall stayed 100% (`3/3` across all 3 `LOD003` cases), but non-`LOD003` recall dipped (`ru-battery-cold` `LOD002` `2/3 → 0/3`, `ru-cast-iron-soap` `MIS001` `2/3 → 1/3`).

## 2. Phase B — `#381` Offline Quality Gate Caught Collateral Recall Damage from `not_a_term` Prompt Bloat

Checking the full `decide-v8` candidate on all 30 goldens and 12 D9 docs exposed why the `not_a_term` `STAGE2_SYSTEM` prompt expansion must NOT ship:
- **Good**: D9 table-entry `LOD003` warnings fell `30 → 10` (`-67%`), total D9 warnings fell `139 → 86`.
- **Unacceptable collateral damage from `STAGE2_SYSTEM` prompt bloat**:
  - Golden `MIS001` dropped **`4/4 → 2/4`** (`en-06-misconception` switched from `MIS001` to `LOD003`).
  - Golden `LOD003` FP stayed **`17 → 17`** (zero improvement on goldens despite prompt expansion!).
  - D9 `exact` dropped **`15/32 → 12/32`** and `docs_hit` dropped **`9/12 → 6/12`**.

## 3. Surgical Split & Shipped Outcome

Reverting the `STAGE2_SYSTEM` / `STAGE3_PREDICATES` prompt bloat back to `decide-v7` and keeping **ONLY** the structural horizontal `table_row` context (`src/brainlint/backends.py`, `src/brainlint/pipeline.py`, `src/brainlint/reader_decider.py`, active only when `sentence.protected_table_entry` is True and `"|" in row`):

| Metric | Before (`decide-v7`) | **Shipped (`decide-v7` + `table_row`)** | Delta |
|---|---:|---:|---:|
| **30 Goldens (all 11 rules + `ok`)** | `LOD003 4/0/17`, `MIS001 4/0/4`, `ok 283/19` | **100% identical** | **`0` regressions** |
| **12 D9 Exact rule + line** | `15 / 32` | **`15 / 32`** | `0` loss |
| **12 D9 Evidence overlaps** | `15 / 34` | **`16 / 34`** | **`+1` overlap** |
| **12 D9 Docs hit** | `9 / 12` | **`9 / 12`** | `0` loss |
| **12 D9 Total warnings** | `139` | **`125`** | **`-14` warnings (-10.1% pure table noise)** |

### Decisions Recorded
- **#395 — SHIPPED**: Horizontal `table_row` context on `protected_table_entry` Markdown table cells eliminates isolated table-key `LOD003` FPs (`5 → 0` on sealed table control, `-14` D9 warnings, `+1` D9 overlap) with zero regressions on prose, goldens, or `#376`.
- **#394 — CLOSED (Negative Result)**: Adding `not_a_term` prohibition rules to `STAGE2_SYSTEM` did not reduce golden `LOD003` FPs (`17 → 17`) while causing unacceptable collateral recall drops on `MIS001` (`4 → 2`), `#376` (`7.33 → 6.33`), and D9 (`exact 15 → 12`, `docs_hit 9 → 6`). Reverted.
