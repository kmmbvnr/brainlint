# #403 Study: `RED001` Document-Integrity `deletion_loses_nothing` & Default Severity `info`

> **Status: AI-adjudicated, pending human validation.** The sealed panel key was authored independently by two blind AI adjudicators (`pro` and `flash`, **32/32 agreement**, `κ = 1.000`) and SHA-256 locked before any live API calls.

**Issue**: [#403](https://github.com/kmmbvnr/brainlint/issues/403) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Live spend**: **`$0.3718`** · **Outcome**: **Reverted predicate rewording** (harmful cuts remained on narrow-goal controls) and **lowered `RED001` default severity to `info`** (keeping `RED001` enabled, per the `#382`/`#398` decision matrix).

## 1. Hypothesis Tested

In `#398`, `deletion_loses_nothing` asked *"would this reader lose nothing they need, including what later sentences in `section_after_sentence` refer back to?"* and scored `0.96–1.00` on narrow-goal controls. In `#403`, we tested replacing that reader-goal phrasing with a document-content integrity question:
> *"If `current_sentence` were removed, would the document lose no concrete fact, value, lookup entry, rule, source, or antecedent that later sentences in `section_after_sentence` refer back to?"*

## 2. Fresh Sealed 4-Arm Panel Results (`24` Cases, `8` EN/RU Topics, `k=3` CLI)

| Arm / View | Pos recall (`/8`) | Control silence (`/8`) | Expert silence (`/8`) | Harmful cuts (`/24` per pass) | Helpful share | Cost / pass |
|---|---:|---:|---:|---:|---:|---:|
| **BEFORE `#398` (whole CLI, `k=3`)** | `5.00 ± 0.00` | `5.00 ± 1.00` | `7.00 ± 0.00` | **`2.00 ± 1.00`** | `36.7% ± 7.7%` | `$0.0192` |
| **BEFORE `#398` (`RED001` only, `k=3`)** | `5.00 ± 0.00` | `6.67 ± 0.58` | `8.00 ± 0.00` | **`2.00 ± 1.00`** | `72.4% ± 10.5%` | (same) |
| **AFTER `#403` (whole CLI, `k=3`)** | `5.00 ± 0.00` | `4.67 ± 0.58` | `7.00 ± 0.00` | **`1.33 ± 0.58`** | `41.9% ± 3.5%` | `$0.0185` |
| **AFTER `#403` (`RED001` only, `k=3`)** | `5.00 ± 0.00` | `7.00 ± 0.00` | `8.00 ± 0.00` | **`1.33 ± 0.58`** | `79.4% ± 6.9%` | (same) |
| Standalone `gpt-6-astra` (low, `k=1`) | `8 / 8` | `2 / 8` | `0 / 8` | `2` (22 edits) | `36.4%` | `$0.2497` |
| Standalone `gpt-6-luna` (low, `k=1`) | `7 / 8` | `0 / 8` | `0 / 8` | `3` (24 edits) | `29.2%` | `$0.0032` |

- Unscored `#385` provenance replay (`ru-cal-lookup__control__target` L9): both `#398` and `#403` achieved **`0/3` harmful cuts** (`adds_no_information = 0.02–0.35`), **yet `deletion_loses_nothing` STILL scored `1.00` on every single run** in both arms!

## 3. Why Harmful Cuts Remain & Why `RED001` Moves to Default `info`

- On the fresh narrow-goal panel (`ru-del-luggage__v1__target` L5 stowage instruction, `en-del-extinguisher__v1__target` L7 mounting instruction), **`deletion_loses_nothing` STILL scored `1.00` on every harmful cut** and `adds_no_information` scored `0.66–0.96` whenever Stage 2 argued a concrete sentence was off a narrow reader goal.
- Double-negation Decisions API predicates (*"lose no ..."* / *"adds no ..."*) conditioned on `reader.goal` + Stage 2's deletion rationale cannot guarantee `0` harmful cuts across arbitrary narrow-goal readers.
- Per the `#382`/`#398`/`#403` decision matrix (*"Harmful cuts remain: set `RED001` default severity to `info`. Do not disable `RED001`"*):
  1. **Reverted** the `deletion_loses_nothing` predicate change in `src/brainlint/reader_decider.py` (no recording churn).
  2. **Lowered `RED001` default severity from `warning` to `info`** in `src/brainlint/rules/__init__.py` and `src/brainlint/defaults.yaml` while keeping `RED001` enabled (`enabled: true`).
