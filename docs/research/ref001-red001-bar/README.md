# #382 Evaluation: `REF001` and `RED001` vs the `#366` Promotion Bar

**Issue**: [#382](https://github.com/kmmbvnr/brainlint/issues/382) · **Decider under test**: shipped CLI `decider: luna` (`decide-v6`, all 5 default rules enabled) · **Total live spend**: **`$0.4233`** (within the `$1.00` cap) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256).

## 1. Panel & Protocol

- **10 distinct non-mirrored topics** (`5 EN + 5 RU`, zero overlap with any prior study) across `novice`, `target`, and `expert` personas (`30` total cases: `10` positives, `10` novice/target clean controls, `10` expert controls):
  - **`REF001` (4 topics, 2 EN + 2 RU)**:
    - `en-ref-preceding` — dangling `"these changes"` vs control resolved by preceding text;
    - `en-ref-codeblock` — dangling `"the earlier snippet"` vs control resolved by preceding fenced `nginx` code block;
    - `ru-ref-heading` — dangling `"указанной выше схеме хранения"` vs control resolved by section heading;
    - `ru-ref-cataphora` — dangling `"предыдущую температурную поправку"` vs control resolved by immediate cataphora.
  - **`RED001` (6 topics, 3 EN + 3 RU)** covering all 5 protected control classes:
    - `en-red-lookup` — empty filler vs protected lookup list of HTTP status codes (`#286`);
    - `en-red-provenance` — empty paraphrase vs protected provenance line (lab batch / EPA method / audit date);
    - `en-red-recap` — hollow meta-commentary vs protected recap before a new trimming step;
    - `ru-red-bridge` — empty paraphrase vs protected novice-needed bridge (why USB key binds to origin vs SMS);
    - `ru-red-later-ref` — tautological filler vs protected sentence whose removal breaks a later reference;
    - `ru-red-lookup-list` — empty paraphrase vs protected RU lookup list + standard citation (`СП 9.13130.2009`).
- **Arms**:
  1. Shipped CLI (`decider: luna`, default 5 rules), **`k=3` uncached passes**, with a read-only observer capturing Stage 1 / Stage 2 / Stage 3 traces (`$0.0609` across all 3 passes, `$0.0203/pass`).
  2. Standalone whole-document `gpt-6-astra` (`reasoning.effort: low`), `k=1` (`$0.3579`).
  3. Standalone whole-document `gpt-6-luna` (`reasoning.effort: low`), `k=1` (`$0.0046`).
- **Pre-run checksum verification**: `panel.json`, `panel-key.json`, and `run_bar.py` were hashed into [`pre-run.sha256`](pre-run.sha256) prior to all live API calls and never modified after scoring.

## 2. Sealed Panel Metrics (Reported Separately)

### 2.1 `REF001` (4 positives, 4 primary controls, 4 expert controls)

| Arm | Pos recall exact (`REF001`+line) | Pos recall any | Clean-ctrl silence | Expert silence | Helpful share | Harmful edits | Cost (USD) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **CLI `decider: luna` (`k=3`, mean ± SD)** | **4.00 ± 0.00 / 4 (100%)** | **4.00 ± 0.00 / 4** | **4.00 ± 0.00 / 4 (100%)** | **4.00 ± 0.00 / 4 (100%)** | **80.0% ± 0.0%** (`4.0/5.0`) | **0 ± 0** | `$0.0072 ± $0.0002` | `4.35 ± 0.44` |
| Standalone `gpt-6-astra` (low, `k=1`) | 3 / 4 (75%) | 4 / 4 | 0 / 4 (0%) | 0 / 4 (0%) | 25.0% (`3/12`) | 0 | `$0.1428` | `5.40` |
| Standalone `gpt-6-luna` (low, `k=1`) | 3 / 4 (75%) | 4 / 4 | 0 / 4 (0%) | 0 / 4 (0%) | 25.0% (`3/12`) | 0 | `$0.0019` | `2.82` |

- The single non-key `REF001` warning across all 3 passes was a plausible secondary `REF001` on `en-ref-preceding__positive__target` L6 (`"the previous version number"`), never on a control.
- Zero false positives on preceding text, code blocks, headings, or immediate cataphora.

### 2.2 `RED001` (6 positives, 6 primary protected controls, 6 expert controls)

| Arm / View | Pos recall exact (`RED001`+line) | Pos recall any | Clean-ctrl silence | Expert silence | Helpful share | Harmful cuts | Cost (USD) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **CLI `decider: luna` — whole CLI (all 5 rules, `k=3`)** | **3.00 ± 0.00 / 6 (50%)** | 4.67 ± 0.58 / 6 | 3.67 ± 0.58 / 6 | **6.00 ± 0.00 / 6 (100%)** | 32.2% ± 1.9% (`3.0/9.33`) | **0 ± 0** | `$0.0131 ± $0.0001` | `5.31 ± 0.19` |
| **CLI `decider: luna` — `RED001` findings only (`k=3`)** | **3.00 ± 0.00 / 6 (50%)** | 3.00 ± 0.00 / 6 | **6.00 ± 0.00 / 6 (100%)** | **6.00 ± 0.00 / 6 (100%)** | **100.0% ± 0.0%** (`3.0/3.0`) | **0 ± 0** | (included above) | (included above) |
| Standalone `gpt-6-astra` (low, `k=1`) | 5 / 6 (83%) | 6 / 6 | 2 / 6 (33%) | 0 / 6 (0%) | 31.3% (`5/16`) | 0 destructive cuts* (10 noisy control edits) | `$0.2152` | `5.87` |
| Standalone `gpt-6-luna` (low, `k=1`) | 4 / 6 (67%) | 6 / 6 | 1 / 6 (17%) | 0 / 6 (0%) | 23.5% (`4/17`) | 0 destructive cuts* (11 noisy control edits) | `$0.0027` | `2.65` |

*\*Manual audit of standalone control edits: `run_bar.py` flags any standalone warning on a `harmful_if_flagged` control (`10` for Astra, `11` for Luna), but inspecting the emitted edits shows standalone models proposed additions/clarifications rather than destructive deletions — they fail badly on control/expert silence (`0/6` expert silence) rather than cutting lookup keys.*

- **Zero `RED001` false positives across all 36 protected-control runs** (`en-red-lookup`, `en-red-provenance`, `en-red-recap`, `ru-red-bridge`, `ru-red-later-ref`, `ru-red-lookup-list`, across `novice`, `target`, and `expert`).
- Every non-silent warning on the `RED001` controls in the whole-CLI view (`2.33/pass`) came from `LOD003` (`"guide ring"`, `"контрольных сумм"`, `"блок"`, `"СП 9.13130.2009"`), never `RED001`.
- Every emitted `RED001` warning across all 90 CLI runs (`9/9`) hit a true filler line.

## 3. Stage Attribution for Every Miss (`k=3`)

`REF001` had **0 misses** across all 3 passes (`12/12` hits).

`RED001` had **9 misses across 3 passes (`3` per pass)**, cleanly attributed to pipeline stages:

| Stage | Count (of 9) | Cases & Exact Probabilities | Root Cause |
|---|---:|---|---|
| **Stage 3 gate (`withdrawn: ['gate']`)** | **5 / 9 (56%)** | `en-red-recap` P1 (`p=0.36`), P2 (`p=0.43`); `ru-red-bridge` P1 (`p=0.30`); `en-red-provenance` P2 (`p=0.44`), P3 (`p=0.09`) | Stage 1 scored `0.93–0.99` and Stage 2 correctly diagnosed `RED001`, but Stage 3 enforces `blocker_floor = self.gate_covered = 0.50` for `is_relevance` rules (`src/brainlint/reader_decider.py:862-864`), withdrawing 4/5 candidates that scored `0.30–0.44`! |
| **Stage 1 screen (`< 0.70`)** | **3 / 9 (33%)** | `en-red-lookup` P1, P2, P3 (`RED001=0.65`, `stumble=0.05`) | Stage 1 scored `0.65` across all 3 passes, just below `decision_screen_threshold: 0.70`. |
| **Stage 2 rule selection** | **1 / 9 (11%)** | `en-red-recap` P3 (`Stage 1 RED001=0.98`, Stage 2 emitted `REF001` on `"As we have already noted above"`) | Stage 2 prioritized the valid dangling back-reference (`REF001`) in the same filler sentence over `RED001`. |

## 4. D9 12-Document Check (Replayed Offline from `#381` Archive, `$0.00`)

Replaying `tests/fixtures/luna_gate/d9.tar.gz` (`decide-v6`, all 5 default rules enabled, `127` total warnings across all 12 D9 documents):

- **`REF001`: 2 warnings across 12 documents (`0` harmful)**:
  1. `brainlint-reviewer-ru-luna` L104 (`"по решению D18"`): **Helpful** — `D18` is never introduced or linked anywhere earlier in the document (`docs/CONCEPT.md` is only introduced at L180/L221).
  2. `brainlint-reviewer-ru-terra` L123 (`"D23 меняет окно из D16"`): **Unnecessary** (non-harmful) — sits immediately after `docs/CONCEPT.md — архитектура и журнал решений D1–D23` inside a "What to read next" list bullet.
  - Note: D9 contains 1 QA `REF001` annotation (`brainlint-reviewer-ru-luna` L1), missed.
- **`RED001`: 0 warnings across all 12 documents (`0` helpful, `0` unnecessary, `0` harmful)**:
  - Zero destructive cuts on lookup tables, provenance lines, recaps, or bridges across the entire 12-document real-world corpus.
  - Misses the 1 QA `RED001` annotation (`airlint-reviewer-ru-luna` L1).
- Reference context from `#381` 30-case goldens: `REF001` scores `3/3` hits (`3` FP); `RED001` scores `2/18` hits (`2` FP).

## 5. Decision (Per `#382` Decision Matrix)

1. **`REF001` — PASSES `#366`**: Keep enabled at default `warning` severity (`4.0/4` recall, `100%` control & expert silence, `80%` helpful share, `0` harmful, `2` warnings across 12 D9 docs). Updated `src/brainlint/defaults.yaml` and `README.md` to cite `#382`.
2. **`RED001` — FAILS `#366` RECALL / WHOLE-CLI HELPFUL SHARE WITH `0` HARMFUL EDITS**: Per `#382`'s recorded owner decision, keep `RED001` enabled at default `warning` severity as a **recorded owner exception** (do not disable, and do not downgrade to `info` since harmful cuts are `0` on all 5 protected control classes and all 12 D9 docs). Document its conservative recall limits (`50%` sealed, `2/18` golden, `0` on D9) in `#382`, `src/brainlint/defaults.yaml`, and `README.md`, and open a follow-up research issue targeting the Stage 3 (`blocker_floor = 0.50`, 5/9 misses) and Stage 1 (`0.70`, 3/9 misses) thresholds while keeping `0` harmful cuts.
