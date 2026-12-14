# Does section-by-section chunked CLI orchestration improve review on long guides?

[Decision #473](https://github.com/kmmbvnr/brainlint/issues/473) · [Concept tracker #422](https://github.com/kmmbvnr/brainlint/issues/422) · [Frozen protocol](protocol.md) · [Sources and licenses](sources.md) · [Full tables](tables.md) · [Offline CLI](chunk473.py)

## Verdict

**Keep this prototype out of v1.** It missed the recall target and produced one jointly harmful instruction. Only C was told “Most sections need no findings.” It also used narrower rules than A. No arm asked the ordinary question section by section. The study cannot separate the effects of the prompt, the rules and the section boundaries.

### Which needs did the methods find?

| Method | Terms / 12 | Missing steps / 54 | Targeted / 66 | Other / 27 | Disputed / 15 | Messages | Useful |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · ordinary, whole guide | 1 | 22 | 23 | 20 | 9 | 241 | 57% |
| B · rules, whole guide | 0 | 23 | 23 | 11 | 9 | 134 | 77% |
| C · rules, sections | 2 | 16 | 18 | 14 | 9 | 77 | 82% |

A and B each found 23 of 66 opportunities involving terms or missing steps. B returned 44% fewer messages. Equal totals can cover different needs. Both methods rarely identified terms. All nine net hits lost by B came from the other category. B had a higher useful fraction but delivered fewer useful actions overall (103 vs 138).

Counts repeat 36 shared marks three times. The targeted column sums terms and steps. The [breakdown](tables.md#needs-by-type-and-position) counts opportunities, while mean recall gives each guide equal weight.

- **`C − A` (Chunked CLI vs ordinary whole-doc prompt):** **`−16.20` percentage points** in mean equal-weight document recall (paired 95% CI **`−26.62` to `−5.79`**; `1` win, `2` ties, `5` losses).
- **`C − B` (Chunked CLI vs structured whole-doc prompt):** **`+0.06` percentage points** (paired 95% CI **`−7.75` to `+8.85`**; `1` win, `4` ties, `3` losses).
- **`B − A` (Structured vs ordinary whole-doc prompt):** **`−16.26` percentage points** (paired 95% CI **`−33.51` to `−0.23`**; `3` wins, `1` tie, `4` losses).
- **Safety gate:** Arm C produced **1 jointly confirmed harmful action** (`ru4` run 2, line 301), whereas Arm B produced **0** (`harm = 0`, `OneHarm = 2`) and Arm A produced **3** (`OneHarm = 18`).

| Method (`claude-sonnet-5-5`, `--effort low`, 24 runs each) | Completed | Alerts | Correct dx | Useful actions | Useful% | Joint harm | OneHarm | Shared hits / 108 | Exact line | Mean recall | Cost (USD) | Worker seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **A** Ordinary whole-doc prompt | 24/24 | 241 | 148 | 138 | 57.26% | 3 | 18 | **52** | **39** | **53.12%** | $2.33 | 484s |
| **B** Structured whole-doc prompt | 24/24 | 134 | 104 | 103 | 76.87% | **0** | 2 | 43 | 31 | 36.86% | $2.42 | 551s |
| **C** Section-chunked CLI (`chunk473.py`) | 24/24 | **77** | 64 | 63 | **81.82%** | 1 | **0** | 41 | 34 | 36.92% | $3.29 | 617s |

## What the prototype missed

1. **The prototype had no overall recall gain on the two longest English guides.**
   Even on the two longest English guides (`en3` Celery `1,505` lines / `12` chunks; `en4` pytest `1,966` lines / `15` chunks), chunking tied or trailed one-shot reading (`en3`: A `6/12`, B `2/12`, C `2/12`; `en4`: A `8/24`, B `9/24`, C `8/24`). Across all 36 shared marked needs (`108` opportunities), 14 locations were missed `0/3` by **all three arms** (`en2@564/673`, `en3@1112`, `en4@505/747/887/1046/1927`, `ru3@26/164`, `ru4@295/305/541`, etc.).
2. **The prototype returned fewer messages and had particularly low recall in English.**
   Arm C produced only `77` alerts total (`3.2`/reading, including two empty runs on `en1`) versus `134` for B (`5.6`/reading) and `241` for A (`10.0`/reading). In English specifically, Arm C emitted only `26` alerts across 12 readings (`2.2`/reading) and fell to `14.58%` recall (`11/54`) versus `39.58%` (`20/54`) for A and `21.88%` (`15/54`) for B.
   In Russian, Arm C actually edged Arm B (`59.26%` vs `51.85%`, `30/54` vs `28/54`, and `26` exact first-line matches vs `22` for B and `24` for A), including `ru1` (`7/9` vs `4/9` for B) and `ru4@90` (`2/3` vs `0/3` for both A and B) — yet it still trailed ordinary whole-document Arm A (`66.67%`, `32/54`).
3. **Blind prefix reading can catch real forward-deferred stumbles, and also recommend premature edits.**
   Arm C's single jointly harmful suggestion (`ru4` run 2, line 301) caught a genuine caching pitfall around `useList(model.$messages, ...)` closing over `messageDeleting` that the Effector tutorial deliberately reveals and fixes 330 lines later (`L630–647`). Because Arm C could not see the later section, it advised inserting `keys: [messageDeleting]` prematurely at line 301 (which `gpt-6-astra` flagged as breaking the tutorial's intended teaching progression, while `gpt-6-luna` flagged the proposed API shape).

## What did work (and what stays useful)

- **Systems reliability and cost of stateful chunked CLI:** Every single Arm C reading (`24/24`) completed cleanly through the MCP stdio bridge (`bridge473.py` → `chunk473.py`) with zero permission denials and zero invalid anchors — including all three 15-chunk `en4` runs (`17` turns, `~$0.21`/run, `32–39s`). Keeping prior chunks verbatim in a single clean session enabled prompt caching (`3.18M` total tokens including cache reads at just `$3.29` for 24 runs, only `1.4×` the cost of one-shot A/B).
- **Precision and noise suppression:** Both structured approaches cut editorial noise dramatically relative to an ordinary prompt — Arm B raised `useful%` from `57.26%` to `76.87%` with **zero** jointly harmful actions (`0` vs `3`), and Arm C pushed `useful%` to **`81.82%`** with `0` needless findings, `0` clean-control alarms, and `0` unilateral harm votes (`OneHarm = 0` vs `18` for A).
- **Anchor validation still adds almost no leverage on its own:** Whole-document Arms A and B had only `3` invalid quotes across `375` total messages (`1/241` for A, `2/134` for B).

## Study limits

- Eight complete open-source guides (`504–1,966` lines, `2,535–6,977` words, `23–62 KB`), four EN and four RU, all fitting comfortably within Sonnet 5.5's context window. Multi-chapter books (`15,000+` words) or cross-file doc sets where a single prompt physically truncates or degrades severely remain untested.
- Both initial readers (`first153`, `first924`) used `gpt-6-astra` with different document orders. Astra also served as one of the two judges alongside `gpt-6-luna`. Shared marks can reflect the same model's blind spots. Agreement provides weaker evidence than independent replication across model families. Marking, matching and judging lack human calibration.
- All 72 readings ran on `claude-sonnet-5-5` at `--effort low`. The 72 runs spanned two Claude Code 5-hour subscription windows (`33` clean runs before the first limit hit, `39` clean runs after reset; `3` mid-session Arm C runs aborted by the subscription limit were removed and retried cleanly after reset, with their `$0.489` burned cost included in the total spend below).
- Retire these eight guides from future selection; use them for offline replay only.

## Input manifests

- [Original manifest](freeze-original.sha256) copied byte for byte from [f318471](https://github.com/kmmbvnr/brainlint/tree/f318471/docs/research/chunked-long), SHA-256 `956a1d3a91acf4c72c5c730a8feb3e8349bb734827c1253919c8b26bba45b72e`. Verify its 24 entries against that commit.
- [Replay manifest](freeze.sha256) for the current files, SHA-256 `2854f7fa3061d0fccf7e1ef8ca5625e3703f1a4b75c7c807c84220171aa2ff23`. After collection Ruff wrapped lines in `chunk473.py` and `study473.py`. The profile read in `chunk473.py` also gained explicit `encoding="utf-8"`. Only those two file hashes changed. The archived prompts, section boundaries and results still replay exactly.

## Cost accounting

| Component | USD |
|---|---:|
| Arm A readings (24 × Sonnet 5.5) | $2.329816 |
| Arm B readings (24 × Sonnet 5.5) | $2.417166 |
| Arm C chunked CLI readings (24 × Sonnet 5.5) | $3.292644 |
| Burned partial Arm C sessions (3 rate-limit aborts) | $0.489091 |
| OpenAI quota probes | $0.000343 |
| Dual blind first-reader marking (`first153`, `first924`) | $2.901890 |
| Dual blind need-linking (`links153`, `links924`) | $0.853671 |
| Dual masked judging (`gpt-6-luna` + `gpt-6-astra`, 120 packets) | $11.262155 |
| **Total metered spend** | **$23.546776** |

The study used $23.55 of its $30 cap. The $100 study pool had $58.93 left before #474 and #473. Deducting $7.49 for #474 and $23.55 here leaves **$27.89** in #422.

## Offline verification

From this directory with repository dependencies installed:

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c freeze.sha256
python replay473.py
python -m pytest -q .
```
