# #424 Study: `direct_astra_5rules` (`k=3`) vs `decide-v7` (`#412`) — Blind Utility Adjudication, Expert & Control Restraint, and Hindsight Check

> **Status: AI-adjudicated, pending human validation.** All `169` `run0` warnings from both systems (`125` `decide-v7` + `44` `direct_astra_5rules`) were stripped of system identity, shuffled, SHA-256 locked in [`adjudication-packs.sha256`](adjudication-packs.sha256), and adjudicated blind by two independent AI adjudicators (`pro` and `flash`) under the `#390` `helpful`/`unnecessary`/`harmful` protocol (**`156/169 = 92.3%` exact agreement, Cohen's `κ = 0.8522`**). The `9` exclusive marks from `#419` were likewise adjudicated blind for hindsight / reading-order effects (**`9/9 = 100.0%` exact agreement, `κ = 1.000`**).

**Issue**: [#424](https://github.com/kmmbvnr/brainlint/issues/424) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Adjudication pack lock**: [`adjudication-packs.sha256`](adjudication-packs.sha256) · **Total live spend**: **`$1.7579`** for the final complete run (`$3.0033` cumulative including an earlier run aborted at Step 3 on non-ASCII concept IDs — within the `$4.00` cap).

---

## 1. Executive Conclusion for `#422` (Brainlint v1.0)

*Marked AI-adjudicated, pending human validation.*

1. **On `LOD003` (and `REF001`/`LOD002` on real long docs), the direct whole-document `gpt-6-astra` pass decisively outperforms iterative `decide-v7` across recall stability, utility, noise, harm, speed, and cost:**
   - **Recall & stability (`k = 3`)**: `direct_astra_5rules` matched or edged `decide-v7` on `exact` (**`15.00`** mean `[14..16]` vs `14.33` `[12..16]`), beat it on `docs_hit` (**`10.33`** `[10..11]` vs `9.33` `[9..10]`), and delivered **`3.5×` higher 3-of-3 warning reproducibility** (**`76.5%`** sentence-cell / `80.9%` line-cell vs `21.9%` / `25.8%` for `decide-v7` — flip rate **`23.5%` vs `78.1%`**) at **`11.4×` lower latency** (`39.2s` vs `446.2s`) and comparable or lower cached cost (`$0.30/run` cached, `$0.64/run` cold vs `$0.49/run`).
   - **Blind utility across ALL `169` warnings (`κ = 0.852`)**: `direct_astra_5rules` delivered virtually identical helpful `LOD003` yield (**`38.0` vs `38.5`** helpful warnings across 12 docs, `3.17` vs `3.21`/doc) while cutting unnecessary warnings **`75×`** (**`1.0` vs `75.5`**, `0.08` vs `6.29`/doc) and cutting harmful edits **`100%`** (**`0.0` vs `4.0`**, `0.00` vs `0.33`/doc). Overall helpful share was **`97.7%`** (`43/44` from both `pro` and `flash`) vs **`36.4%`** (`44–47/125`) for `decide-v7`.
   - **Expert restraint on real long docs**: With explicit per-doc expert personas (`overlay = 3` on every concept, same goal, `misconceptions = []`), **both systems tied with `0` comprehension false alarms** (`LOD003`/`LOD002`/`MIS001`/`REF001`) and `2` `RED001` (`info`) remarks across all 12 D9 docs (`10/12` silent each). The `#422` fear that whole-doc Astra collapses on expert personas did **not** reproduce when `explicit_known` and expert stereotypes are supplied cleanly.
   - **Hindsight was NOT the primary driver of `#419`'s exclusive marks**: Only **`1` of the `5`** `decide-v7`-only marks (`brainlint-reviewer-ru-luna#m3:LOD003@L78`, `k=3`: `decide-v7 3/3` vs `Astra 0/3`) was actually explained later in the document (`L139, L143, L171`); the other `4/5` (and `4/4` Astra-only marks) were `not_hindsight_other` (`9/9` blind `pro`/`flash` agreement).
2. **Where iterative `decide-v7` STILL retains a measurable edge (uncertainty noted):**
   - **`MIS001` recall on real D9 docs**: `decide-v7` surfaced **`7.0` helpful `MIS001`** warnings (mean of `pro`/`flash`, alongside `5.0` unnecessary and `1.0` harmful) vs **`2.0` helpful `MIS001`** (`0` unnecessary, `0` harmful) for `direct_astra_5rules` (`+5.0` helpful misconception catches, though at `54%` precision). Explicit per-sentence tracking of `active_misconceptions` remains valuable for `MIS001` (or `MIS001` needs a dedicated prompt/pass if moved to Astra).
   - **Short clean-control restraint on `LOD002`**: On 8 short sealed clean controls reused from `#409` and `#411`, `decide-v7` emitted **`1` false alarm** (`7/8 = 87.5%` silent, `1` `LOD003`) vs **`3` false alarms** for `direct_astra_5rules` (`6/8 = 75.0%` silent, all `3` `LOD002`, `0` `LOD003`/`MIS001`/`REF001`/`RED001`).
   - **Residual uncertainty**: All utility and hindsight labels are AI-adjudicated (`pro` + `flash`, `κ = 0.852`) and pending human validation; `LOD002` (`1` emitted), `REF001` (`2` emitted), and `RED001` (`0` emitted on primary D9) remain low-N on D9.

---

## 2. Step 1 — `k = 3` Comparison & `#412` Flip Rates (12 Real D9 Documents)

`decide-v7` replays the three committed `#412` archives (`run0` = `tests/fixtures/luna_gate/d9.tar.gz`, `run1`/`run2` = `docs/research/recording-noise/run{1,2}-d9.tar.gz`) offline. `direct_astra_5rules` ran `3` fresh live passes with `4` workers.

| Metric (12 D9 docs, `k = 3`) | `decide-v7` (mean; `[min..max]`, per-run) | `direct_astra_5rules` (mean; `[min..max]`, per-run) |
|---|---:|---:|
| **Exact (`rule+line` / 32)** | `14.33` (`[12..16]`: `15, 12, 16`) | **`15.00`** (`[14..16]`: `14, 16, 15`) |
| **Overlaps (`/ 34`)** | **`15.67`** (`[12..19]`: `16, 12, 19`) | `15.00` (`[14..16]`: `14, 16, 15`) |
| **Docs hit (`/ 12`)** | `9.33` (`[9..10]`: `9, 9, 10`) | **`10.33`** (`[10..11]`: `10, 11, 10`) |
| **Total warnings** | `117.0` (`[110..125]`: `125, 110, 116`) | **`45.3`** (`[44..46]`: `44, 46, 46`, **`-61.3%`**) |
| **Signal-to-noise (`ov / w`)** | `13.4%` (`12.8%, 10.9%, 16.4%`) | **`33.1%`** (`31.8%, 34.8%, 32.6%`, **`2.47×`**) |
| **Sentence-cell flip rate (`#412` method)** | `78.1%` (`164/210` flip; `21.9%` 3-of-3) | **`23.5%`** (`12/51` flip; **`76.5%` 3-of-3**) |
| **Line-cell flip rate** | `74.2%` (`132/178` flip; `25.8%` 3-of-3) | **`19.2%`** (`9/47` flip; **`80.9%` 3-of-3**) |
| **Wall latency (12 docs, 4 workers)** | `446.2s` (`#412` mean) | **`39.2s`** (`39.8s, 38.1s, 39.9s`, **`11.4×` faster**) |
| **Cost per full 12-doc run** | `$0.4918` (`#412` mean) | `$0.3031` cached (`$0.6412` cold) |

---

## 3. Step 2 — Blind Adjudication of All `run0` Warnings (`N = 169`, `κ = 0.8522`)

Instead of sampling a subset, **100% of `run0` warnings from both systems** (`125` `decide-v7` + `44` `direct_astra_5rules` = `169` total, automatically covering `≥ 40`/system AND `100%` of unique warnings) were blinded, shuffled, split into two equal batches (`84` + `85`), and labeled independently by `pro` and `flash` (`156/169 = 92.3%` exact agreement, `κ = 0.8522`).

### Overall System Utility (Across All 12 D9 Documents)

| System (`run0`) | Rater | Total | **Helpful** (`%`, `/doc`) | **Unnecessary** (`%`, `/doc`) | **Harmful** (`%`, `/doc`) |
|---|---|---:|---:|---:|---:|
| **`decide-v7`** | `pro` | `125` | `44` (`35.2%`, `3.67/doc`) | `76` (`60.8%`, `6.33/doc`) | `5` (`4.0%`, `0.42/doc`) |
| **`decide-v7`** | `flash` | `125` | `47` (`37.6%`, `3.92/doc`) | `75` (`60.0%`, `6.25/doc`) | `3` (`2.4%`, `0.25/doc`) |
| **`direct_astra_5rules`** | `pro` | `44` | **`43` (`97.7%`, `3.58/doc`)** | **`1` (`2.3%`, `0.08/doc`)** | **`0` (`0.0%`, `0.00/doc`)** |
| **`direct_astra_5rules`** | `flash` | `44` | **`43` (`97.7%`, `3.58/doc`)** | **`1` (`2.3%`, `0.08/doc`)** | **`0` (`0.0%`, `0.00/doc`)** |

### Per-Rule Breakdown (Mean of `pro` & `flash`)

| Rule | `decide-v7` (`Helpful / Unnecessary / Harmful`) | `direct_astra_5rules` (`Helpful / Unnecessary / Harmful`) |
|---|---:|---:|
| **`LOD003`** | `38.5 / 68.5 / 3.0` (`110` total, `35.0%` helpful) | **`38.0 / 1.0 / 0.0`** (`39` total, **`97.4%`** helpful) |
| **`MIS001`** | **`7.0`** `/ 5.0 / 1.0` (`13` total, `53.8%` helpful) | `2.0 / 0.0 / 0.0` (`2` total, `100.0%` helpful) |
| **`REF001`** | `0.0 / 2.0 / 0.0` (`2` total, `0.0%` helpful) | **`2.0 / 0.0 / 0.0`** (`2` total, `100.0%` helpful) |
| **`LOD002`** | `0.0 / 0.0 / 0.0` (`0` total) | **`1.0 / 0.0 / 0.0`** (`1` total, `100.0%` helpful) |
| **`RED001`** | `0` | `0` |

- **Unique warnings only** (not matched within `±1` line + same rule by the other system):
  - `decide-v7` unique (`N = 80`): `pro` `20 H / 57 U / 3 X`, `flash` `21 H / 57 U / 2 X` (**`71.3%` unnecessary, `3.1%` harmful**).
  - `direct_astra_5rules` unique (`N = 15`): `pro` **`14 H / 1 U / 0 X`**, `flash` **`14 H / 1 U / 0 X`** (**`93.3%` helpful, `0%` harmful**).

### Per-Document Helpful / Unnecessary / Harmful Counts (Mean of `pro` & `flash`)

| Document | `decide-v7` (`Total`: `H / U / X`) | `direct_astra_5rules` (`Total`: `H / U / X`) |
|---|---:|---:|
| `airlint-reviewer-en-astra` | `19`: `4.5 / 14.5 / 0.0` | `8`: **`8.0 / 0.0 / 0.0`** |
| `airlint-reviewer-en-luna` | `23`: `5.5 / 16.5 / 1.0` | `6`: `5.0 / 1.0 / 0.0` |
| `airlint-reviewer-en-terra` | `27`: `7.5 / 19.0 / 0.5` | `7`: `7.0 / 0.0 / 0.0` |
| `airlint-reviewer-ru-luna` | `12`: `4.0 / 8.0 / 0.0` | `5`: **`5.0 / 0.0 / 0.0`** |
| `brainlint-reviewer-en-terra` | `7`: `4.5 / 1.0 / 1.5` | `3`: `3.0 / 0.0 / 0.0` |
| `brainlint-reviewer-ru-astra` | `2`: `1.0 / 1.0 / 0.0` | `2`: **`2.0 / 0.0 / 0.0`** |
| `brainlint-reviewer-ru-luna` | `14`: `5.0 / 9.0 / 0.0` | `4`: `4.0 / 0.0 / 0.0` |
| `brainlint-reviewer-ru-terra` | `6`: `3.5 / 1.5 / 1.0` | `2`: `2.0 / 0.0 / 0.0` |
| `tutorial-db-index-en-luna` | `6`: `5.0 / 1.0 / 0.0` | `3`: `3.0 / 0.0 / 0.0` |
| `tutorial-event-loop-en-terra` | `5`: `2.0 / 3.0 / 0.0` | `1`: `1.0 / 0.0 / 0.0` |
| `tutorial-git-rebase-ru-astra` | `0`: `0.0 / 0.0 / 0.0` | `0`: `0.0 / 0.0 / 0.0` |
| `tutorial-tls-handshake-ru-luna` | `4`: `3.0 / 1.0 / 0.0` | `3`: `3.0 / 0.0 / 0.0` |
| **Total (12 docs)** | **`125`: `45.5 / 75.5 / 4.0`** | **`44`: `43.0 / 1.0 / 0.0`** |

---

## 4. Step 3 — Expert D9 (12 Docs) & Short Clean-Control (8 Cases) Restraint

All warnings in this table are false alarms by construction.

| Restraint Suite | `decide-v7` false alarms | `direct_astra_5rules` false alarms |
|---|---:|---:|
| **12 Expert D9 docs** (per-doc expert stereotype, same goal, `overlay = 3` on every concept, `misconceptions = []`) | **`2`** (`10/12` silent; `2` `RED001`, **`0`** comprehension) — `$0.3164` | **`2`** (`10/12` silent; `2` `RED001`, **`0`** comprehension) — `$0.4172` |
| **8 Short Sealed Clean Controls** (`4` EN + `4` RU reused verbatim from `#409` & `#411`) | **`1`** (`7/8 = 87.5%` silent; `1` `LOD003`) | `3` (`6/8 = 75.0%` silent; `3` `LOD002`, `0` `LOD003`/`MIS001`/`REF001`/`RED001`) |

- **Expert D9 false alarms**: `decide-v7` emitted `RED001` on `airlint-reviewer-ru-luna@L51` and `brainlint-reviewer-ru-astra@L37`; `direct_astra_5rules` emitted `RED001` on `airlint-reviewer-ru-luna@L177` and `tutorial-event-loop-en-terra@L80` (both closing summary lines). Neither system fired a single `LOD003`, `LOD002`, `MIS001`, or `REF001` warning across all 12 expert documents.
- **Clean-control false alarms**: `decide-v7` flagged `en-dep-allergy__v1__target@L5` (`LOD003`, `"renal impairment"`); `direct_astra_5rules` flagged `en-s2-sourdough__v1__novice@L5,L7` (`LOD002`) and `en-dep-roofing__v1__target@L5` (`LOD002`).

---

## 5. Step 4 — Blind Hindsight Check (`9` Exclusive Marks, `9/9` Agreement)

| Mark (from `#419` exclusivity) | Group | `k=3` hits (`d7` vs `Astra`) | Blind Verdict (`pro` & `flash`) | Later lines |
|---|---|---:|---|---|
| `brainlint-reviewer-ru-luna#m3:LOD003@L78` | `decide-v7` only | `3/3` vs `0/3` | **`hindsight_explained_later`** | `L139, L143, L171` |
| `airlint-reviewer-en-terra#m2:LOD003@L87` | `decide-v7` only | `2/3` vs `0/3` | `not_hindsight_other` | — |
| `airlint-reviewer-ru-luna#m3:LOD003@L50` | `decide-v7` only | `2/3` vs `0/3` | `not_hindsight_other` | — |
| `brainlint-reviewer-ru-terra#m2:LOD002@L27` | `decide-v7` only | `1/3` vs `0/3` | `not_hindsight_other` | — |
| `brainlint-reviewer-ru-terra#m3:LOD003@L31` | `decide-v7` only | `3/3` vs `1/3` | `not_hindsight_other` | — |
| `airlint-reviewer-ru-luna#m2:LOD003@L65` | `Astra` only | `0/3` vs `0/3` | `not_hindsight_other` | — |
| `airlint-reviewer-ru-luna#m5:LOD003@L98` | `Astra` only | `1/3` vs `3/3` | `not_hindsight_other` | — |
| `brainlint-reviewer-ru-terra#m1:LOD003@L25` | `Astra` only | `0/3` vs `3/3` | `not_hindsight_other` | — |
| `tutorial-event-loop-en-terra#m1:LOD003@L43` | `Astra` only | `1/3` vs `3/3` | `not_hindsight_other` | — |

Only **`1 / 5`** `decide-v7`-only marks was a genuine hindsight effect (`load_ceiling`/`informativeness_floor` at L78 explained operationally at L139/L143/L171). The remaining `4 / 5` `decide-v7`-only marks and `4 / 4` Astra-only marks were never explained later in the document (reflecting sensitivity/threshold differences rather than curse-of-knowledge).

---

## 6. Artifacts

- [`expert_personas.json`](expert_personas.json), [`run_eval.py`](run_eval.py), [`pre-run.sha256`](pre-run.sha256)
- [`results.json`](results.json) — full raw `k=3`, expert D9, and clean-control outputs
- [`blind-warnings-prompt.md`](blind-warnings-prompt.md), [`blind-warnings-batch1.json`](blind-warnings-batch1.json), [`blind-warnings-batch2.json`](blind-warnings-batch2.json), [`blind-warnings-unblind.json`](blind-warnings-unblind.json), [`blind-warnings-batch1-pro.json`](blind-warnings-batch1-pro.json), [`blind-warnings-batch1-flash.json`](blind-warnings-batch1-flash.json), [`blind-warnings-batch2-pro.json`](blind-warnings-batch2-pro.json), [`blind-warnings-batch2-flash.json`](blind-warnings-batch2-flash.json)
- [`hindsight-prompt.md`](hindsight-prompt.md), [`hindsight-pack.json`](hindsight-pack.json), [`hindsight-unblind.json`](hindsight-unblind.json), [`hindsight-pro.json`](hindsight-pro.json), [`hindsight-flash.json`](hindsight-flash.json)
- [`adjudication-packs.sha256`](adjudication-packs.sha256)
