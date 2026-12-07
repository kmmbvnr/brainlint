# `#381` Recording Run-to-Run Noise Band & Per-Stage Flip Rates (#412)

> **Status**: 3 independent runs of identical `main` code (`decide-v7`, commit `c80fa21`): `run0` (committed `tests/fixtures/luna_gate/` archives) + `run1` and `run2` (fresh uncached recordings, total live spend **`$1.1689`**: `run1` `$0.0972` goldens + `$0.4940` D9; `run2` `$0.0881` goldens + `$0.4896` D9). Committed baseline and CI fixtures were NOT modified.

## 1. Golden 3-Run Metric Table (`luna_golden`, 30 cases)

| Rule | `hits` (`[r0, r1, r2]`) | `hits` range (span) | `misses` (`[r0, r1, r2]`) | `FP` (`[r0, r1, r2]`) | `FP` range (span) | Wide band? |
|---|---|---:|---|---|---:|---|
| `LOD001` *(off)* | `[1, 1, 1]` | `1..1` (`0`) | `[2, 2, 2]` | `[0, 0, 0]` | `0..0` (`0`) | No |
| `LOD002` | `[2, 2, 2]` | `2..2` (`0`) | `[1, 1, 1]` | `[2, 3, 3]` | `2..3` (`1`) | No (`±0.5`) |
| **`LOD003`** | `[4, 4, 4]` | `4..4` (`0`) | `[0, 0, 0]` | **`[17, 14, 20]`** | **`14..20` (`6`)** | **Yes (`±3`)** |
| `MEM001` *(off)* | `[0, 0, 0]` | `0..0` (`0`) | `[4, 4, 4]` | `[0, 0, 0]` | `0..0` (`0`) | No |
| `MIS001` | `[4, 4, 3]` | `3..4` (`1`) | `[0, 0, 1]` | `[4, 5, 4]` | `4..5` (`1`) | No (`±0.5`) |
| `QUD001` *(off)* | `[1, 1, 1]` | `1..1` (`0`) | `[3, 3, 3]` | `[0, 0, 0]` | `0..0` (`0`) | No |
| `QUD002` *(off)* | `[0, 0, 0]` | `0..0` (`0`) | `[6, 6, 6]` | `[0, 0, 0]` | `0..0` (`0`) | No |
| `QUD003` *(off)* | `[0, 0, 0]` | `0..0` (`0`) | `[3, 3, 3]` | `[0, 0, 0]` | `0..0` (`0`) | No |
| `RED001` *(info)* | `[6, 6, 6]` | `6..6` (`0`) | `[12, 12, 12]` | `[2, 3, 2]` | `2..3` (`1`) | No (`±0.5`) |
| `RED002` *(off)* | `[0, 0, 0]` | `0..0` (`0`) | `[2, 2, 2]` | `[0, 0, 0]` | `0..0` (`0`) | No |
| `REF001` | `[3, 3, 3]` | `3..3` (`0`) | `[0, 0, 0]` | `[2, 1, 3]` | `1..3` (`2`) | Borderline (`±1`) |
| **`ok`** | **`[283, 285, 278]`** | **`278..285` (`7`)** | `[19, 17, 24]` | `[0, 0, 0]` | `0..0` (`0`) | **Yes (`±3.5`)** |

## 2. D9 3-Run Metric Table (`luna_d9`, 12 real documents, 34 marks)

| Metric | `[run0, run1, run2]` | Range (`min..max`) | Span (`max - min`) | Noise band | Wide band? |
|---|---|---:|---:|---:|---|
| **`exact`** (out of 32) | **`[15, 12, 16]`** | `12..16` | **`4`** | `±2` | **Yes** |
| **`overlaps`** (out of 34) | **`[16, 12, 19]`** | `12..19` | **`7`** | `±3.5` | **Yes** |
| `docs_hit` (out of 12) | `[9, 9, 10]` | `9..10` | `1` | `±0.5` | No |
| **`warnings`** | **`[125, 110, 116]`** | `110..125` | **`15`** | `±7.5` | **Yes** |

## 3. Per-Stage Flip Rates Across the 3 Runs

A cell "flips" if not all 3 runs produce the same value. For Stages 2 and 3, flip rate is measured over cells that entered that stage in at least 2 of the 3 runs.

| Suite | Stage 1 trigger flip rate | Stage 2 rule-choice flip rate (`≥2` runs) | Stage 3 gate-pass flip rate (`≥2` runs) | Final `(sentence, persona, rule)` flip rate (all cells) | Final flip rate **among ever-fired cells** |
|---|---:|---:|---:|---:|---:|
| **Golden** (30 cases) | `3.47%` (`15 / 432`) | `20.22%` (`37 / 183`) | `26.37%` (`24 / 91`) | `2.04%` (`44 / 2,160`) | **`51.76%`** (`44 / 85`) |
| **D9** (12 real docs) | **`27.18%`** (`287 / 1,056`) | **`30.95%`** (`130 / 420`) | **`34.67%`** (`52 / 150`) | `3.11%` (`164 / 5,280`) | **`78.10%`** (`164 / 210`) |

## 4. Key Takeaways & Operational Rules

1. **Every stage compounds instability on long real documents.** On D9, Stage 1 (`27.2%`), Stage 2 (`31.0%`), and Stage 3 (`34.7%`) each flip roughly a third of the time, so **`78.1%` (`164/210`) of emitted D9 warnings do not fire consistently in all 3 runs** (only `46/210` = `21.9%` reproduce in 3/3 runs).
2. **Single-run diffs inside the noise band are NOT signal.** Specifically:
   - Golden `LOD003 FP` shifts of `≤ 6` (e.g., `17 → 14` or `17 → 20`) and `ok` shifts of `≤ 7` are within run noise.
   - D9 shifts of `≤ 4` `exact`, `≤ 7` `overlaps`, or `≤ 15` `warnings` are within run noise.
   - This retroactively explains earlier single-run swings (e.g. `#387` D9 warnings `127 → 139`, span `12`; `#404` golden `LOD003 FP` `17 → 22`, span `5`).
3. **Policy added to `docs/METHODOLOGY.md` and `docs/WORKFLOW.md`**:
   - Report any single-run diff inside the measured noise band explicitly as **"within run noise"**.
   - For claims affecting wide-band metrics (`golden LOD003 FP`, `golden ok`, `D9 exact/overlaps/warnings`), research PRs must report **`k ≥ 2` recordings** (or a `k = 3` sealed panel).
   - Whenever a golden metric changes in a PR, split the delta explicitly into **key edits** vs **model/prompt changes**.

## Artifacts & Reproduction

- Script: [`run_noise.py`](run_noise.py)
- Raw 3-run summary & per-doc D9 breakdown: [`noise-results.json`](noise-results.json)
- Archived extra runs: `run1-goldens.tar.gz`, `run1-d9.tar.gz`, `run2-goldens.tar.gz`, `run2-d9.tar.gz`
- Re-analyze offline: `BRAINLINT_OFFLINE=1 .venv/bin/python docs/research/recording-noise/run_noise.py --analyze-only`
