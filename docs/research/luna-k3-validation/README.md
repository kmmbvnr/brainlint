# `k=3` Independent 8-Topic Validation & `LOD002` Soundness Gate (#359)

**Summary:** Across 8 brand-new, non-mirrored EN/RU topics (32 readings: 8 positives, 24 warranted silences; pre-locked SHA-256 before any live call, zero tuning), production Brainlint (`decider: luna`, `NullExtractor`, with Stage 3 `edit_logically_sound` check for `LOD002`) outperformed both standalone `gpt-6-luna (low)` and standalone flagship `gpt-6-astra (low)` on overall accuracy and precision at **22× lower cost than Astra** and **100% expert silence (48/48 across `k=3`)**, while exposing honest run-to-run variance on subtle `LOD002` causal bridges.

## Headline `k=3` table (separate positive recall vs silence)

| System | Pos Any (/8) | Pos Exact L3 (/8) | Expert Sil (/16) | Clean Ctrl Sil (/8) | Total Sil (/24) | Total Exact (/32) | Precision | Mean USD | Mean Latency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Brainlint (`decider: luna`, `k=3`)** | **5.67 ± 1.53** | **5.00 ± 1.73** | **16.00 ± 0.00** | **5.67 ± 1.15** | **21.67 ± 1.15** | **26.67 / 32** | **0.62** | **$0.0149** | 5.08 s |
| Standalone `gpt-6-astra` (`low`, `k=1`) | 8.00 | 8.00 | 8.00 | 4.00 | 12.00 | 20.00 / 32 | 0.40 | $0.3268 | 4.82 s |
| Standalone `gpt-6-luna` (`low`, `k=3`) | 7.00 ± 0.00 | 7.00 ± 0.00 | 2.33 ± 1.15 | 0.33 ± 0.58 | 2.67 ± 1.53 | 9.67 / 32 | 0.24 | $0.0054 | 2.31 s |

Per-pass breakdown for production Brainlint (`decider: luna`, 3 independent uncached passes):
- **Pass 1:** `pos_exact=3/8` (4/8 incl. `ru-git-gc` L1 `MIS001`), `sil=23/24` (`exp=16/16`, `ctrl=7/8`), `precision=0.60`, `$0.0149`, `5.10 s`
- **Pass 2:** `pos_exact=6/8` (7/8 incl. `ru-git-gc` L1 `MIS001`), `sil=21/24` (`exp=16/16`, `ctrl=5/8`), `precision=0.60`, `$0.0151`, `5.26 s`
- **Pass 3:** `pos_exact=6/8`, `sil=21/24` (`exp=16/16`, `ctrl=5/8`), `precision=0.67`, `$0.0146`, `4.87 s`

## What passed and what remains open

- **100% deterministic reliability where Brainlint shines:**
  - `LOD003` undefined terms: **9/9** across all 3 passes (`en-welding`, `ru-concrete`, `ru-transformer`).
  - Expert readers: **48/48** silences across all 3 passes (vs `8/16` for standalone `gpt-6-astra` and `7/48` for standalone `gpt-6-luna`).
  - Cataphora controls (`en-welding__control__novice`, `ru-transformer__control__novice`): **6/6** silences across all 3 passes.
  - Direct misconception correction controls (`en-antibiotics__control__novice`, `ru-git-gc__control__novice` for `MIS001`): **0 `MIS001` false alarms** across all 3 passes (fixing `#165`).
  - Harmful edits: **0** across all 3 passes; Stage 3 `edit_logically_sound` check prevents asking authors to justify false claims (`#134`/`#157`/`#254`).
  - Running `k=3` caught a real production truncation bug (`max_output_tokens=550` with `reasoning.effort: low` occasionally exhausted tokens on reasoning and returned empty JSON), fixed by raising `max_output_tokens` to `1000`.
- **Honest limitations:**
  - Subtle `LOD002` causal bridges (`en-espresso` 0/3; `en-sonar` and `ru-altitude` 2/3) show higher recall for whole-document `gpt-6-astra` (8/8) and non-zero run-to-run variance (`SD = 1.73`) in `LunaDecider`.
  - Clean novice controls triggered occasional non-blocking `LOD003`/`LOD002` suggestions on secondary terms (`ru-git-gc__control` 2/3, `ru-altitude__control` 2/3).

## Artifacts & provenance

- [panel.json](panel.json) · [panel-key.json](panel-key.json) · [pre-run.sha256](pre-run.sha256)
- [run_k3.py](run_k3.py) · [k3-results.json](k3-results.json)
