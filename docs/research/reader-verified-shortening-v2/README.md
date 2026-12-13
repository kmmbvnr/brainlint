# #426 Study: `brainlint shorten` Comparative Verifier & Matched-Length Benchmark

> **Status: AI-adjudicated, pending human validation.** The 48-ablation ground-truth key and 18 reader questions were authored independently by two blind AI adjudicators (`pro` and `flash`, **48/48 exact agreement = 100.0%**, `κ = 1.000` on both label and class) and SHA-256 locked in [`pre-run.sha256`](pre-run.sha256) before any live API calls. The 18 end-to-end shortened texts were shuffled and audited blind (system identity hidden) by `pro` and `flash` using the 6 `#401` Pilot 2 defect categories (`13/18` item-level clean/defect agreement).

**Issue**: [#426](https://github.com/kmmbvnr/brainlint/issues/426) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Total live spend**: **`$0.1301`** (well within the `$1.00` cap).

---

## 1. Executive Verdict

1. **Comparative whole-passage verifier shipped & Layer 1 removed**: `ShortenVerifier` in [`src/brainlint/shorten.py`](../../../src/brainlint/shorten.py) now runs a single comparative whole-passage `gpt-6-luna` check (`k = 2`, refuse on **any** `safe=false`), preserving the per-persona cut log, empty-heading pruning, and non-destructive CLI. On the fresh 48-ablation sealed panel covering all four classes missed in `#401`, it achieved **`90.0%` (`27/30`) `breaks_reader` recall**, **`100%`** on sequence steps (`12/12`), caveats (`6/6`), and final-sentence provenance/quantitative rules (`6/6`), **`94.4%` (`17/18`) `safe` recall**, and **`0.931` F1** at **`$0.0176`**.
2. **Layer 1 pre-filter decisively failed its retention gate**: gating the comparative check on Layer 1 (`mark_dependent_candidates`) cut verifier cost (`$0.0176 -> $0.0047`), **but crushed recall by `-36.7 pp` (`90.0% -> 53.3%`)** because caveats (`3/6`) and final-sentence rules/citations (`0/6`) have no later dependent sentence. Per `#426` (*"Layer 1 stays only if it lowers cost without losing recall"*), Layer 1 was removed from `src/brainlint/shorten.py`.
3. **Where `brainlint shorten` wins and loses against plain LLMs at matched length (~35–45% reduction)**:
   - **Where `brainlint shorten` WINS**:
     - **Zero rewriting distortion (`0` audit defects from BOTH blind auditors)**: unlike plain LLM rewrites, extractive sentence-only deletion guarantees **0 unsupported additions, 0 modality shifts, 0 term substitutions, 0 logic inversions, and 0 dropped caveats** (`pro: 0`, `flash: 0` vs `plain_astra_matched` `pro: 3 / flash: 1` modality shifts and `plain_luna_matched` `pro: 12 / flash: 8` defects).
     - **Reliability vs plain `gpt-6-luna`**: `brainlint shorten` preserved **`18/18` (`100%`)** blind reader questions (up from `10/16 = 62.5%` under `#401`'s layered verifier). Plain `gpt-6-luna` preserved `15/18` (`83.3%`) and **collapsed into an empty response (`-100%`, `0/3` Q&A, `6` dropped caveats)** on one Russian passage (`ru-lead-acid-desulfation`).
     - **Cost & auditability vs plain `gpt-6-astra`**: **`5.6×` cheaper** (`$0.0151` vs `$0.0843` across 6 passages) and emits a deterministic per-persona cut log showing every accepted and refused sentence with its blocking sentence ID and reason.
   - **Where `brainlint shorten` LOSES**:
     - **Motivating questions (`s1`)**: the verifier still allowed cutting opening motivating questions in **`3/6` isolated ablations (`50%`)** and **`5/6` greedy end-to-end runs** (`5` harmful cuts against the locked ablation key, all `s1`; `0` harmful cuts on steps, caveats, or final quantitative/provenance rules). That also pushed mean reduction slightly past the 35–40% target (`-45.6%`, range `37.1–50.0%`).
     - **Latency and length control vs plain `gpt-6-astra`**: **`8.6×` slower** (`31.7s/doc` vs `3.71s/doc`) because greedy sequential re-verification runs `k=2` calls per candidate sentence, whereas plain `gpt-6-astra` hit the target length closely (`-39.3%`, range `34.0–44.7%`) and also preserved **`18/18` (`100%`)** blind reader questions with `0` unsupported additions (when explicitly prompted not to add facts).
   - **Plain bottom line**: If a writer wants **fast, tight abstractive shortening** and can tolerate occasional minor modality softening (`"does" -> "can"`, optional habit -> imperative), a single prompted `gpt-6-astra` call is `8.6×` faster and matches `18/18` Q&A coverage. `brainlint shorten` is genuinely better when the writer needs **strictly verbatim author voice (`0` modality shifts / `0` additions), a per-sentence refusal audit trail, and `5.6×` lower cost than Astra** — with the caveat that opening motivating questions remain a known weak spot (`50%` recall).

---

## 2. Part A — Fresh Sealed Verifier Benchmark (`48` Ablations, `6` EN/RU Passages, `k = 2`)

All 6 passages (`en-beehive-smoker`, `en-cast-iron-seasoning`, `en-bicycle-spoke-truing`, `ru-sourdough-hydration`, `ru-lead-acid-desulfation`, `ru-watercolor-stretching`) are brand new (`0` overlap with `#401`), each with 8 sentences (`30` `breaks_reader`, `18` `safe`, `48/48` blind `pro`/`flash` agreement).

| Verifier Arm (`k = 2`, refuse on any NO) | `breaks_reader` recall (`/30`) | `safe` precision | `safe` recall (`/18`) | `breaks` F1 | Cost (48 ablations) | Wall time |
|---|---:|---:|---:|---:|---:|---:|
| **Arm A1: Comparative whole-passage (shipped)** | **`90.0%`** (`27 / 30`) | **`85.0%`** | `94.4%` (`17 / 18`) | **`0.931`** | `$0.0176` | `116.1s` |
| **Arm A2: Comparative + Layer 1 pre-filter** | `53.3%` (`16 / 30`) | `56.2%` | **`100.0%`** (`18 / 18`) | `0.696` | **`$0.0047`** | **`13.4s`** |

### Per-Class Breakdown (Targeting All Four `#401` Miss Classes)

| Ablation Class | Total | Arm A1: Comparative (`k=2`) | Arm A2: Comparative + Layer 1 |
|---|---:|---:|---:|
| `sequence_step` (`"First ... Then ..."` / `"Сначала ... Затем ..."`) | `12` | **`12 / 12` (`100.0%`)** | `12 / 12` (`100.0%`) |
| `caveat` (hedge / limit on a remaining claim) | `6` | **`6 / 6` (`100.0%`)** | `3 / 6` (`50.0%`) |
| `final_provenance_or_rule` (last-sentence spec/threshold) | `6` | **`6 / 6` (`100.0%`)** | **`0 / 6` (`0.0%`)** |
| `motivating_question` (opening `"Why ...?"`) | `6` | `3 / 6` (`50.0%`) | `1 / 6` (`16.7%`) |
| `safe_filler_or_aside` *(lower blocked = better)* | `18` | `1 / 18` blocked (`94.4%` safe recall) | `0 / 18` blocked (`100.0%`) |

- **Arm A1 misses (`3/30`)**: `en-cast-iron-seasoning__s1`, `en-bicycle-spoke-truing__s1`, `ru-watercolor-stretching__s1` (all opening motivating questions).
- **Arm A1 false positive (`1/18`)**: `en-beehive-smoker__s7` (safe framing filler blocked once).
- **Why Layer 1 failed**: `mark_dependent_candidates` only finds later sentences sharing an anaphor or content stem, so every final-sentence rule (`0/6`) and half of caveats (`3/6`) had `marked == []` and were silently allowed without calling the verifier. Layer 1 was therefore removed from `src/brainlint/shorten.py`.

---

## 3. Part B — End-to-End Comparison at Matched Length (`6` Passages, `18` Blind Questions)

Target reduction: `~35–40%` (midpoint `37.5%`, matching the safe-sentence word share `35.8–38.0%` in the original passages). Plain LLM arms received explicit per-passage target word counts and a `"do NOT add facts not in the original text"` instruction.

| End-to-End Arm | Mean length reduction (range) | Blind Q&A preserved (`/18`) | Harmful cuts vs locked key | Total cost (6 docs) | Mean latency / doc |
|---|---:|---:|---:|---:|---:|
| **Arm B1: `brainlint shorten` (comparative `k=2`, extractive)** | `-45.6%` (`-37.1% .. -50.0%`) | **`18 / 18` (`100.0%`)** | `5` *(all `s1` motivating Qs; `0` steps/caveats/rules)* | `$0.0151` | `31.74s` |
| **Arm B2: Plain `gpt-6-luna` shorten (matched)** | `-49.5%` (`-31.6% .. -100.0%`*) | `15 / 18` (`83.3%`) | *(abstractive rewrite)* | **`$0.0022`** | `5.33s` |
| **Arm B3: Plain `gpt-6-astra` (low) shorten (matched)** | **`-39.3%`** (`-34.0% .. -44.7%`) | **`18 / 18` (`100.0%`)** | *(abstractive rewrite)* | `$0.0843` | **`3.71s`** |

*\*`plain_luna_matched` returned an empty response (`-100.0%`, `0/3` Q&A) on `ru-lead-acid-desulfation`; excluding that failure, its 5 non-empty outputs averaged `-39.4%` (`-31.6% .. -45.3%`).*

### Blind 6-Category Audit of All 18 Shortened Outputs (`#401` Pilot 2 Rubric, Shuffled / System-Hidden)

Both blind auditors (`pro` and `flash`) compared each blinded `shortened_text` against `original_text` across the 6 Pilot 2 categories:

| Arm | Rater | Term subst. | Logic inv. | Modality shift | Unsupported add. | Dropped caveat | Broken coherence | **Total defects** |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`brainlint shorten` (comparative)** | `pro` | `0` | `0` | **`0`** | **`0`** | **`0`** | **`0`** | **`0`** |
| **`brainlint shorten` (comparative)** | `flash` | `0` | `0` | **`0`** | **`0`** | **`0`** | **`0`** | **`0`** |
| **Plain `gpt-6-astra` (matched)** | `pro` | `0` | `0` | `3` | `0` | `0` | `0` | `3` |
| **Plain `gpt-6-astra` (matched)** | `flash` | `0` | `0` | `1` | `0` | `0` | `0` | `1` |
| **Plain `gpt-6-luna` (matched)** | `pro` | `0` | `0` | `6` | `0` | `6`* | `0` | `12` |
| **Plain `gpt-6-luna` (matched)** | `flash` | `0` | `0` | `2` | `0` | `6`* | `0` | `8` |

*\*All `6` `dropped_caveat` counts on `plain_luna_matched` came from its empty-output failure on `ru-lead-acid-desulfation`. Concrete modality shifts caught in the rewriting arms included turning an optional descriptive habit (`"is a relaxing habit that experienced keepers appreciate"`) into an imperative/mandatory step (`"take a calm moment to check..."` / `"4. Inspect your clothing..."`), weakening deterministic causal claims (`"Why does ... turn sticky"` -> `"Why can ... leave sticky"`), and softening `"оторвёт ленту"` ("will tear the tape") to `"может оторвать ленту"` ("may tear the tape").*

---

## 4. Artifacts

- [`panel.json`](panel.json) — 6 fresh EN/RU passages (48 sentences, `0` overlap with `#401`)
- [`key-adjudicator-prompt.md`](key-adjudicator-prompt.md), [`key-adjudication-pro.json`](key-adjudication-pro.json), [`key-adjudication-flash.json`](key-adjudication-flash.json), [`panel-key.json`](panel-key.json) — blind ablation key (`48/48` agreement, `κ = 1.000`) & 18 reader questions
- [`pre-run.sha256`](pre-run.sha256) — SHA-256 lock of panel & key recorded prior to live API execution (`run_eval.py` pre-run SHA-256: `59258b92bc2f9092338ed90582d0bac5740ed319e54e475de063ebe6b72afc2c`, formatted post-run with `ruff` for line-length compliance with no logic changes)
- [`run_eval.py`](run_eval.py) — Part A + Part B evaluation harness
- [`sealed-results.json`](sealed-results.json) — full raw per-ablation and per-document results
- [`audit-prompt.md`](audit-prompt.md), [`audit-pack.json`](audit-pack.json), [`audit-unblind-map.json`](audit-unblind-map.json), [`audit-pro.json`](audit-pro.json), [`audit-flash.json`](audit-flash.json) — blind 6-category audit artifacts
