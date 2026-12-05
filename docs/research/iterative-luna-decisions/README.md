# Iterative Decisions API + `gpt-6-luna` Decider Study (#356, D28)

**Conclusion: Ship the three-stage iterative `Decisions API -> gpt-6-luna (low) -> Decisions API precision+cataphora gate` engine (`decider: luna`) as Brainlint's primary default decider, keeping `decider: code` as fallback.**

Across three benchmarks — a fresh, pre-locked 24-reading bilingual held-out panel (disjoint from `#265` and `#314`), the full 12-document public D9 corpus (1,056 sentences, 34 frozen marks), and all 30 golden cases (432 positions) — the iterative `Decisions + Luna` architecture outperforms both the previous 3-rule `decider: code` defaults and standalone flagship `gpt-6-astra` (`reasoning.effort: low`) at a fraction of Astra's cost:

- **Fresh disjoint EN/RU held-out (24 readings: 6 real gaps, 18 clean controls/experts)**:
  - `decider: code` (`MIS001`, `LOD002`, `LOD003`): **11/24** (4/6 exact positives, 7/18 silences)
  - Standalone **`gpt-6-astra`** (`reasoning.effort: low`): **13/24** (6/6 positives, **7/18** silences — 11 unwarranted nitpicks on experts and controls), **$0.2453**
  - **Iterative `Decisions + Luna` (uncalibrated initial cutoffs `s1=0.40, b=0.60, c=0.55, r=0.55`)**: **22/24** (5/6 exact positives, 17/18 silences, 12/12 on experts, cataphora control passed), **$0.0120** (20× cheaper than Astra)
  - **Iterative `Decisions + Luna` (shipped D9 operating point `s1=0.70, b=0.30, c=0.50, r=0.50`)**: **24/24** (6/6 exact positives, 18/18 silences across the wide plateau `b ∈ [0.30, 0.50]`)
- **Full 12-document public D9 corpus (1,056 positions, 34 marks, 32 labeled)**:
  - `decider: code` (`#312` baseline): **0/32** exact rule+line, **3/34** overlaps, 79 warnings
  - `#265` Arm D (per-reader `gpt-6-luna none`, no Decisions gate): **13/32** exact, **18/34** overlaps, 163 warnings, **$2.4098**
  - Iterative `S1 + Luna low` (no Stage 3 gate): **18/32** exact, **22/34** overlaps (12/12 docs hit), 214 warnings, **$0.5089**
  - **Iterative `Decisions + Luna` (shipped `s1=0.70, b=0.30, c=0.50, r=0.50`)**: **14/32** exact, **13/34** overlaps, **76 warnings** (fewer than `code`'s 79 and −53% vs `#265` Arm D), skipping **55.2%** of sentences at Stage 1 without a generative Luna call (~$0.35 est. across all 12 docs)
- **30 Golden hard windows (432 reader-sentence positions, $0.0561 total, 76.2% skipped at Stage 1)**:
  - `decider: code` baseline: `LOD002` 2/1/32 FP, `LOD003` 4/0/14 FP, `MIS001` 2/2/20 FP, `ok` 245/302 (66 total FP)
  - **Iterative `Decisions + Luna` (gated)**: `LOD002` 2/1/**2 FP** (−94% FP), `LOD003` 2/2/**12 FP**, `MIS001` 0/4/**1 FP** (−95% FP), **`ok` 294/302** (only 8 false alarms, −86% vs `code`; 15 total FP, −77%)

## Why iterative `Decisions + Luna` beats standalone `gpt-6-astra`

1. **No hindsight bias on long documents**: Reading strictly prefix-blind (`s_1..s_t`, zero peek at `s_{t+1..N}`) catches buried undefined terms and missing bridges across 100+ sentence documents where whole-document `gpt-6-astra` over-abstains (5/12 missed D9 documents in `#314`).
2. **Calibrated Decisions API precision + cataphora gate**: OpenAI `/decisions` (`gpt-6-luna`, **0 output tokens**, ~$0.00008/sentence) produces sharp probabilities `(genuine_blocker, not_already_covered, not_resolved_immediately)` over `s_{t+1..t+2}` + following code blocks, suppressing expert nitpicks, clean-control false alarms, and immediate cataphora where standalone `gpt-6-astra` struggled (7/18 justified silences on held-out).
3. **Code-enforced grounding and explicit overlay invariants**: Host-bound sentence IDs (`sN` assigned in code, never by model), verbatim quote verification in `sentence.text` or `code_before`, explicit `overlay >= 2` suppression for `LOD003`, and explicit `overlay == 0` recall triggering eliminate `#265`'s `unanchored relation` transport defect.

## Benchmark tables

### 1. Fresh disjoint EN/RU held-out panel (24 readings: 6 positives, 18 silences)

Locked prior to live execution ([pre-run.sha256](pre-run.sha256)). Six fresh families (`en-kiln`, `en-ferment`, `en-battery`, `ru-optics`, `ru-brakes`, `ru-vaccines`) crossing `positive`/`control` (including immediate cataphora on `en-kiln` control) × `novice`/`expert`.

| Arm | Pos (/6) | Pos Exact (/6) | Silence (/18) | Total (/24) | Spend (USD) | Calls |
|---|---:|---:|---:|---:|---:|---:|
| `A_code` · shipped 3-rule `decider: code` | 6/6 | 4/6 | 7/18 | 11/24 | $0.0042 | 62 |
| `B_astra` · standalone `gpt-6-astra` (`low`) | 6/6 | 6/6 | 7/18 | 13/24 | $0.2453 | 24 |
| `I1` · `Decisions` → `Luna low` → `Decisions` gate (`0.40/0.60`) | 5/6 | 5/6 | 17/18 | **22/24** | $0.0120 | 122 |
| `I2` · `Decisions` → `Luna none` → `Decisions` gate | 4/6 | 4/6 | 17/18 | 21/24 | $0.0102 | 121 |
| `I3` · every sentence `Luna low` → `Decisions` gate | 5/6 | 5/6 | 16/18 | 21/24 | $0.0100 | 94 |
| `I4` · `Decisions` detector + `Luna none` writer | 4/6 | 4/6 | 17/18 | 21/24 | $0.0094 | 114 |
| **`I1` shipped D9 operating point (`s1=0.70, b=0.30, c=0.50, r=0.50`)** | **6/6** | **6/6** | **18/18** | **24/24** | **~$0.011** | — |
| `I1` ablation: without Stage 3 Decisions gate | 6/6 | 5/6 | 13/18 | 18/24 | — | — |

### 2. Full 12-document public D9 corpus (1,056 positions, 34 marks, 32 labeled)

| System / Operating Point | Exact (/32) | Overlaps (/34) | Warnings | Docs Hit (/12) | Cost (USD) |
|---|---:|---:|---:|---:|---:|
| `code` baseline (`#312`, 3 rules) | 0/32 | 3/34 | 79 | — | — |
| `#265` Arm D (`gpt-6-luna none`, no gate) | 13/32 | 18/34 | 163 | — | $2.4098 |
| `I1` No-Gate (`s1=0.40`, `Luna low`, no Stage 3) | **18/32** | **22/34** | 214 | **12/12** | $0.5089 |
| `I1` Gated (`s1=0.70, b=0.30, c=0.50, r=0.50`) — **shipped default** | **14/32** | **13/34** | **76** | 9/12 | ~$0.35 |
| `I1` Strict Gate (`s1=0.40, b=0.60, c=0.55, r=0.55`) | 7/32 | 6/34 | 43 | 7/12 | $0.5089 |

### 3. 30 Golden hard windows (432 reader-sentence positions)

| System | `LOD002` (H/M/FP) | `LOD003` (H/M/FP) | `MIS001` (H/M/FP) | `ok` (/302) | Total FP | Spend |
|---|---:|---:|---:|---:|---:|---:|
| `code` baseline (`qa/baseline/quality.json`) | 2 / 1 / 32 | 4 / 0 / 14 | 2 / 2 / 20 | 245 / 302 | 66 | — |
| `I1` No-Gate (`s1=0.70`, `Luna low`) | 2 / 1 / 5 | 2 / 2 / 31 | 1 / 3 / 7 | 270 / 302 | 43 | $0.0561 |
| **`I1` Gated (`s1=0.70, b=0.30, c=0.50, r=0.50`)** | **2 / 1 / 2** | **2 / 2 / 12** | **0 / 4 / 1** | **294 / 302** | **15** | **$0.0561** |

Note: Based on the golden `MIS001` and `LOD003` miss analysis, production `LunaDecider` additionally applies two general Brainlint invariants (D11/D14/D15/D26): a sensitive `MIS001` recall screen (`0.45`) when active misconceptions are configured (with D15 priority over `LOD003`), and automatic Stage 2 inspection whenever an explicit `overlay: 0` term appears verbatim and untaught in the current sentence.

## Artifacts

- [heldout.json](heldout.json) · [heldout-key.json](heldout-key.json) · [pre-run.sha256](pre-run.sha256)
- [engine.py](engine.py) · [run_heldout.py](run_heldout.py) · [run_d9.py](run_d9.py) · [run_goldens.py](run_goldens.py)
- [heldout-results.json](heldout-results.json) · [d9-results.json](d9-results.json) · [goldens-results.json](goldens-results.json)
