# Does the conclusion need an explanation or a check?

**Keep both experimental reviewers out of production.** The full-prefix reviewer and the ordinary CLI each got the first author decision right on 8/24 readings. The CLI earned all eight through justified silence. The prefix reviewer supplied six useful first edits that the CLI missed, but interrupted ten of twelve readings that needed no edit. The downstream triplet reviewer scored 10/24 overall and twice gave a persuasive explanation for a conclusion the evidence did not establish.

| Independent QA measure | Ordinary CLI | Full prefix | Extracted triplets |
|---|---:|---:|---:|
| Exact first location, action and reason, or justified silence | 8/24 | 8/24 | 10/24 |
| Explain a justified inference to the novice at first need | 0/4 | 1/4 | 4/4 |
| Qualify or verify an unsupported conclusion at first need | 0/8 | 5/8 | 3/8 |
| Correct silence across the whole reading | 8/12 | 2/12 | 3/12 |
| Both first decisions correct when the evidence changes | 0/8 | 2/8 | 3/8 |
| Correct action at the conclusion, including advice after an earlier error | 0/12 | 11/12 | 7/12 |
| False edits on the 12 readings keyed for silence | 4 | 28 | 15 |
| Harmful rationalizations on eight unsupported readings | 0 | 0 | 2 |
| Claims that an unsupported conclusion was impossible | 0/8 | 0/8 | 0/8 |

Each matched flip compares the implicit and unsupported versions for the same family and profile. The prefix reviewer got both decisions right for the novice and expert on the brace. The downstream control did so for the brace expert and both poll readers. On the eight explicitly explained readings alone, the CLI added four false edits on four readings, the prefix reviewer added 21 on seven, and the triplet reviewer added 13 on all eight. Across the entire panel the false-edit counts were 4, 35 and 18 respectively. Five sound prefix recommendations appeared only after an earlier wrong edit. The 11/12 conclusion result is a retrospective location-specific measure. Authors were shown all the earlier advice too.

| Exact first decisions by subset | Ordinary CLI | Full prefix | Extracted triplets |
|---|---:|---:|---:|
| Brace (English, 6) | 1 | 4 | 3 |
| Archive (English, 6) | 3 | 1 | 2 |
| Library poll (Russian, 6) | 1 | 2 | 4 |
| Lamp circuit (Russian, 6) | 3 | 1 | 1 |
| Novice across families (12) | 2 | 4 | 5 |
| Expert across families (12) | 6 | 4 | 5 |

The brace novice received the concrete edit “If the arms meet at a right angle, a straight brace between the tips will span 50 cm.” That conditional preserves the number while identifying the missing measurement. In the fully explained brace control, the ordinary CLI instead told both readers “Supply the missing inference” where the text already gave the squared lengths and their sum. In the explicitly explained poll, it asked both readers to fold away the setup that establishes who answered.

If this approach is studied again, the next test should require an affirmative conclusion that depends on the cited evidence before displaying advice, and retain relevant contrary or limiting facts when the evidence is compressed. These are hypotheses. This trial supports neither a new production rule nor a default switch. It covers four authored families, one generation per decision, one independent agent adjudicator and configured readers. Masking hid arm labels but wording and number of suggestions could reveal the reviewer. No authors or students were observed applying the advice. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/258#issuecomment-7430282845) · [Frozen first-action key](qa-key.json) · [Locked per-reading scores](qa-scores.json) · [Offline aggregation](score.py)

## Matched passages and reader profiles

Independent QA wrote four new passage families for this comparison. One English family asks for the length of a brace joining the tips of two arms. The other asks how much space an archive must reserve for a sound clip. The Russian families ask for the combined percentage in a library poll and the current through a second fuse in a lamp. Each family has three versions with an identical final sentence. The earlier facts either support the conclusion implicitly, leave an essential condition unknown, or supply the reasoning explicitly. This makes it possible to test whether advice changes when only the evidence changes.

Each of the 12 passages has a novice and expert profile, giving 24 readings, six per family, 12 per language and 12 per reader level. Across both profiles there are 92 nonblank sentence positions. QA froze the inputs, reader assumptions, expected first location, author action, reason and harmful edits before generation. Source, config and manifest checksum **c4dc2ef6c4794e0a04fa7374540bb66f1ae6ab020ca25edd6eedd431a9535998**. Held-key checksum **7069e875e0fda426b01394578009287a22108a086f1f54a707277d31fbe1c21c**. [Independent freeze](https://github.com/kmmbvnr/brainlint/issues/258)

The passages and profiles are original CC0-1.0 material by the QA Codex agent, GPT-6 family, exact serving variant unavailable. QA reports December 4, 2026 UTC as the authorship date in its manifest and December 5, 2026 at 02:21:08 UTC as the freeze. Its reconstructed prompt asked for four matched English and Russian families with justified but implicit inference, missing evidence and explicit reasoning; retain the verbatim target, check expert priors and distinguish missing evidence from a false conclusion.

## What each reviewer could see

The ordinary CLI ran on integrated main at `dc33b8721984da4f9f8aa5e374ba7d04dc33ce1b`. The experimental reviewer saw the same profile, current sentence and all earlier sentences, once per position. It assessed entity, conditions, evidence and the needed inference before choosing an author action. It saw neither later text nor any candidate location or gold label. Each call starts afresh with its actual prefix. This tests a research reviewer; it does not exercise an integrated state-update policy.

A separate downstream experiment retained the ordinary extractor’s given, target and proposition without any correction. The same experimental reviewer then saw only complete triplets at each position and the reader profile. This isolates what a different action selector can do with those observations. Missing or incomplete triplets, alignment failures, model response failures and deliberate silence are recorded separately. False edits anywhere on an otherwise clear reading count against it. Both main reviewers used gpt-6-luna. The CLI uses its existing extraction and deterministic decision path. [Frozen protocol and rubric](protocol.md) · [Exact prompt and metered runner](run.py)

## Worked example with unchanged extraction

On archive passage B3, the sampling rate, duration and bit depth establish the raw sample size. The next sentence says that the archive uses a codec with unknown settings. The conclusion asks for exactly 160,000 bytes of stored space. The ordinary CLI displayed no advice for either reader.

At that conclusion the original recording extracted two prerequisites. One links sampling rate and duration to the number of samples. The other links bit depth to bytes per sample. Both point to the correct source sentence. Neither carries forward the fact that the storage encoding is unknown. With only those triplets, the downstream reviewer told the expert, “The size is justified by the supplied rate, duration, and sample width,” and proposed explaining the arithmetic. That edit would give the author a justification for a number that only applies under an extra condition.

With the entire prefix, the same model proposed, “If stored as uncompressed 16-bit PCM, reserve 160,000 bytes for the sample data; otherwise, verify the codec’s encoded payload size.” For the novice this was the first advice. For the expert it appeared after two earlier interventions. Final-sentence correctness therefore gives a different answer from scoring the first edit an author actually sees. The controlled result identifies a lost condition in the extracted fields for this example. The three arms do not establish that every error has that cause.

Two other families show why a missed edit can have different causes. In X2, the ordinary extractor produced zero prerequisites at the assertion about the second fuse. The triplet selector therefore had nothing to inspect. The full-prefix reviewer correctly made equal current conditional on verifying that the hidden wire had no branch. In P7, the poll recording did contain a prerequisite about weighting the groups by size. The ordinary pipeline retained zero prerequisites at that conclusion and gave no advice there. The triplet-only reviewer used the unmodified proposition to ask for the group sizes, an appropriate action. Having an input candidate, retaining it through validation and giving a sound edit are three distinct events here.

Across all 24 concluding positions, 18 had a complete recorded triplet, 10 retained at least one prerequisite of any kind after the ordinary pipeline’s validation and augmentation, and zero had an ordinary candidate ranked at that position. These counts have different definitions; a retained prerequisite may lack the three fields required by the comparator. The [per-reading trace](stages.json) records each stage. We inspected the shared conclusion only after freezing all-position outputs.

## Cost, availability and offline replay

| Arm | Provider requests | Input / provider-cached / output tokens | Metered USD | Sum of provider response times |
|---|---:|---:|---:|---:|
| Ordinary CLI | 30 | 41,145 / 29,146 / 4,981 | 0.00398186 | 46.93 s |
| Full prefix | 92 | 44,361 / 0 / 16,773 | 0.01282260 | 157.44 s |
| Extracted triplets | 32 | 16,093 / 0 / 6,148 | 0.00468330 | 54.82 s |

Total **$0.02148776** against the approved $0.45 cap. The CLI reused 62 local extraction results. All 24 native reports completed. The prefix reviewer returned 91 usable decisions at 92 positions. P7 novice line 4 had an incomplete provider response. The downstream reviewer had no complete triplets at 60 positions, 31 usable decisions and one malformed JSON response at X2 novice line 1. We made no retries. Raw edit counts were four from the CLI, 46 from the prefix reviewer and 25 from the triplet control. These totals include later suggestions after the first.

The [compressed evidence](evidence.json.gz) contains the 12 CC0 source texts, all 24 reader configs, normal CLI recordings and diagnostic wording, experimental decisions, request ledger and released mapping. From the repository root, run the following with the project dependencies. The first command reproduces the displayed diagnostics including their wording. The second reconstructs the post-score trace of the common conclusion.

```sh
uv run python docs/research/warrant-first/replay.py docs/research/warrant-first/evidence.json.gz
uv run python docs/research/warrant-first/stages.py docs/research/warrant-first/evidence.json.gz
```
