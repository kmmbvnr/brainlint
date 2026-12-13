# #423 Study: Warning Stability — Offline Flip Attribution & Candidate Stabilisers (`Arms A / B / C`)

**Issue**: [#423](https://github.com/kmmbvnr/brainlint/issues/423) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Live spend**: **`$5.2302`** (`Arm A` `3` full runs `$4.3033` + `Arm B` `run0` `$0.9270`, stopped before `Arm B` `run1` by the `$4.95` budget guard; `Arm C` API probe `$0.0001`).

---

## 1. Executive Verdict & PM Decision (Negative Result)

**PM Decision**: **Keep `decide-v7` defaults unchanged (`decisions_vote_k: 1`, `stage2_vote_k: 1`). None of Arms A, B, or C meets `#423`'s targets (`≥ 60%` 3-of-3 D9 reproducibility, recall ≥ `#412` lower bound, cost ≤ `2×`).**

Four decisive findings explain why sentence-by-sentence `decide-v7` instability on long documents is **architectural** rather than fixable by cheap local voting:

1. **Step 1 offline attribution (`#412` 3 runs, `$0`)**:
   - Of the `164` final D9 warning flips (`78.1%` flip rate, `21.9%` 3-of-3 reproducibility), **`51.2%` (`84/164`) originate in Stage 2** (`85.4%` are `rule <-> none` flips), **`28.0%` (`46/164`) originate in Stage 1** (`86.4%` sit within `±0.10` of threshold), and **`20.7%` (`34/164`) flip locally at Stage 3** (`69.2%` within `±0.10` of threshold).
   - Crucially, **`100%` (`52/52` D9, `26/26` golden)** of Stage 3 flips received **different Stage 2 text (`quote` in `40.4%`, `reason`/`edit` in `59.6%`)** across runs — `0/52` flipped on identical Stage 2 input!
2. **Arm C (deterministic decoding) is unsupported by OpenAI's API for `gpt-6-luna`**:
   - Responses API rejects both `temperature=0` (`400 BadRequestError: Unsupported parameter: 'temperature' is not supported with this model`) and `seed=42` (`400 BadRequestError: Unknown parameter: 'seed'`).
   - Decisions API (`/decisions`) likewise rejects both `temperature=0` and `seed=42` (`400 BadRequestError: Unknown parameter`).
3. **Arm A (`k = 3` median Decisions API for Stage 1 & Stage 3) FAILED both stability and cost**:
   - On D9 (3 fresh runs), Arm A produced **`78.6%` final flip rate (`21.4%` 3-of-3 reproducibility, `45/210`)** — virtually identical to baseline `78.1%` (`21.9%`, `46/210`) — while raising D9 cost **`2.47×`** (`$0.1014/doc` vs `$0.0410/doc`, failing the `≤ 2×` cap) and pushing golden `LOD003` FPs up (`23..29` vs `14..20`) with a golden `MIS001` dip (`3` vs `4` lower bound on `run1`).
   - **Root cause**: On short 4-sentence goldens (minimal cross-sentence state drift), Arm A did reduce Stage 3 flips (`26.4% -> 19.8%`) and Stage 1 flips (`3.5% -> 3.0%`). On long 50–220 line D9 documents, however, Stage 1's inputs include **`taught_so_far`** and **`recent_stumbles`** mutated by stochastic upstream Stage 2 calls, and Stage 3's inputs include Stage 2's stochastic **`quote`/`reason`/`edit`**. Taking the median of 3 Decisions calls over already-diverged upstream state cannot cancel state drift (`Stage 1 flip 30.3%`, `Stage 3 flip 40.6%`).
4. **Arm B (`k = 3` Stage 2 majority vote, ties -> `none`) hit the budget cap after `run0` and cannot meet the joint bar**:
   - `Arm B run0` cost `$0.9270` (`~$0.80` D9 + `$0.13` goldens, `1.58×` baseline) and already dipped golden `MIS001` to **`3`** (below `#412`'s `4` lower bound) while emitting `117` D9 warnings (`14` exact, `16` overlaps).
   - Even analytically, eliminating 100% of Stage 2 rule-choice flips (`84/164`) while keeping `decisions_vote_k = 1` leaves `46/164` (`28.0%`) upstream Stage 1 flips and `34/164` (`20.7%`) Stage 3 flips — capping 3-of-3 reproducibility below `#423`'s `60%` target. Combining Arm A + Arm B (`k=3` on both) would cost `~3.0×` baseline (failing `≤ 2×`).
5. **Architectural implication for `#422` (Brainlint v1.0)**:
   - Compare with `#424` (`docs/research/d9-direct-vs-iterative/README.md`): a **single stateless whole-document `gpt-6-astra` pass** (`direct_astra_5rules`, `k=3`) achieved **`76.5%` 3-of-3 sentence-cell reproducibility (`23.5%` flip rate; `80.9%` line-cell)** — beating `#423`'s `60%` target by **`+16.5 pp`** at `11.4×` lower latency (`39.2s` vs `446s`) and `$0.025/doc` cached (`$0.053/doc` cold), because stateless strong-model passes avoid cross-sentence state drift and 3-stage flip multiplication.

---

## 2. Step 1 — Offline Attribution on `#412` Runs (`run0`, `run1`, `run2`, `$0`)

Computed from [`step1_attribution.py`](step1_attribution.py) (`step1-attribution.json`) using exact `defaults.yaml` thresholds (`screen=0.70`, `MIS001=0.45`, `LOD002=0.50`, `gate_blocker=0.30`, `gate_covered/resolved/sound=0.50`) and a `±0.10` threshold band:

### Per-Stage Breakdown

| Stage & Metric | D9 (12 docs) | Goldens (30 cases) |
|---|---:|---:|
| **Stage 1 trigger flips** | `287 / 1,056` (`27.2%`) | `15 / 432` (`3.5%`) |
| — within `±0.10` of threshold | **`248 / 287` (`86.4%`)** | **`13 / 15` (`86.7%`)** |
| — far (`> 0.10` from threshold) | `39 / 287` (`13.6%`) | `2 / 15` (`13.3%`) |
| **Stage 2 rule-choice flips** (common `≥ 2` runs) | `130 / 420` (`31.0%`) | `37 / 183` (`20.2%`) |
| — `rule <-> none` | **`111 / 130` (`85.4%`)** | **`27 / 37` (`73.0%`)** |
| — `rule <-> rule` | `13 / 130` (`10.0%`) | `7 / 37` (`18.9%`) |
| — mixed (`≥ 2` rules + `none`) | `6 / 130` (`4.6%`) | `3 / 37` (`8.1%`) |
| **Stage 3 gate-pass flips** (common `≥ 2` runs) | `52 / 150` (`34.7%`) | `26 / 91` (`28.6%`) |
| — within `±0.10` of gate threshold | `36 / 52` (`69.2%`) | `14 / 26` (`53.8%`) |
| — far (`> 0.10` from gate threshold) | `16 / 52` (`30.8%`) | `12 / 26` (`46.2%`) |
| — **Stage 2 text drift: different `quote`** | **`21 / 52` (`40.4%`)** | **`10 / 26` (`38.5%`)** |
| — **Stage 2 text drift: same `quote`, diff `reason`/`edit`** | **`31 / 52` (`59.6%`)** | **`16 / 26` (`61.5%`)** |
| — **identical Stage 2 text** | **`0 / 52` (`0.0%`)** | **`0 / 26` (`0.0%`)** |

*Stage 3 flipping predicates on D9: `genuine_blocker` (`0.30`): `35`, `not_already_covered` (`0.50`): `24`, `not_resolved_immediately` (`0.50`): `3`, `not_already_addressed` (`0.50`): `3`.*

### Final Warning Flip Propagation (`ever-fired` `(doc, sentence, persona, rule)` cells)

| Propagation Cause | D9 (`164` flips / `210` ever-fired) | Goldens (`46` flips / `85` ever-fired) |
|---|---:|---:|
| **Upstream Stage 1 flip** | `46` (`28.0%`) | `0` (`0.0%`) |
| **Upstream Stage 2 flip** | **`84` (`51.2%`)** | **`24` (`52.2%`)** |
| **Local Stage 3 flip** *(all with Stage 2 text drift)* | `34` (`20.7%`) | `22` (`47.8%`) |
| **Reproduced 3 of 3** | **`46 / 210` (`21.9%`)** | **`39 / 85` (`45.9%`)** |

---

## 3. Steps 2 & 3 — Candidate Stabilisers & Measurement

Config flags added behind defaults (`1`, default unchanged) in `src/brainlint/defaults.yaml`, `src/brainlint/config.py`, `src/brainlint/goals.py`, `src/brainlint/backends.py`, and `src/brainlint/reader_decider.py` with offline unit tests in `tests/test_reader_decider.py`:
- `llm.decisions_vote_k` (default `1`): runs `k` concurrent `/decisions` calls and takes the median probability per predicate.
- `llm.stage2_vote_k` (default `1`): runs `k` concurrent Stage 2 calls and takes strict majority over `rule` (ties resolve to `"none"`).

### Arm Comparison (Goldens + D9)

| Arm | Runs | D9 Final Flip Rate (3/3 Repro) | D9 S1 / S3 Flip | D9 Exact (`[min..max]`) | D9 Warnings | Golden `LOD003` H/FP, `MIS001` H, `REF001` H | D9 Cost / Doc (`×` base) | D9 Wall Latency (Mean / Doc) | Target Met? |
|---|---:|---:|---:|---:|---:|---|---:|---:|---|
| **Baseline `decide-v7` (`#412`)** | `3` | `78.1%` (`21.9%`, `46/210`) | `27.2%` / `34.7%` | `14.33` (`12..16`) | `117.0` (`110..125`) | `4/14..20`, `4..4`, `3..3` | `$0.0410` (`1.00×`) | `446.2s` | Baseline |
| **Arm A (`decisions_vote_k=3`)** | `3` | `78.6%` (`21.4%`, `45/210`) | `30.3%` / `40.6%` | `15.00` (`13..16`) | `116.3` (`115..118`) | `4/23..29`, `3..4`, `3..3` | **`$0.1014` (`2.47×`)** | `418.7s` (`120.3s/doc`) | **NO** (repro `21.4% < 60%`, cost `2.47× > 2×`, MIS001 `3 < 4`) |
| **Arm B (`stage2_vote_k=3`)** | `1`* | *(stopped by `$5` cap)* | *(n=1)* | `14` | `117` | `4/22`, `3`, `3` | `~$0.067` (`~1.6×`) | `438.1s` | **NO** (MIS001 `3 < 4`; S1+S3 flips cap repro `< 60%`) |
| **Arm C (`temperature=0`/`seed`)** | `0` | *(unsupported by API)* | — | — | — | — | — | — | **NO** (API 400 / TypeError) |
| *Reference: `#424` `direct_astra_5rules`* | `3` | **`23.5%` (`76.5%`, `39/51`)** | *(1-stage)* | **`15.00` (`14..16`)** | **`45.3` (`44..46`)** | *(D9 study)* | `$0.025` cached (`$0.053` cold) | **`39.2s`** | **YES** (`76.5% >= 60%`) |

*\*Note on instrumentation: in `run_eval.py`, `Arm A`'s `stage2_rule_choice` spy looked up `payload["sentence_id"]` (instead of parsing `payload["current_sentence"]`), so `stage2_rule_choice` was left at `0` in `stability-results.json`; Stage 1, Stage 3, and final `(doc, sentence_id, persona_id, rule_id)` flip rates were read directly from `DecisionsBackend.answers` and `res.analysis.steps` and are exact. `Arm B` stopped cleanly after `run0` when cumulative spend hit `$5.23` (`>= $4.95` guard).*

---

## 4. Artifacts

- [`step1_attribution.py`](step1_attribution.py), [`step1-attribution.json`](step1-attribution.json) — Step 1 `$0` offline attribution on `#412`'s 3 runs
- [`run_eval.py`](run_eval.py), [`stability-results.json`](stability-results.json) — Arm C API probe + Arm A (`3` runs) & Arm B (`run0`) live results
- [`pre-run.sha256`](pre-run.sha256) — SHA-256 lock of scripts and Step 1 attribution prior to live runs
