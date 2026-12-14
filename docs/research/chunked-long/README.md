# Does section-by-section chunked CLI orchestration improve review on long guides?

[Decision #473](https://github.com/kmmbvnr/brainlint/issues/473) · [Concept tracker #422](https://github.com/kmmbvnr/brainlint/issues/422) · [Frozen protocol](protocol.md) · [Sources and licenses](sources.md) · [Full tables](tables.md) · [Offline CLI](chunk473.py)

## Verdict

**Do not build the chunked CLI as a v1 recall engine.** Section-by-section chunked orchestration on `504–1,966` line guides (`2,535–6,977` words) worked reliably at the systems level (`24/24` completion across `213` turns, zero invalid anchors, `81.82%` useful share, zero needless findings, zero clean-control alarms, and only `1.4×` the cost of a single whole-document call thanks to prompt caching). However, it **failed the recall and zero-harm gates**:

- **`C − A` (Chunked CLI vs ordinary whole-doc prompt):** **`−16.20` percentage points** in mean equal-weight document recall (paired 95% CI **`−26.62` to `−5.79`**; `1` win, `2` ties, `5` losses).
- **`C − B` (Chunked CLI vs structured whole-doc prompt):** **`+0.06` percentage points** (paired 95% CI **`−7.75` to `+8.85`**; `1` win, `4` ties, `3` losses — a dead tie).
- **`B − A` (Structured vs ordinary whole-doc prompt):** **`−16.26` percentage points** (paired 95% CI **`−33.51` to `−0.23`**; `3` wins, `1` tie, `4` losses).
- **Safety gate:** Arm C produced **1 jointly confirmed harmful action** (`ru4` run 2, line 301), whereas Arm B produced **0** (`harm = 0`, `OneHarm = 2`) and Arm A produced **3** (`OneHarm = 18`).

| Method (`claude-sonnet-5-5`, `--effort low`, 24 runs each) | Completed | Alerts | Correct dx | Useful actions | Useful% | Joint harm | OneHarm | Shared hits / 108 | Exact line | Mean recall | Cost (USD) | Worker seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **A** Ordinary whole-doc prompt | 24/24 | 241 | 148 | 138 | 57.26% | 3 | 18 | **52** | **39** | **53.12%** | $2.33 | 484s |
| **B** Structured whole-doc prompt | 24/24 | 134 | 104 | 103 | 76.87% | **0** | 2 | 43 | 31 | 36.86% | $2.42 | 551s |
| **C** Section-chunked CLI (`chunk473.py`) | 24/24 | **77** | 64 | 63 | **81.82%** | 1 | **0** | 41 | 34 | 36.92% | $3.29 | 617s |

## Why chunking did not raise recall

1. **Breaking long guides into 3–15 sections did not unlock needs that one-shot passes missed.**
   Even on the two longest English guides (`en3` Celery `1,505` lines / `12` chunks; `en4` pytest `1,966` lines / `15` chunks), chunking tied or trailed one-shot reading (`en3`: A `6/12`, B `2/12`, C `2/12`; `en4`: A `8/24`, B `9/24`, C `8/24`). Across all 36 shared marked needs (`108` opportunities), 14 locations were missed `0/3` by **all three arms** (`en2@564/673`, `en3@1112`, `en4@505/747/887/1046/1927`, `ru3@26/164`, `ru4@295/305/541`, etc.). Attention dilution across a `500–2,000` line document was not the primary bottleneck for `claude-sonnet-5-5`.
2. **Explicit `[]` normalization curbed noise strongly, but also under-fired in English.**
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
- Ground-truth marking (`first153`, `first924`), need-linking (`links153`, `links924`), and dual judging (`gpt-6-luna`, `gpt-6-astra`) are AI proxies (cross-family relative to Claude Sonnet 5.5, but uncalibrated against human readers or real author edits).
- All 72 readings ran on `claude-sonnet-5-5` at `--effort low`. The 72 runs spanned two Claude Code 5-hour subscription windows (`33` clean runs before the first limit hit, `39` clean runs after reset; `3` mid-session Arm C runs aborted by the subscription limit were removed and retried cleanly after reset, with their `$0.489` burned cost included in the total spend below).
- Retire these eight guides from future selection; use them for offline replay only.
- Pre-run freeze commit `f318471` (`freeze.sha256` SHA-256 `956a1d3a91acf4c72c5c730a8feb3e8349bb734827c1253919c8b26bba45b72e`) was updated post-run only for Ruff line-wrapping in `chunk473.py` and `study473.py` with zero changes to runtime prompt strings, logic, profiles, sources, or first-reader marks (verified by byte-exact replay of all 72 readings and 120 judge ballots).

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

Total spend `$23.55` stayed within the `$30.00` cap (audited replay sum `$19.30` + `$4.24` pre-study marking/linking/aborts). Reserving `$23.55` leaves `$35.38` of the `#422` `$100` pool.

## Offline verification

From this directory with repository dependencies installed:

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c freeze.sha256
python replay473.py
python -m pytest -q .
```
