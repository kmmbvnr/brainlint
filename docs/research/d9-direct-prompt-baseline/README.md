# Direct Whole-Document LLM Prompts vs `decide-v7` on Real D9 Corpus

> **Status**: Direct apples-to-apples benchmark on all 12 real EN/RU D9 documents (`34` QA marks, `32` rule-labeled) scored with the exact `qa/reports/d9-evaluation/score.py` `measure()` function. Live spend: **`$1.3405`** (`direct_luna_5rules` `$0.0071` + `direct_astra_5rules` `$0.6556` + `direct_astra_11rules` `$0.6779`). `decide-v7` cost/latency from `#412` (`$0.4918`, `446.2s` mean across 2 fresh uncached D9 runs).

## 1. Head-to-Head Results (12 Real D9 Documents)

| Arm | Model / Architecture | Exact (`rule+line` / 32) | Overlaps (`/ 34`) | Docs hit (`/ 12`) | Total warnings | Signal-to-noise (`overlaps / warnings`) | Total cost (12 docs) | Cost / doc | Wall latency (12 docs, 4 workers) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`decide_v7`** | Iterative 3-stage `gpt-6-luna` (committed `#381`, `#412` 3-run range in parens) | `15/32` (`12..16`) | `16/34` (`12..19`) | `9/12` (`9..10`) | **`125`** (`110..125`) | `12.8%` (`0.128`) | `$0.4918` | `$0.0410` | `446.2s` (`7m 26s`) |
| **`direct_luna_5rules`** | 1 call/doc `gpt-6-luna` (`low`), 5 active rules | `4/32` | `3/34` | `4/12` | `17` | `17.6%` (`0.176`) | **`$0.0071`** (`69×` cheaper) | `$0.0006` | **`19.2s`** (`23×` faster) |
| **`direct_astra_5rules`** | 1 call/doc `gpt-6-astra` (`low`), 5 active rules | **`15/32`** | **`15/34`** | **`10/12`** | **`52`** (`-58.4%`) | **`28.8%`** (`2.25×`) | `$0.6556` (`1.33×`) | `$0.0546` | **`38.9s`** (`11.5×` faster) |
| **`direct_astra_11rules`** | 1 call/doc `gpt-6-astra` (`low`), all 11 rules | **`15/32`** | **`15/34`** | **`10/12`** | **`46`** (`-63.2%`) | **`32.6%`** (`2.55×`) | `$0.6779` (`1.38×`) | `$0.0565` | **`37.5s`** (`11.9×` faster) |

## 2. Per-Rule Breakdown (`exact` / `overlap` / `warnings emitted`)

D9 ground-truth mark distribution (`34` total): `LOD003: 19`, `RED002: 6`, `LOD002: 3`, `LOD001: 2`, `none: 2`, `RED001: 1`, `REF001: 1`.

| Arm | `LOD003` (19 marks) | `LOD002` (3) | `LOD001` (2) | `REF001` (1) | `RED001` (1) | `RED002` (6) | `MIS001` (0) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`decide_v7`** | `15 ex / 14 ov / 110 w` | `0 ex / 1 ov / 0 w` | `0 ex / 1 ov / 0 w` | `0 ex / 0 ov / 2 w` | `0 / 0 / 0` | *(off)* | `0 / 0 / 13 w` |
| **`direct_luna_5rules`** | `4 ex / 3 ov / 13 w` | `0 / 0 / 0` | *(off)* | `0 / 0 / 1 w` | `0 / 0 / 0` | *(off)* | `0 / 0 / 3 w` |
| **`direct_astra_5rules`** | `15 ex / 14 ov / 46 w` | `0 / 0 / 1 w` | `0 ex / 1 ov / 0 w` | `0 / 0 / 2 w` | `0 / 0 / 0` | *(off)* | `0 / 0 / 3 w` |
| **`direct_astra_11rules`** | `15 ex / 14 ov / 40 w` | `0 / 0 / 0` | `0 ex / 1 ov / 1 w` | `0 / 0 / 1 w` | `0 / 0 / 0` | **`0 / 0 / 0`** | `0 / 0 / 4 w` |

## 3. Mark-by-Mark Exclusivity (`decide_v7` vs `direct_astra_5rules`)

- **Caught by BOTH (`11` marks)**: `airlint-reviewer-en-astra` m1/m2/m3, `airlint-reviewer-en-luna` m1/m2/m3, `airlint-reviewer-en-terra` m3, `airlint-reviewer-ru-luna` m4, `brainlint-reviewer-en-terra` m2, `brainlint-reviewer-ru-astra` m1, `tutorial-tls-handshake-ru-luna` m1.
- **Caught ONLY by iterative `decide_v7` (`5` marks)**:
  - `airlint-reviewer-en-terra#m2:LOD003@L87`
  - `airlint-reviewer-ru-luna#m3:LOD003@L50`
  - `brainlint-reviewer-ru-luna#m3:LOD003@L78`
  - `brainlint-reviewer-ru-terra#m2:LOD002@L27`
  - `brainlint-reviewer-ru-terra#m3:LOD003@L31`
- **Caught ONLY by direct `gpt-6-astra` (`4` marks)**:
  - `airlint-reviewer-ru-luna#m2:LOD003@L65`
  - `airlint-reviewer-ru-luna#m5:LOD003@L98`
  - `brainlint-reviewer-ru-terra#m1:LOD003@L25`
  - `tutorial-event-loop-en-terra#m1:LOD003@L43`
- **Union (`decide_v7 ∪ direct_astra_5rules`)**: **`20/34` overlaps (`11/12` docs hit)**.

## 4. Strategic Conclusions for Brainlint v1.0

1. **Iteration rescues weak/fast models (`gpt-6-luna`), NOT strong whole-document models (`gpt-6-astra`).**
   - On `gpt-6-luna`, a direct whole-doc prompt collapses to `4/32` exact / `3/34` overlaps (`4/12` docs), whereas iterating sentence-by-sentence (`decide-v7`) lifts `gpt-6-luna` to `15/32` exact / `16/34` overlaps (`9/12` docs).
   - **However**, because `decide-v7` runs hundreds of `gpt-6-luna` calls per document (`$0.49` total, `446s`), a **single whole-document call to `gpt-6-astra`** (`$0.66–$0.68`, `37.5–38.9s`) matches `decide-v7`'s recall (`15/32` exact, `15/34` overlaps, `10/12` docs) while cutting warning noise by **`-58%` to `-63%`** (`46–52` vs `125` warnings, `2.5×` higher signal-to-noise) and running **`11.5×–11.9×` faster**!
2. **Where iterative prefix-blind reading STILL has a real structural edge**:
   - **Curse-of-knowledge / late-explanation blind spots on long docs**: `decide-v7` caught `5` real D9 marks (including `LOD002@L27` on `brainlint-reviewer-ru-terra`) that whole-doc `gpt-6-astra` glossed over.
   - **Expert & clean-control restraint**: on short sealed panels (`#359`, `#376`, `#382`, `#387`, `#409`, `#411`), `decide-v7` holds **`100%` expert silence** vs `0%–50%` for standalone `gpt-6-astra`.
3. **Where NEITHER single-prompt Astra NOR `decide-v7` works yet**:
   - **`RED002` (`0/6` on D9 even in `direct_astra_11rules`)**, **`LOD002` (`0/3` exact)**, **`REF001` (`0/1`)**, **`RED001` (`0/1`)**. Putting 11 rules into one generic whole-doc prompt does NOT magically wake up `RED002`/`QUD`/`MEM`/`RED001` — specialized rule-family passes (comparative deletion for `RED001`, section-level editorial pass for `RED002`/`QUD001`/`QUD002`, strong-model single-pass or cheap-screen + strong-judge for `LOD003`/`LOD002`) are required in v1.0.

## Artifacts

- Runner: [`run_eval.py`](run_eval.py)
- Full raw findings & scores: [`results.json`](results.json)
