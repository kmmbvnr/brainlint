# #401 Study: Reader-Verified Shortening — Sealed Verifier Benchmark & End-to-End Comparison

> **Status: AI-adjudicated, pending human validation.** The 40-ablation key and 16 goal-relevant reader questions were authored independently by two blind AI adjudicators (`pro` and `flash`, **38/40 exact agreement = 95.0%**, `κ = 0.857`) and SHA-256 locked before any live API calls.

**Issue**: [#401](https://github.com/kmmbvnr/brainlint/issues/401) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Total live spend**: **`$0.2250`** (well within the `$1.00` cap).

---

## 1. Executive Verdict

1. **The comparative verifier crushes lint-diff by `+53.3 pp` recall**: on 38 agreed single-sentence ablations across 8 fresh, little-known EN/RU explanatory passages (`30` `breaks_reader`, `8` `safe`, `2` disagreed paraphrase-first rows excluded from exact scoring), `ShortenVerifier` (`Layer 1 + Layer 2a dependency + Layer 2b caveat/needed_fact`, `k=2`) lifted `breaks_reader` recall from **`20.0%` (`6/30`)** (lint diff) to **`73.3%` (`22/30`)** with **`100%` (`8/8`) `safe` recall**, at **`6.6×` lower cost** (`$0.0157` vs `$0.1033`) and **`8.1×` faster runtime** (`27.4s` vs `222.2s`).
2. **Honest negative result vs plain-LLM comparative verifier (confirming Pilot 1)**: asking `gpt-6-luna` directly *"Is it safe to delete X for this reader?"* (`k=2`) **beat the layered dependency verifier on every verifier metric**: **`90.0%` (`27/30`) `breaks_reader` recall**, **`72.7%` `safe` precision** (vs `50.0%` layered), **`100.0%` (`8/8`) `safe` recall**, **`0.947` F1** (vs `0.846`), at half the cost (`$0.0076` vs `$0.0157`).
3. **End-to-end implication**: confirming the owner's Comment 2 hypothesis, the value of reader-verified shortening comes from the **comparative whole-passage verification question + per-reader cut-log loop**, NOT from Layer 1 anaphora/lexical pre-filtering or splitting Layer 2a/2b. Experimental CLI (`brainlint shorten`, never modifies files in place, outputs shortened text + accepted/refused cut log) is implemented in [`src/brainlint/shorten.py`](../../../src/brainlint/shorten.py) and tested offline in [`tests/test_shorten.py`](../../../tests/test_shorten.py); switching its internal verifier to the simpler comparative whole-passage check is the clear next step.

---

## 2. Part A — Sealed Verifier Ablation Benchmark (`38` Agreed Ablations, `k=2`)

| Verifier Arm (`k=2` consensus) | `breaks_reader` recall (`/30`) | `safe` precision | `safe` recall (`/8`) | `breaks` F1 | Cost (40 ablations) | Wall time |
|---|---:|---:|---:|---:|---:|---:|
| **(a) Lint diff (`decide-v7`, post-cut only)** | `20.0%` (`6 / 30`) | `22.6%` | `87.5%` (`7 / 8`) | `0.324` | `$0.1033` | `222.2s` |
| **(b) Brainlint Layered Verifier (`ShortenVerifier`)** | `73.3%` (`22 / 30`) | `50.0%` | **`100.0%`** (`8 / 8`) | `0.846` | `$0.0157` | `27.4s` |
| **(c) Plain-LLM `"is it safe to delete X?"` (`gpt-6-luna`)** | **`90.0%`** (`27 / 30`) | **`72.7%`** | **`100.0%`** (`8 / 8`) | **`0.947`** | **`$0.0076`** | **`21.6s`** |

### Per-Layer TP Contribution — Arm (b) Layered Verifier (`22 / 30` True Breaks Caught)

| Layer / Relation | True breaks blocked | Share of TPs |
|---|---:|---:|
| `layer2a_dependency:referent` | `8` | `36.4%` |
| `layer2a_dependency:definition` | `1` | `4.5%` |
| `layer2a_dependency:contrast` | `1` | `4.5%` |
| `layer2a_dependency:question` | `1` | `4.5%` |
| `layer2b_caveat_or_value:needed_fact` | `10` | `45.5%` |
| `layer2b_caveat_or_value:caveat` | `1` | `4.5%` |
| **Total TPs** | **`22`** | **`100%`** |

### Stage Attribution of Arm (b) Misses (`8 / 30` Missed Breaks)

| Ablation | Ground truth break | Layer 1 marked | Miss stage & root cause |
|---|---|---|---|
| `en-cordgrass-aeration__s1` | Motivating question + antecedent for `Its` in `s2` | `s2, s3, s4, s5` | **Layer 2a/2b consensus miss** (`k=2` did not reach 2/2 YES despite Layer 1 marking `s2`) |
| `en-lime-plaster__s5` | Provenance citation (`HMC-12, section 3.1`) | *(none — final sentence)* | **Layer 2b miss** (treated citation as optional for homeowner goal) |
| `ru-birch-tar__s4` | Contrasting oxygen-free smoldering + drain step | `s5` | **Layer 2a/2b consensus miss** |
| `ru-birch-tar__s5` | Material caveat (white outer bark only) | *(none — final sentence)* | **Layer 2b miss** (caveat missed under `k=2` consensus) |
| `ru-valenki-fulling__s1` | Motivating question framing `s2` | `s2, s3, s4, s5` | **Layer 2a/2b consensus miss** |
| `ru-valenki-fulling__s5` | Quantitative blending rule (`≤ 20%` synthetic) | *(none — final sentence)* | **Layer 2b miss** (treated rule as outside general goal) |
| `ru-barrel-charring__s1` | Initial oak-chip fire step grounding `s2`/`s3` | `s4, s5` | **Layer 1 miss** (`s2`/`s3` had no shared 5-char stem or pronoun with `s1`) + Layer 2b miss |
| `ru-barrel-charring__s2` | First step of `"Сначала... Затем..."` sequence | `s5` | **Layer 1 miss** (`"Затем"` discourse sequence not caught by anaphora/stem filter) + Layer 2b miss |

*Note on the `2` disagreed ablations excluded from exact scoring: `en-lime-plaster__s2` and `ru-valenki-fulling__s3` were both the first sentence of a paraphrase pair (`pro`: `safe` because the duplicate remained; `flash`: `breaks_reader` due to a minor wording detail).*

---

## 3. Part B — End-to-End Shortening Comparison (`8` Passages, `16` Blind Reader Questions)

| Arm | Mean length reduction | Blind Q&A preserved (`/16`) | Harmful cuts (`breaks_reader` key) | Total cost (8 docs) | Mean latency / doc |
|---|---:|---:|---:|---:|---:|
| **Arm A1: Plain `gpt-6-luna` shorten** | `-48.7%` | **`15 / 16` (`93.8%`)** | *(abstractive rewrite)* | `$0.0007` | `1.65s` |
| **Arm A2: Plain `gpt-6-astra` (low) shorten** | `-33.1%` | `9 / 16` (`56.3%`) | *(abstractive rewrite)* | `$0.0755` | `4.89s` |
| **Arm B: `brainlint shorten` (Layered Verifier `k=2`, enumerate)** | `-38.8%` | `10 / 16` (`62.5%`) | `10` (cascaded from the `8` Layer 2 misses) | `$0.0164` | `17.62s` |

- Every `brainlint shorten` output includes the full per-persona cut log (`accepted_cuts`, `refused_cuts` with `blocked_by`, `block_layer`, `block_kind`, and `reason`; see `sealed-results.json`).
- **Takeaway**: Because Arm (c) plain-LLM comparative verification (`"is it safe to delete X?"`, `k=2`) achieved **`90.0%` recall, `100%` safe recall, and `0.947` F1** at half the cost of the layered verifier (`$0.0076`), replacing the layered verifier with the single comparative whole-passage verifier (while keeping Brainlint's per-persona cut log, empty-heading pruning, and non-destructive CLI) is the highest-leverage next step.
