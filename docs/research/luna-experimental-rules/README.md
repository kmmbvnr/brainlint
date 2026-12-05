# Experimental Rules Evaluation under `LunaDecider` (#360)

**Decision:** Promote **`REF001`** (dangling-reference) and **`RED001`** (redundant / empty filler) to enabled by default alongside `LOD002`, `LOD003`, and `MIS001`. Keep **`RED002`**, **`QUD002`**, **`QUD003`**, **`LOD001`**, **`QUD001`**, and **`MEM001`** opt-in experimental (`enabled: false`).

## What changed in `LunaDecider`

1. **Per-reader `QUD002` / `QUD003` (#315)**: Implemented in `LunaDecider._finalize_questions()`, evaluating explicit `?` sentences and question-headings per persona using batched Decisions API predicates (`question_needs_answer`, `unanswered_in_section`) so experts who already know the answer or rhetorical/deferred questions stay silent.
2. **Dedicated Stage 3 relevance gate for `RED001` / `RED002`**: Fixed a Stage 3 wording bug where the comprehension-barrier predicates (`not_already_covered`) rejected every `RED001`/`RED002` candidate (0/2 before fix → 2/2 after fix).

## Benchmark table (all 8 experimental rules)

- **Part A:** Fresh EN + RU positive/control pairs per rule (2 positives, 2 controls per rule; pre-locked [pre-run.sha256](pre-run.sha256)).
- **Part B:** Real-world D9 stress test on 4 complete AI-written documents (~390 sentences: `airlint-reviewer-en-terra`, `airlint-reviewer-ru-luna`, `brainlint-reviewer-en-terra`, `tutorial-tls-handshake-ru-luna`) for Part A winners (`2/2` target recall and `2/2` target control silence).

| Rule | Name | Part A Pos (/2) | Part A Target Ctrl Sil (/2) | Part B D9 Target Warns (4 docs) | Decision |
|---|---|---:|---:|---:|---|
| **`REF001`** | dangling-reference | **2/2** | **2/2** | **0 false warnings** | **Promote to default** |
| **`RED001`** | redundant / empty filler | **2/2** | **2/2** | **0 false warnings** | **Promote to default** |
| `RED002` | off-goal | 2/2 | 2/2 | 9 false warnings on TLS tutorial | Keep opt-in experimental |
| `QUD002` | unanswered-question | 2/2 | 1/2 | — | Keep opt-in experimental |
| `QUD003` | open-question-overload | 1/2 | 2/2 | — | Keep opt-in experimental |
| `LOD001` | overload | 1/2 | 2/2 | — | Keep opt-in experimental |
| `QUD001` | unmotivated | 0/2 | 2/2 | — | Keep opt-in experimental |
| `MEM001` | cold-reference | 0/2 | 2/2 | — | Keep opt-in experimental |

## Artifacts

- [panel.json](panel.json) · [pre-run.sha256](pre-run.sha256) · [run_eval.py](run_eval.py) · [eval-results.json](eval-results.json)
