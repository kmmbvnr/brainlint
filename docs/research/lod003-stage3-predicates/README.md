# #404 Study: Dedicated Keep-on-YES Stage 3 `LOD003` Predicates — Negative Result (Reverted)

> **Status: AI-adjudicated, pending human validation.** The sealed panel key was authored independently by two blind AI adjudicators (`pro` and `flash`, **32/32 agreement**, `κ = 1.000`) and SHA-256 locked before live calls.

**Issue**: [#404](https://github.com/kmmbvnr/brainlint/issues/404) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Live spend**: `$0.4610` (Phase A 4-arm sealed panel) + `$0.1015` (30-golden diagnostic) = **`$0.5625`** · **Outcome**: **Reverted & closed** (no golden `LOD003` FP reduction).

## 1. Hypothesis Tested

Add two dedicated keep-on-YES Stage 3 predicates strictly for `LOD003` (`is_opaque_domain_term` and `unexplained_in_sentence`, both `>= 0.50`) while leaving `STAGE2_SYSTEM` untouched so other rules (`MIS001`, `LOD002`, `REF001`, `RED001`) cannot regress.

## 2. Phase A — Sealed 4-Arm Panel (`24` Fresh EN/RU Cases + `8` `#376` Positives, `k=3`)

| Arm | `not_a_term` silence (`/4`) | `same_sentence` silence (`/4`) | Bare `LOD003` recall (`/8`) | Expert silence (`/8`) | `#376` pos recall (`/8`) | Helpful share | Cost / pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE (`decide-v7`, `k=3`)** | `3.33 ± 0.58` | `4.00 ± 0.00` | `8.00 ± 0.00` | `8.00 ± 0.00` | `6.67 ± 0.58` | `95.8% ± 3.6%` | `$0.0192` |
| **AFTER `#404` (`k=3`)** | `3.00 ± 0.00` | `4.00 ± 0.00` | `8.00 ± 0.00` | `8.00 ± 0.00` | `6.67 ± 0.58` | `89.8% ± 3.4%` | `$0.0195` |
| Standalone `gpt-6-astra` (low, `k=1`) | `0 / 4` | `0 / 4` | `6 / 8` | `5 / 8` | `8 / 8` | `51.9%` | `$0.3400` |
| Standalone `gpt-6-luna` (low, `k=1`) | `0 / 4` | `0 / 4` | `7 / 8` | `1 / 8` | `8 / 8` | `48.4%` | `$0.0049` |

*Note: On the sealed panel, the lone control false positive was `REF001` on `ru-s3-hydroponics__v1__novice`, not `LOD003` — both arms already had 100% `LOD003` control silence and 100% bare recall.*

## 3. 30-Golden Diagnostic (`$0.1015`) — Why Reverted

Checking `#404` live on all 30 goldens showed **no reduction in golden `LOD003` false positives** (`LOD003`: `4/0/17 -> 4/0/22`, `ok`: `283/19 -> 278/24`). Like `#403`, once Stage 2 has already constructed a `candidate_finding` arguing that `quote` is an unexplained term, keep-on-YES Decisions API predicates (`is_opaque_domain_term`, `unexplained_in_sentence`) still pass those `not_a_term` and inline-gloss candidates without lowering golden FPs.

## 4. Decision

Reverted `src/brainlint/reader_decider.py` cleanly (zero production or baseline churn) and closed `#404` as a documented negative result.
