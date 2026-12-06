# #387 Study: Stage 2 Inline Role-Gloss Recognition for `LOD003` (`decide-v7`)

**Issue**: [#387](https://github.com/kmmbvnr/brainlint/issues/387) · **Prompt version**: `decide-v6 → decide-v7` · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Total live spend**: **`$1.1116`** (`$0.5465` Phase A sealed validation + `$0.5651` Phase B `#381` archive & fixture re-recording; within the `$1.15` cap).

## 1. Change Summary (D27-Compliant General Reading Relation)

Updated `STAGE2_SYSTEM` in `src/brainlint/reader_decider.py` (`DECISION_PROMPT_VERSION = "decide-v7"`) so Stage 2 (`gpt-6-luna`) respects what earlier sentences or the current sentence already explain — either via an explicit definition **or by stating what the term is, what it does, or how it works concretely enough for this reader to follow the step toward their goal** — while explicitly **not** treating a bare mention inside an instruction or warning as an explanation.

Stage 1 and Stage 3 predicates and D17 severity semantics were left unchanged.

## 2. Phase A — Pre-locked 4-Arm Sealed Panel Results (`$0.5465`)

- **Panel**: 8 genuinely distinct non-mirrored EN/RU topics (`4 EN + 4 RU`, zero overlap with `#383` or any prior study) with 3 shuffled variants (`v1..v3`: explicit definition, inline role/mechanism gloss, bare level 0–1 blocker), plus 8 expert controls on `(c)` and all 8 `#376` positive recall cases (`40` cases total).
- **Blind key authorship**: An independent blind reviewer read ONLY `panel.json` (shuffled `v1..v3`, zero access to `variant-map.json`) and authored [`panel-key.json`](panel-key.json) with **32/32 (100%)** agreement with `variant-map.json`. Locked in [`pre-run.sha256`](pre-run.sha256) before any live call.

| Arm | `(a)` explicit silence (L4 / whole, `/8`) | `(b)` role-gloss silence (L4 / whole, `/8`) | `(a)+(b)` total silence (L4 / whole, `/16`) | `(c)` bare recall (`/8`) | `#376` pos recall (`/8`) | Expert silence (`/8`) | Helpful share | Cost / pass (USD) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE (`decide-v6`, `k=3`)** | `7.67 ± 0.58` / `5.33 ± 0.58` | `5.67 ± 1.15` / `4.67 ± 1.15` | `13.33 ± 1.53` / `10.00 ± 1.00` | `7.33 ± 0.58` (91.7%) | `6.67 ± 1.53` (83.3%) | `8.00 ± 0.00` | `66.5% ± 5.9%` | `$0.0230` | `4.67 ± 0.77` |
| **AFTER (`decide-v7`, `k=3`)** | **`8.00 ± 0.00` / `7.00 ± 1.00`** | **`7.33 ± 0.58` / `7.00 ± 1.00`** | **`15.33 ± 0.58` (95.8%) / `14.00 ± 2.00` (87.5%)** | **`8.00 ± 0.00` (100%)** | **`7.33 ± 0.58` (91.7%)** | **`8.00 ± 0.00`** | **`89.4% ± 10.1%`** | **`$0.0227`** | **`4.19 ± 0.08`** |
| Standalone `gpt-6-astra` (low, `k=1`) | `5` / `1` | `4` / `3` | `9` / `4` | `8 / 8` | `8 / 8` | `4 / 8` | `50.0%` | `$0.4034` | `5.72` |
| Standalone `gpt-6-luna` (low, `k=1`) | `4` / `0` | `2` / `1` | `6` / `1` | `6 / 8` | `6 / 8` | `2 / 8` | `32.4%` | `$0.0062` | `2.60` |

- **Zero recall regression**: `(c)` bare-blocker recall improved to **100% (`8.00 ± 0.00 / 8`, 24/24 across `k=3`)** and `#376` recall rose from `6.67/8 → 7.33/8` while SD dropped 3× (`1.53 → 0.58`).
- **Large precision gain**: Helpful share jumped **`+22.9 pp`** (`66.5% → 89.4%`, Pass 1 = `100%`), while whole-doc `(a)+(b)` silence jumped **`+4.00 / 16`** (`10.00 → 14.00`).

## 3. Phase B — `#381` Offline CI Gate Before → After Diff (`$0.5651`)

Re-recorded in a dedicated separate commit (`tests/fixtures/luna_gate/goldens.tar.gz`, `tests/fixtures/luna_gate/d9.tar.gz`, and the 8 small offline replay fixtures):

### Default `decider: luna` — 30 Goldens (`decide-v6` → `decide-v7`)

| Rule | `decide-v6` (Hits / Miss / FP) | **`decide-v7` (Hits / Miss / FP)** | Delta |
|---|---:|---:|---:|
| `LOD002` | `2 / 1 / 3` | **`2 / 1 / 2`** | `-1` FP |
| `LOD003` | `3 / 1 / 25` | **`4 / 0 / 23`** | **`+1` hit (100%), `-2` FP** |
| `MIS001` | `3 / 1 / 5` | **`4 / 0 / 4`** | **`+1` hit (100%), `-1` FP** |
| `RED001` | `2 / 16 / 2` | **`4 / 14 / 2`** | **`+2` hits** |
| `REF001` | `3 / 0 / 3` | **`3 / 0 / 2`** | `-1` FP |
| `ok` | `278 / 24 / 0` | **`280 / 22 / 0`** | **`+2` ok** |

### Default `decider: luna` — 12 D9 Documents (`decide-v6` → `decide-v7`)
- **Exact rule + line**: **`13/32 → 15/32` (`+2` exact hits)**
- **Evidence overlaps**: `16/34 → 15/34` (`-1`)
- **Documents hit**: `9/12 → 9/12`
- **Total warnings**: `127 → 139` (`+12`, ~1 warning/doc run variance)
