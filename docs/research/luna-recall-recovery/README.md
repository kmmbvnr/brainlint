# `LunaDecider` Recall Diagnosis & Recovery (`decide-v5`, #371)

## Problem & Root-Cause Diagnosis

Following the independent recall audit of `#356` and `#359`, we ran the shipped `decide-v4` `LunaDecider` across all 30 golden cases and the `#359` subtle `LOD002`/`MIS001` topics with full Stage 1 / Stage 2 / Stage 3 probability logging and identified four general structural causes of recall loss:

1. **`MIS001` killed by Stage 3 `not_already_covered`**: On `en-06-misconception` (`genuine_blocker=0.98`, `not_resolved_immediately=1.00`) and `#359` `en-antibiotics` (`genuine_blocker=0.93`, `not_resolved_immediately=0.98`), Stage 2 diagnosed the exact `MIS001` clash, but `not_already_covered` scored `0.04` and `0.45` because the predicate asked whether the topic was absent from the current sentence and professional background rather than whether the misconception was *explicitly addressed*.
2. **Mastery level 1 (`HEARD_OF`) mislabeled as `"explicit_familiar"`**: In `en-13-retention` and `ru-13-retention`, `target` readers have level `1` (`HEARD_OF`), which under D13/D14 still requires an explanation (`LOD003`). Because the prompt key was named `"explicit_familiar"`, the model treated level-1 terms as already known (`LOD003=0.02`).
3. **`code_before` omitted from `MIS001` Stage 1/2/3 prompts**: In `ru-10-code-block`, the misconception clash lives in the fenced code block immediately preceding the sentence (`D18`), but `STAGE1_PREDICATES["MIS001"]` and `STAGE2_SYSTEM` only checked `current_sentence`, and Stage 3 did not receive `code_before`.
4. **Stage 1 `s1=0.70` skipped subtle `LOD002` causal bridges before Stage 2**: On `#359` `en-espresso` (previously `0/3`), Stage 1 scored `LOD002=0.54`, below `0.70`, so Stage 2 was never invoked.

## General Fixes (`decide-v5`)

All fixes in `src/brainlint/reader_decider.py` are general Brainlint invariants (D11/D13/D14/D15/D18/D26) with zero passage-specific phrasing or examples:

- Dedicated `STAGE3_MISCONCEPTION_PREDICATES` (`not_already_addressed` + `genuine_blocker >= 0.50`) for `MIS001`.
- Renamed `"explicit_familiar"` → `"explicit_heard_of_only"` (matching `Mastery.HEARD_OF`) across Stage 1, Stage 2, Stage 3, and QUD prompts.
- Included `code_before` in `MIS001` Stage 1/2 wording and in Stage 3 inputs (`_code_before_map`); explicitly stated that `active_misconceptions` override generic stereotype assumptions.
- Added `LOD002_SCREEN_THRESHOLD = 0.50` (down from `0.70`) for Stage 1 while preserving Stage 3 `genuine_blocker`, `not_already_covered`, and `edit_logically_sound` gating.

## Validation Results

### 1. All 30 Golden Hard Windows (5 default rules, `$0.0563`)

| System | `MIS001` (H/M/FP) | `LOD003` (H/M/FP) | `REF001` (H/M/FP) | `LOD002` (H/M/FP) | `RED001` (H/M/FP) | `ok` (/302) |
|---|---:|---:|---:|---:|---:|---:|
| `decider: code` baseline | 2 / 2 / 20 | 4 / 0 / 14 | 3 / 0 / 8 | 2 / 1 / 27 | 0 / 18 / 0 | 239 |
| `decide-v4` (before #371) | 0 / 4 / 1 | 2 / 2 / 14 | 2 / 1 / 2 | 2 / 1 / 1 | 1 / 17 / 1 | 291 |
| **`decide-v5` (after #371)** | **4 / 0 / 6** | **4 / 0 / 27** | **3 / 0 / 3** | **2 / 1 / 5** | **4 / 14 / 2** | **274** |

### 2. Full 12-Document Public D9 Corpus (3-rule parity: `MIS001`, `LOD002`, `LOD003`)

| System | Exact (/32) | Overlaps (/34) | Docs Hit (/12) | Warnings | Cost (USD) |
|---|---:|---:|---:|---:|---:|
| `decider: code` (`#312`) | 0 / 32 | 3 / 34 | — | 79 | — |
| `#265` Arm D (`gpt-6-luna none`) | 13 / 32 | 18 / 34 | — | 163 | $2.4098 |
| `decide-v4` (`#356` shipped) | 14 / 32 | 13 / 34 | 9 / 12 | 76 | ~$0.35 |
| **`decide-v5` (after #371)** | **15 / 32** | **15 / 34** | **11 / 12** | **121** | **$0.4495** |

### 3. Brand-New Pre-Locked 8-Topic Bilingual Sealed Panel (`k=3`, 32 readings)

Pre-locked SHA-256 prior to live execution ([pre-run.sha256](pre-run.sha256)); 8 new EN/RU topics disjoint from all prior studies (4 subtle `LOD002`, 2 implicit `MIS001`, 2 level-1 `HEARD_OF` `LOD003`, 8 novice controls including cataphora and direct corrections, 16 experts):

| System | Pos Any (/8) | Pos Exact L3 (/8) | Expert Sil (/16) | Clean Ctrl Sil (/8) | Total Sil (/24) | Total Exact (/32) | Precision | Mean USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Brainlint `decide-v5` (`k=3`)** | **6.67 ± 1.53** | **6.67 ± 1.53** | **16.00 ± 0.00** | **3.67 ± 1.15** | **19.67** | **26.33 / 32** | **0.60** | **$0.0159** |
| Standalone `gpt-6-astra` (`low`, `k=1`) | 8.00 | 8.00 | 5.00 | 2.00 | 7.00 | 15.00 / 32 | 0.32 | $0.3408 |

Per-pass Brainlint breakdown:
- Pass 1: `pos_exact=5/8`, `exp_sil=16/16`, `ctrl_sil=3/8`, `total=24/32`, `precision=0.50`, `$0.0153`
- Pass 2: `pos_exact=7/8`, `exp_sil=16/16`, `ctrl_sil=5/8`, `total=28/32`, `precision=0.70`, `$0.0164`
- Pass 3: `pos_exact=8/8`, `exp_sil=16/16`, `ctrl_sil=3/8`, `total=27/32`, `precision=0.615`, `$0.0161`

### Honest Remaining Trade-Offs
- Positive recall jumped substantially (`MIS001` `0/4 → 4/4` and `LOD003` `2/4 → 4/4` on goldens; `en-espresso` `0/3 → hit`; sealed panel `6.67/8` vs `#359`'s `5.00/8`; D9 `11/12` docs hit) while holding **100% expert silence (`48/48`)** across all 3 sealed passes.
- Higher sensitivity carries a real precision trade-off on clean novice controls (`3.67/8` on the new sealed panel, `LOD003` `27 FP` on goldens, D9 warnings `76 → 121`) and subtle non-explicit Russian physics inference still shows variance (`ru-battery-cold` `1/3`).

## Artifacts
- [panel.json](panel.json) · [panel-key.json](panel-key.json) · [pre-run.sha256](pre-run.sha256)
- [run_sealed.py](run_sealed.py) · [sealed-results.json](sealed-results.json) · [goldens-d9-v5.json](goldens-d9-v5.json)
