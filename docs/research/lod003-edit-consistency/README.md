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

## 3. Offline `#381` Quality Gate Impact

- Because `edit_consistent_with_text` is purely a non-destructive edit fallback (zero change to Stage 1, Stage 2, or Stage 3 pass/withdraw gating), all 30 goldens and all 12 D9 documents remain **100% identical** on every detection metric (`qa/baseline/quality.json` unchanged; patched `LOD003` Stage 3 archive entries in a separate recording commit).
