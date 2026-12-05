# Does a Brainlint reader trace improve an LLM reviewer? (#314)

**Direct conclusion: Reject Arm C (`gpt-6-astra` + Brainlint trace); iterate on Arm D (`gpt-6-luna` low + trace) only if control precision improves.**

On 16 fresh held-out bilingual readings (4 EN/RU passage families × positive/control × novice/expert), adding the Brainlint per-reader trace to `gpt-6-astra` (**Arm C**) did **not** beat standalone `gpt-6-astra` (**Arm B**): **1 win, 1 loss, 14 ties** (9/16 vs 9/16 correct outcomes), while costing **14% more** ($0.1873 vs $0.1642) and taking **74% longer** (8.00 s vs 4.58 s per reading). On the 12-document D9 known regression set, **C vs B** was **0 wins, 1 loss, 11 ties** (6/12 vs 7/12 useful first edits; $0.2881 vs $0.2709).

Two secondary results stand out:
1. After the `#312` default-rule cleanup (`MIS001`, `LOD002`, `LOD003`), ordinary Brainlint CLI (**Arm A**) scored **10/16** on held-out (4/4 positives, 6/12 justified silences) at **$0.0032** total (**51× cheaper** than standalone Astra's $0.1642), edging out Arm C **2–1–13**.
2. Feeding the Brainlint trace into a cheap `gpt-6-luna` (`reasoning.effort: low`) reviewer (**Arm D**) beat standalone Astra **4–2–6** on D9 (**9/12** vs 7/12 useful first edits; Astra over-abstained on 5/12 documents while Luna+trace turned `MIS001`/`LOD003` trace evidence into concrete edits) at **$0.0053** reviewer cost (**51× cheaper** than Astra's $0.2709), while staying close on held-out (**1–2–13**, 4/4 positives, $0.0060 incl. lint).

Total live spend was **USD 0.918523** against the owner-authorized USD 1.00 cap. Research study only; no production code or defaults changed. [Frozen protocol](protocol.md) · [Pre-run SHA-256 lock](pre-run.sha256) · [Masked score lock](masked-scores.sha256) · [Summary JSON](summary.json)

## Held-out fresh EN/RU panel (16 readings: 4 positive, 12 warranted silence)

| Arm | First useful edit (/4) | Justified silence (/12) | Unwarranted edit (/16) | Harmful | Correct (/16) | Total USD (incl. lint) | Mean latency (incl. lint) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** · Ordinary CLI (`MIS001`, `LOD002`, `LOD003`) | 4/4 | **6/12** | **6** | 0 | **10/16** | **$0.003245** | 4.194 s |
| **B** · Standalone `gpt-6-astra` (low) | 4/4 | 5/12 | 7 | 0 | 9/16 | $0.164150 | 4.582 s |
| **C** · `gpt-6-astra` (low) + Brainlint trace | 3/4 | 6/12 | 7 | 0 | 9/16 | $0.187325 | 7.995 s |
| **D** · `gpt-6-luna` (low) + Brainlint trace | 4/4 | 4/12 | 8 | 0 | 8/16 | $0.006016 | 6.219 s |

**Pairwise preferences (held-out, 16 readings):**
- **C vs B**: 1 win, 1 loss, 14 ties
- **C vs A**: 1 win, 2 losses, 13 ties
- **D vs B**: 1 win, 2 losses, 13 ties

## D9 known regression set (12 complete documents, 34 frozen marks)

Arm A and the trace input for Arms C and D replayed the archived `#261` extractions ($0.00 incremental lint spend; historical `#261` live extraction cost for all 12 docs was $0.3317, or ~$0.028/doc).

| Arm | First useful edit (/12) | Unwarranted edit | Abstained (missed) | Harmful | Reviewer USD | Mean latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** · Ordinary CLI (replay, 3 default rules) | 7/12 | 5 | 0 | 0 | $0.000000 | 0.019 s |
| **B** · Standalone `gpt-6-astra` (low) | 7/12 | **0** | 5 | 0 | $0.270850 | 3.280 s |
| **C** · `gpt-6-astra` (low) + Brainlint trace | 6/12 | **0** | 6 | 0 | $0.288120 | 2.355 s |
| **D** · `gpt-6-luna` (low) + Brainlint trace | **9/12** | 2 | 1 | 0 | **$0.005307** | 1.489 s |

**Pairwise preferences (D9, 12 documents):**
- **C vs B**: 0 wins, 1 loss, 11 ties
- **C vs A**: 5 wins, 3 losses, 4 ties
- **D vs B**: **4 wins, 2 losses, 6 ties**

## Per-case table

Each cell shows `line: verdict` (`OK` = first useful edit or justified silence, `UE` = unwarranted edit, `MISS` = abstained on a document with frozen gaps).

### Held-out (16 readings)

| Reading | Needs edit | A (CLI) | B (Astra) | C (Astra+trace) | D (Luna+trace) |
| --- | --- | --- | --- | --- | --- |
| `en-stepper__positive__novice` | yes (L3) | L3: OK | L3: OK | L3: OK | L3: OK |
| `en-stepper__positive__expert` | no | L3: UE | L3: UE | L3: UE | L3: UE |
| `en-stepper__control__novice` | no | L3: UE | L3: UE | L3: UE | L3: UE |
| `en-stepper__control__expert` | no | L3: UE | L5: UE | L5: UE | L5: UE |
| `en-bilge__positive__novice` | yes (L3) | L3: OK | L3: OK | L3: OK | L3: OK |
| `en-bilge__positive__expert` | no | L0: OK | L0: OK | L0: OK | L0: OK |
| `en-bilge__control__novice` | no | L0: OK | L5: UE | L5: UE | L5: UE |
| `en-bilge__control__expert` | no | L0: OK | L0: OK | L0: OK | L0: OK |
| `ru-siphon__positive__novice` | yes (L3) | L3: OK | L1: OK | L1: OK | L3: OK |
| `ru-siphon__positive__expert` | no | L3: UE | L0: OK | L0: OK | L0: OK |
| `ru-siphon__control__novice` | no | L3: UE | L1: UE | L1: UE | L1: UE |
| `ru-siphon__control__expert` | no | L0: OK | L1: UE | L0: OK | L0: OK |
| `ru-caliper__positive__novice` | yes (L3) | L3: OK | L3: OK | L1: UE | L3: OK |
| `ru-caliper__positive__expert` | no | L0: OK | L0: OK | L0: OK | L3: UE |
| `ru-caliper__control__novice` | no | L5: UE | L1: UE | L1: UE | L3: UE |
| `ru-caliper__control__expert` | no | L0: OK | L0: OK | L0: OK | L3: UE |

### D9 known regression set (12 documents)

| Document | A (CLI) | B (Astra) | C (Astra+trace) | D (Luna+trace) |
| --- | --- | --- | --- | --- |
| `airlint-reviewer-en-astra` | L30: OK | L18: OK | L18: OK | L25: OK |
| `airlint-reviewer-en-terra` | L73: OK | L81: OK | L81: OK | L81: OK |
| `airlint-reviewer-en-luna` | L13: UE | L5: OK | L5: OK | L13: UE |
| `airlint-reviewer-ru-luna` | L70: OK | L43: OK | L43: OK | L70: OK |
| `brainlint-reviewer-ru-astra` | L7: UE | L21: OK | L21: OK | L7: UE |
| `brainlint-reviewer-ru-terra` | L8: OK | L23: OK | L0: MISS | L8: OK |
| `brainlint-reviewer-ru-luna` | L5: OK | L0: MISS | L0: MISS | L5: OK |
| `brainlint-reviewer-en-terra` | L12: UE | L0: MISS | L0: MISS | L0: MISS |
| `tutorial-event-loop-en-terra` | L38: OK | L5: OK | L5: OK | L43: OK |
| `tutorial-db-index-en-luna` | L27: OK | L0: MISS | L0: MISS | L27: OK |
| `tutorial-git-rebase-ru-astra` | L11: UE | L0: MISS | L0: MISS | L1: OK |
| `tutorial-tls-handshake-ru-luna` | L12: UE | L0: MISS | L0: MISS | L50: OK |

## Provenance, hashes, and reproduction

- Pre-run frozen hashes (`pre-run.sha256`):
  - `protocol.md`: `16f0b073ac602de5a20917b50c55b44d64c5201d5a8735204f4d99729fa11f71`
  - `heldout.json`: `20c9b746625a65b430e415880f89384a28f6ab3bfb5e081ca8845069ff5cb716`
  - `heldout-key.json`: `748dcec69c46acd569bc9a8f4add85b1002da29f1d04df2579fe296a2cc03e8a`
  - `run.py`: `d431d1fc92f03c9aaa67f3765b418560b31737db804ce195f090f06fe1c5c6b0`
- Masked score lock (`masked-scores.sha256`, locked prior to inspecting `mask-key.json`):
  - `masked-cards.json`: `3e8fbffe1d0f6f80f390d978068ed2198609d382ccc0d981a69a5851e711da5f`
  - `masked-scores.json`: `b41558687171ebaf86818a8628955bd668621e6027bfd3760f44e1023c5b26e8`
- Models: `gpt-6-astra` (`reasoning.effort: low`, `store: false`, `max_output_tokens: 450`) for Arms B/C; `gpt-6-luna` (`reasoning.effort: low`, `store: false`, `max_output_tokens: 500`) for Arm D; `gpt-6-luna` (`extract-v5`, `reasoning.effort: none`, `store: false`) for Arm A held-out extraction.
- Total live spend: **USD 0.918523** (CLI held-out extraction: $0.003245 across 28 calls; reviewer arms B/C/D across 84 calls: $0.915278).

Recompute [summary.json](summary.json) offline from the locked artifacts:

```sh
shasum -a 256 -c docs/research/hybrid-reviewer/masked-scores.sha256
.venv/bin/python docs/research/hybrid-reviewer/score.py
```
