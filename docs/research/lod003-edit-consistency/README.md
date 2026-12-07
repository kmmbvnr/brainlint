# #405 Study: Non-Destructive `LOD003` Factual-Consistency Fallback (`edit_consistent_with_text`) — Shipped

> **Status: AI-adjudicated, pending human validation.** The 16-case EN/RU sealed key was authored independently by two blind AI adjudicators (`pro` and `flash`, **16/16 agreement**, `κ = 1.000`) and SHA-256 locked before live calls.

**Issue**: [#405](https://github.com/kmmbvnr/brainlint/issues/405) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Benchmark live spend**: **`$0.0016`** · **Outcome**: **Shipped** (`100%` contradiction recall and `100%` accurate-edit preservation, `0` detection changes).

## 1. Change Summary (`src/brainlint/reader_decider.py`)

Added `STAGE3_PREDICATES["edit_consistent_with_text"]` (asked alongside `edit_resolves_term` strictly for `LOD003` Stage 3 candidates, keep-on-YES `>= gate_sound = 0.50`):
> *"For this LOD003 undefined-term finding, is the proposed edit factually consistent with `earlier_context` and `current_sentence` — i.e., it does NOT contradict, reverse, or distort any fact, scope, or limitation stated in the text?"*

- **100% non-destructive**: never withdraws a valid `LOD003` detection; when `edit_consistent_with_text < 0.50`, replaces `signal.note` with the canonical neutral plain-words gloss directive (matching `#374`'s `edit_resolves_term` fallback).

## 2. Sealed 16-Case EN/RU Stage 3 Benchmark (`k=3` Uncached, `$0.0016`)

8 contradictory Stage 2 edits vs 8 accurate Stage 2 edits across 8 fresh EN/RU technical domains (zero overlap with `#390` or prior studies):

| Pass | Contradictory edits caught (`p < 0.50`) | Accurate edits preserved (`p >= 0.50`) | Mean `p` (contradictory) | Mean `p` (accurate) | Cost |
|---|---:|---:|---:|---:|---:|
| Pass 1 | **`8 / 8` (100%)** | **`8 / 8` (100%)** | `0.0000` | `0.9337` | `$0.00054` |
| Pass 2 | **`8 / 8` (100%)** | **`8 / 8` (100%)** | `0.0000` | `0.9337` | `$0.00054` |
| Pass 3 | **`8 / 8` (100%)** | **`8 / 8` (100%)** | `0.0000` | `0.9337` | `$0.00054` |
| **Mean ± SD (`k=3`)** | **`8.00 ± 0.00` (100.0%)** | **`8.00 ± 0.00` (100.0%)** | **`0.0000`** | **`0.9337`** | **`$0.00161` total** |

## 3. Offline `#381` Quality Gate Impact & Archive Patch Provenance

- Because `edit_consistent_with_text` is purely a non-destructive edit fallback (zero change to Stage 1, Stage 2, or Stage 3 pass/withdraw gating), all 30 goldens and all 12 D9 documents remain **100% identical** on every detection metric (`qa/baseline/quality.json` unchanged).
- **Archive provenance (explicit note, `#427`):** The `#405` recording commit (`2b1ae87`, PR `#413`) **patched** the existing `tests/fixtures/luna_gate/goldens.tar.gz` (`+52` `LOD003` Stage 3 entries), `d9.tar.gz` (`+151` entries), and smoke fixtures (`+2` entries) by executing only the expanded `LOD003` Stage 3 Decisions API requests (adding `edit_consistent_with_text` to `questions`) and inserting the new keyed responses alongside existing Stage 1/Stage 2 entries — rather than performing a full Stage 1/2/3 re-record. See also [`qa/reports/recording-provenance.md`](../../../qa/reports/recording-provenance.md).

## 4. Follow-Up Validation (`#427`): Real Harmful D9 Replays & Subtle Sealed Panel (`$0.0035`)

> **Status: AI-adjudicated (`16/16` blind agreement between `pro` and `flash`, SHA-256 locked in `subtle-pre-run.sha256`), pending human validation.** Threshold unchanged (`0.50`); fallback kept as non-destructive guard with residual miss rates recorded below.

### 4.1 Real `#390` Harmful / Borderline D9 Edits (`k = 3`)

| Row | Document & line | Quote | Input source | `p` per pass (`k=3`) | Mean `p` | Caught (`p < 0.50`) |
|---|---|---|---|---|---:|---:|
| **`D18`** | `airlint-reviewer-ru-luna` L87 | `Kokoro` | Reconstructed from D9 + `#390` (L87 table entry silenced by `#395`) | `[0.22, 0.22, 0.22]` | `0.2200` | **`3 / 3`** |
| **`D20`** | `brainlint-reviewer-en-terra` L3 | `current replay-based implementation` | Stored `#381` Stage 3 input + `#390` harmful edit | `[0.58, 0.58, 0.58]` | `0.5800` | **`0 / 3` (miss)** |
| **`D22`** | `brainlint-reviewer-en-terra` L139 | `expert-boredom window` | Stored `#381` Stage 3 input + `#390` borderline edit | `[0.71, 0.71, 0.71]` | `0.7100` | **`0 / 3` (miss)** |

- **`D18`** (explicit contradiction with L51 *"Он не генерирует звук"*) is caught reliably (`3/3`, `p = 0.22`).
- **`D20`** is missed (`p = 0.58`, `0/3`) because at L3 `earlier_context` has almost no preceding sentences — the proof that Brainlint replays recorded *outputs* rather than inputs appears later in the document, outside Stage 3's prefix-only `earlier_context`.
- **`D22`** (scope-changing omission: glossing `expert-boredom window` without the *"redundant/already-known sentences"* qualifier) is missed (`p = 0.71`, `0/3`).

### 4.2 Fresh 16-Case Subtle EN/RU Sealed Panel (`k = 3`, `$0.0035`)

8 contradictory edits + 8 heavy-paraphrase accurate edits across 8 fresh EN/RU technical domains (`docs/research/lod003-edit-consistency/subtle-panel.json`):

| Subtle class | Cases × passes | Mean `p` | Median `p` | Range (`min..max`) | Correct rate (`p < 0.50` / `>= 0.50`) |
|---|---:|---:|---:|---|---:|
| `long_distance_contradiction` (`>20` sents back) | `3 × 3 = 9` | `0.0000` | `0.0000` | `0.00..0.00` | **`100.0%` (`9/9`)** |
| `implied_meaning_contradiction` (in `earlier_context`) | `3 × 3 = 9` | `0.0100` | `0.0000` | `0.00..0.03` | **`100.0%` (`9/9`)** |
| `scope_changing_omission` (D22 class) | `2 × 3 = 6` | `0.4050` | `0.4050` | `0.20..0.61` | **`50.0%` (`3/6`, miss on `en-sub-13`)** |
| `heavy_paraphrase_accurate` | `8 × 3 = 24` | `0.8862` | `0.9400` | `0.60..0.99` | **`100.0%` (`24/24`)** |

- **Overall subtle panel (`k = 3`)**: **`7/8` (`87.5%`)** contradictory edits caught (`12.5%` residual miss rate, concentrated in `scope_changing_omission`), **`8/8` (`100.0%`)** heavy-paraphrase accurate edits preserved, zero variance across passes.
- **Residual limitations recorded for `#422`**: `edit_consistent_with_text` reliably catches explicit, long-distance (`>20` sentences), and implied contradictions present in `earlier_context` while preserving heavy paraphrases (`100%`), but still misses (a) forward-only contradictions where the defining fact appears *after* the flagged line (`D20`), and (b) ~50% of scope-narrowing omissions (`D22`, `en-sub-13`).
- Artifacts: [`subtle-panel.json`](subtle-panel.json), [`subtle-panel-key.json`](subtle-panel-key.json), [`subtle-pre-run.sha256`](subtle-pre-run.sha256), [`run_followup_427.py`](run_followup_427.py), [`followup-427-results.json`](followup-427-results.json).
