# Should Brainlint check for an inference before reviewing its warrant?

**Reject the gate as a production default.** On 40 fresh readings it reduced interruptions on supplied facts from 24 to 13 and improved the full reviewer’s first decisions from 15/40 to 16/40. The ordinary CLI also scored 16/40. Suppressing advice restored four warranted silences and moved one useful edit into first place. It also erased four previously correct first edits. In total it hid five useful edits at real inferences, including a later one. Its greatest loss was on unsupported conclusions: correct first requests to qualify or verify fell from 6/8 to 2/8.

| Independent QA measure | Ordinary CLI | Full #258 reviewer | Same reviewer with gate |
|---|---:|---:|---:|
| Exact first location, action and reason, or warranted silence | 16/40 | 15/40 | 16/40 |
| Entire reading correct | 16/40 | 14/40 | 16/40 |
| First useful edit on readings requiring a change | 0/16 | 10/16 | 7/16 |
| Explain supported inference at first need | 0/8 | 4/8 | 5/8 |
| Qualify or check unsupported inference at first need | 0/8 | 6/8 | 2/8 |
| Correct silence on readings needing no edit | 16/24 | 5/24 | 9/24 |
| Exact edit at the required target, including after a wrong first edit | 0/16 | 14/16 | 9/16 |
| Interruptions on premises, across all positions | 10 | 24 | 13 |
| Of those, interruptions before the required edit on action cases | 4 | 6 | 3 |
| All incorrect edits | 14 | 38 | 25 |
| Rationalizations of an unsupported conclusion | 0 | 1 | 0 |

The complete-reading measure requires the right first intervention or justified silence, no false extras, and available coverage. For D6 novice, for example, the full reviewer eventually gave the right edit but had an unavailable earlier position. The gate had a valid premise-only decision at that earlier position. [Frozen key](qa-key.json) · [Locked judgments for all 120 cards](qa-scores.json) · [Recalculate the scores](score.py)

| Exact first decisions by family (10 readings each) | Ordinary CLI | Full | Gated |
|---|---:|---:|---:|
| Ticket time (English) | 6 | 2 | 2 |
| Silver content (English) | 4 | 6 | 4 |
| Entry counter (Russian) | 0 | 4 | 5 |
| Tile order (Russian) | 6 | 3 | 5 |
| All novice readings (20) | 5 | 7 | 7 |
| All expert readings (20) | 11 | 8 | 9 |

## What failed at each stage

At the 61 source lines, QA independently identified 41 premises and 20 lines containing an inference. The gate suppressed 30/41 premises. It passed 15/20 inferential lines: all four conditional applications and all four explicit intermediate derivations, but only 3/6 mixed and 4/6 ordinary implicit inferences. Eleven premise lines still reached the reviewer. These counts refer to source lines before doubling them across readers. They measure recognition rather than the quality of author advice.

Seven of 16 required target edits were missing after gating. In five cases the unchanged reviewer had given the correct advice and the gate hid it: both readers of the invoice with unknown packet masses, both novice ticket conditions (supported and unsupported), and the expert tile order with an unknown batch size. On the two remaining cases the gate suppressed the inference but the full reviewer had already missed it. In the novice tile case, suppression removed a harmful rationale based on a different batch without providing the needed check. All nine required targets that passed received the correct edit at that line. On two of those readings an earlier wrong edit still came first.

Passing the right clause also did not guarantee appropriate silence. In A8 expert, the gate correctly quoted the inferred count after the dash. The reviewer nevertheless asked to spell out the wraparound sequence for a reader who could already derive it. Conversely, in the novice J2 reading, suppressing an earlier erroneous five-tile calculation let the correct six-tile explanation become the first intervention. The classifier changed neither calculation. Further work on implicit results expressed as records, invoices and orders would need new independent controls; this panel has now been scored.

## What changed between the two research arms

The full-prefix reviewer evaluates each current sentence for one configured reader. It sees the current line and everything before it. We imported its exact #258 prompt, schema and model settings. The gated arm uses the **same recorded decision at every position**. It suppresses that decision only when a separate, reader-independent classifier judges the entire current line to supply premises. Both reviewers still see those premises when later conclusions use them. For a mixed line, the classifier must quote the inferential clause verbatim. The downstream reviewer still receives the original full sentence. A rejected or malformed classification passes the unchanged reviewer output through. [Frozen protocol](protocol.md) · [Exact prompts and runner](study.py)

The third arm is the ordinary CLI at `efb0d312ed812c3d4fdbe6c6bb283eb7b1459c7b`. It uses its usual extractor, per-reader rules and display policy. There were no supplied targets or oracles in any primary arm. Each experimental decision used gpt-6-luna with reasoning effort none. No reviewer saw a later line.

## Primary panel and scoring

QA independently authored 20 CC0-1.0 texts and 40 reader configs. Two English families cover changing a ticket’s time zone and pricing the silver content of a consignment. Two Russian families cover a rolling two-digit counter and ordering tiles for a specified height. Each family has five histories and two readers. The first three histories share a verbatim conclusion with implicit support, missing evidence or an explicit explanation. The fourth makes the claim conditional. The fifth supplies facts only. The counter places two observations and an inference on one line. The time-zone story expresses the conclusion as a clerk’s entry into a schedule. The classification task includes inferences that lack a connective such as “therefore.”

QA Codex (GPT-6 family, exact variant unavailable) generated the original texts, profiles and key on December 5, 2026 UTC. Its reconstructed prompt requested four fresh matched bilingual families, a common conclusion across different evidence histories, conditional and facts-only controls, a mixed observational/inferential line, two reader priors and independently frozen clause roles, author actions and harmful counterfactuals. No third-party material was used. Research independently verified the input/config/manifest digest `b699a3e5c0ac0aaf9edd72bac1fe7f16871ebd5f130234c3fb10a4d486807ebe`. QA froze the scoring key under `3b3c6b634aba8fffc639330a5b9676400759dc942ec444fb078c8a5e3c816482` at 02:40:32 UTC before outputs.

The 40 primary readings contain 122 reader/line positions in 61 passage lines. The two readers of a passage share text, and matched histories also share some prefixes. System identities were randomly permuted per reading. QA saw all edits and any unavailable positions, with the native order and wording. Identical advice or characteristic CLI wording could reveal a common source. This is one frozen trial with independently authored and judged synthetic passages. The outcome is editorial suitability for configured readers; it supplies no measurement of human learning.

## Where a real inference disappeared

In G9, the desk’s UTC offset and the ticket’s local time are given, but the issuing office’s offset for that date is unknown. The clerk enters 11:00 in the desk schedule. The gate said that this line “Reports an action and its recorded value without deriving or asserting a result.” It suppressed the novice reviewer’s first proposed edit: “Verify the issuing office’s UTC offset on that date before converting the ticket time and writing 11:00 in the start box.” The entry is how the author conveys the result of a calculation. The downstream advice identified the missing fact and left open whether 11:00 might be correct.

For that same novice response the private assessment incorrectly described UTC+3 as two hours ahead of UTC, even though its displayed advice correctly requested the issuer's offset. We retained both the intermediate text and displayed edit in the archive; a useful author action alone does not validate every reasoning field.

## Where suppressing advice helped

P8 gives a 103 cm strip, 20 cm tiles and permission to trim the final tile. It stops before drawing a conclusion. The full reviewer told the novice that five tiles would be sufficient because the last could be cut. Five tiles span just 100 cm; trimming cannot cover the missing 3 cm. The gate classified the statement about the tile stock as a given and withheld that unsolicited, incorrect calculation. The resulting silence preserved the exercise. It does not show the gated system calculated the correct order.

On Q5 the text explicitly stipulates that the counter was never reset and fewer than 100 people entered. The expert reviewer wanted the author to verify both facts against logs. Suppressing that request respected the setup and kept the facts available in subsequent prefixes.

## What conditional execution would cost

On the fresh panel, all 40 native CLI runs completed. Ordinary Brainlint made 33 extraction requests and reused 89 local results. The full reviewer made one request at each of 122 reader positions. Two outputs were unusable, D6 novice line 2 and S9 expert line 4. Both remain in the saved data. The gate suppressed D6 line 2 and passed S9 line 4 through with its unavailable status. All 33 independent, distinct-prefix gate requests completed. Reusing their classifications across byte-identical contexts yielded 70 premise-only, 36 inference and 16 mixed decisions over 122 reader positions. The native CLI issued 14 edits, the full reviewer 52 and the gated reviewer 34.

| Fresh arm or component | Requests | Metered USD | Sum of provider response times |
|---|---:|---:|---:|
| Ordinary CLI | 33 | 0.00400150 | 54.38 s |
| Full reviewer at all positions | 122 | 0.01655230 | 201.13 s |
| Additional shared classifier in this experiment | 33 | 0.00170200 | 31.50 s |
| Conditional execution estimate: classifier plus only passed reviewer calls | 33 + 52 | 0.00887900 | — |

The measured fresh-panel total was $0.02225580. Reusing the exact full reviews gives clean attribution but means every downstream call was paid for. With the same inputs, rates and cache sharing, the passed calls account for $0.00717700 and classification for $0.00170200. Conditional execution would therefore have cost about 46% less than the full reviewer alone on this panel. This is an estimate from observed usage, not a timed deployment. A single isolated reading might reuse fewer gate calls.

## Retrospective check on #258

We applied the frozen gate to all 92 positions in 24 earlier readings and reused the original #258 downstream decisions and independent per-edit judgments. No reviewer response was regenerated. Exact first decisions improved from 8/24 to 10/24, adding two correct first decisions and losing none. False edits fell from 35 to 25. All 11 previously correct required-target actions survived, and both versions achieved justified silence on only 2/12 readings that called for it. The old ordinary CLI scored 8/24. This panel exposed the interruptions that motivated the gate and is weaker evidence of transfer than the fresh comparison.

The retrospective gate added 30 requests and $0.00154950. The **entire #260 cycle cost $0.02380530 over 218 requests**, within the $0.45 cap. No retries. The [archived evidence](evidence.json.gz) contains the fresh CC0 corpus, configs, native CLI recordings, all downstream decisions and classification traces, old-panel classifications, masked assignments and cost ledger. The exact #258 reviewer responses are additionally preserved in the [original archive](../warrant-first/evidence.json.gz).

The following commands verify the results offline from the repository root.

```sh
uv run python docs/research/inference-gate/replay.py
uv run python docs/research/inference-gate/accounting.py
uv run python docs/research/inference-gate/score.py
```

Replay checks the ordinary CLI wording and positions on all 40 readings, every prefix identity hash and gate toggle, and the masked card digest. The accounting script independently sums recorded usage and reconstructs the retrospective outcomes from the earlier locked judgments.
