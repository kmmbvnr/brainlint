# #397 Step 0 Study: Offline Hypothesis Test for Graded `LunaDecider` Reader State — NO-GO (`$0.00` Live Spend)

> **Status: AI-adjudicated, pending human validation.** A human validation pass is a later step and is not part of Step 0.

**Issue**: [#397](https://github.com/kmmbvnr/brainlint/issues/397) · **Decision**: **NO-GO (stop after Step 0; do not build a per-sentence learning pass for `LOD003` noise)** · **Recorded baseline**: current `main` (`67b5af3`, `decide-v7` + `#395` `table_row`) · **Pre-run SHA-256 lock**: [`step0-pre-run.sha256`](step0-pre-run.sha256) · **Live OpenAI API spend**: **`$0.00`** (100% offline replay of `#381` archives + two independent blind subscription research adjudicators on `pro` and `flash`).

---

## 1. Go / No-Go Verdict

The `#397` Step 0 gate required **≥ 30%** of genuine `LOD003` false positives to be explained by **"introduced earlier in the text, but missing from `taught_so_far` at the time of the flag"**.

**Measured result: NO-GO on every corpus and under every sensitivity bound.**

| Corpus | Blind agreement (`is_genuine_fp` / `intro_timing`) | Agreed genuine FPs | Substantive earlier intro, not in `taught` | Any earlier mention (incl. `named_only`), agreed | Union upper bound (either adjudicator) | Earlier intro where Stage 2 was skipped |
|---|---|---:|---:|---:|---:|---:|
| **Goldens (`N=23` from `#390`)** | `23/23` (`κ=1.000`) / `23/23` (`κ=1.000`) | `17` | **`1 / 17` (`5.9%`)** | `1 / 17` (`5.9%`) | `1 / 17` (`5.9%`) | **`0 / 17` (`0.0%`)** |
| **D9 active on `main` post-`#395` (`N=24`)** | `23/24` (`κ=0.909`) / `21/24` (`κ=0.821`) | `15` | **`1 / 15` (`6.7%`)** | `2 / 15` (`13.3%`) | `3 / 15` (`20.0%`) | **`0 / 15` (`0.0%`)** |
| **D9 full `#390` sample (`N=30`)** | `29/30` (`κ=0.927`) / `27/30` (`κ=0.860`) | `19` | **`2 / 19` (`10.5%`)** | `3 / 19` (`15.8%`) | `4 / 19` (`21.1%`) | **`1 / 19` (`5.3%`)** |

*Note: `6` of the `30` `#390` D9 `LOD003` warnings (`D03`, `D08`, `D18`, `D21`, `D23`, `D27`) were already eliminated by `#395`'s horizontal `table_row` context on current `main`.*

---

## 2. Where Genuine `LOD003` FPs Actually Come From

Instead of missed earlier-sentence learning, **80%–94%** of agreed genuine `LOD003` false positives come from **non-terms** and **same-sentence inline explanations** (neither of which a cross-sentence reader-state pass can fix):

| Agreed genuine FP breakdown | Goldens (`N=17`) | D9 active post-`#395` (`N=15`) | D9 full `#390` (`N=19`) |
|---|---:|---:|---:|
| **`not_a_term`** (everyday phrases, clauses, UI labels, standard dev words) | **`9` (`52.9%`)** | **`8` (`53.3%`)** | **`9` (`47.4%`)** |
| **`same_sentence`** (glossed inline or in the same table row) | **`7` (`41.2%`)** | **`3` (`20.0%`)** | **`5` (`26.3%`)** |
| **`earlier_sentence`** (agreed by both adjudicators) | **`1` (`5.9%`)** | **`2` (`13.3%`)** | **`3` (`15.8%`)** |
| Disagreed (`not_a_term` vs `same_sentence`, or `earlier` vs `same_sentence`) | `0` (`0.0%`) | `2` (`13.3%`) | `2` (`10.5%`) |

---

## 3. Recording Trace of Every `earlier_sentence` Row (`#381` Archives)

Inspecting the exact offline Stage 2 recordings in [`step0-trace.json`](step0-trace.json) for all 5 rows flagged as `earlier_sentence` by either adjudicator further refutes the "Stage 1 skipped the introducing sentence" mechanism:

| Row | Doc / Case | Active on `main`? | Quote | Intro `sid` (line) | How (`pro` / `flash`) | Stage 2 ran on intro `sid`? | `taught_terms` emitted on intro `sid` | `explicit_unknown` at flag |
|---|---|---|---|---|---|---|---|---|
| **G05** | `en-08-unmotivated` | Yes | `half-written data page` | `s1` (L3) | `defined` / `defined` | **Yes** | `[]` | `["half-written data page"]` |
| **D07** | `airlint-reviewer-en-luna` | Yes | `simulated tank` | `s38` (L72) | `named_only` / `named_only` | **Yes** | `[]` | `[]` |
| **D14** | `airlint-reviewer-en-terra` | Yes | `neutral-speech tank` | `s50` (L91) | `role_described` / `role_described` | **Yes** | `["phoneme"]` | `[]` |
| **D27** | `brainlint-reviewer-ru-terra` | **No** (gone post-`#395`) | `маскирование` | `s60`/`s63` (L83/85) | `role_described` / `role_described` | **No** | `[]` | `[]` |
| **D29** | `tutorial-event-loop-en-terra` | Yes | `coroutine object` | `s7` (L42) | `named_only` / (`same_sentence`) | **Yes** | `[]` | `[]` |

- Even on the rare `earlier_sentence` cases (`1/17` golden, `1/15` active D9 substantive), Stage 2 **actually executed** on the introducing sentence in **`4/5`** cases (`100%` of active cases: `G05`, `D07`, `D14`, `D29`). The only case where Stage 1 skipped Stage 2 (`D27`, `маскирование`) is already eliminated on current `main`.
- Furthermore, in `G05`, `D07`, and `D14`, the flagged surface form (`half-written data page`, `simulated tank`, `neutral-speech tank`) is a modified/anaphoric variant of the earlier phrase (`data page`, `leaky air tank`) rather than an exact string miss.

---

## 4. Conclusion

1. **NO-GO confirmed at `$0.00` live spend**: The hypothesis that missing per-sentence `taught` state drives `LOD003` noise explains only **`5.9%` (`1/17`)** of genuine golden `LOD003` FPs and **`6.7%` (`1/15`)** of active D9 genuine `LOD003` FPs (`10.5%` on pre-`#395` D9) — far below the `≥ 30%` Step 0 threshold.
2. Adding an extra per-sentence LLM learning call (`+1` API call per sentence across every document, doubling latency and cost) is therefore **not justified** for `LOD003` precision. Per the `#397` acceptance criteria (*"Otherwise publish the negative result and stop"*), we publish this Step 0 study and close `#397` without production code changes.

*Artifacts*: [`step0_extract.py`](step0_extract.py), [`step0_analyze.py`](step0_analyze.py), [`step0-adjudicator-prompt.md`](step0-adjudicator-prompt.md), [`step0-blind-pack.json`](step0-blind-pack.json), [`step0-pre-run.sha256`](step0-pre-run.sha256), [`step0-adjudication-pro.json`](step0-adjudication-pro.json), [`step0-adjudication-flash.json`](step0-adjudication-flash.json), [`step0-trace.json`](step0-trace.json), [`step0-summary.json`](step0-summary.json).
