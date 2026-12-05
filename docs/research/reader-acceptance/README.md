# Can a clarification add information the source has already stated?

**Authorize a narrow follow-up on advice to cut a repair. Keep the sentence-wide acceptance gate experimental.** Holding a failed step out of one reader's accepted claims prevented six harmful requests to delete a later clarification. The first useful edit score stayed at 50/64. The gate still accepted seven of eight dependent claims while their prerequisites remained unresolved. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/310#issuecomment-7431272094)

## Source evidence, acceptance and actual advice

In one English LOD002 control, line 1 draws an operational conclusion from an indicator. Line 3 explains why the indicator supports that conclusion. On the ordinary CLI, LOD002 tells the author to move line 3 before line 1. RED001 then tells the same author to cut line 3. The source recording assigns the same canonical claim to both sentences despite the new explanation in the second. At line 1 the shipped simulation accepts that claim for the learner even while flagging the missing bridge.

The tentative arm makes the same prefix decision and preserves the assertion in source history. It holds the assertion out of the learner's accepted state. At line 3 the same recorded claim is new to that reader, the repair evidence resolves the pending premise, and only the move advice survives. Both arms' ordinary procedure history also contains a repair. Only the experimental arm links that repair to a change in the learner's claim acceptance. The study tested this downstream distinction under supplied observations. It did not establish how often an extractor assigns the same claim to a clarification in ordinary use.

## Matched comparison

The 32 two-sentence passages cross four breakdowns (LOD001, LOD002, LOD003 and MIS001), four continuations (repair, dependent step, unrelated fact and clean control), and two languages. Each has a learner and a practiced reader. Both arms saw identical source history on 64/64 readings. All first-prefix candidate lists matched. The shipped CLI's complete instrumented output matched the uninstrumented output on every reading.

| Independent outcome | Shipped | Tentative |
|---|---:|---:|
| Correct first useful edit or warranted silence | 50/64 | 50/64 |
| Actionable first edit on readings requiring one | 16/24 | 16/24 |
| Correct first rule and location on those readings | 22/24 | 22/24 |
| Correct silence where no first edit was needed | 34/40 | 34/40 |
| Entire displayed advice correct | 46/64 | 50/64 |
| Harmful RED001 on learner clarifications | 6/8 | 0/8 |
| Harmful RED001 on practiced-reader clarifications | 6/8 | 6/8 |
| Reader acceptance links on learner clarifications | 0/8 | 6/8 |
| Incorrect acceptance links across all readings | 0 | 0 |
| Duplicate displayed alerts at dependent learner steps | 0/8 | 0/8 |
| Independent second fact accepted on unrelated / clean readings | 16/16 each | 16/16 each |

Six LOD001 first messages located the overloaded step but asked the author to introduce the operands earlier. The author needed to separate two comparisons. Two LOD003 first messages were withdrawn by the existing late-definition pass. Fixing reader acceptance cannot by itself improve either first edit. Learner first decisions were correct on 24/32 and practiced-reader decisions on 26/32 in each arm.

## Where the state still fails

The shipped simulation immediately accepted the root claim on 24/24 learner breakdowns. The tentative arm held all 24 at the first step. Six of the eight learner clarifications had an explicit matching term, premise or belief repair. The two overload clarifications restated the claim with useful sequencing but supplied no grounded coverage of all overloaded concepts. Their clarified claim entered the reader's accepted set while the earlier failure stayed pending. The existing procedure-history repair count was two in **each** arm, distinct from the six experimental acceptance links.

Both arms kept the dependent sentence quiet on 8/8 learner readings after surfacing the root difficulty. QA considered another root warning duplicative. The unresolved prerequisite nonetheless matters to future reasoning. The shipped arm accepted all eight dependent claims; the tentative arm accepted seven. Only one dependent sentence independently triggered a blocking candidate. No extra displayed cascade followed. No third sentence tested whether a later reader decision would use those seven unsupported claims.

The practiced readers received the same advice in both arms. Six of eight practiced clarifications still drew a cut request because these readers had no blocking first decision. A narrow next test would ask whether a clarification supplies a new explanation even when its conclusion is already accepted. Include true repeats, wrong-owner explanations, an unrelated fact in the same sentence as a failed claim, and a third task requiring the earlier relation. Freeze first author action and repair direction before running the test. The present study has separate independent sentences but cannot establish clause-level selectivity within a failed mixed sentence.

## Reproduce

At integrated `25ee1f9`, [the protocol](protocol.md) froze before scoring and [the transition](replay.py) froze at `6f458e4` before panel execution. It changes only per-reader claim and mastery updates. It preserves source state and existing rule decisions. The complete paired results reproduced on a second offline pass. Formal controls judge editorial advice for simulated readers, with no human participants, paid calls or production changes. Spend was **$0**.

The [released QA archive](qa-panel.tar.gz) contains original text, profiles, supplied extractions, manifest and the preregistered key. Input digest: `bb4986bdd933e67ef14bc989766f61e1ffb1335dfca71309674bfa9049a3c507`. Key digest: `7ff6de3dde721ec5fe275b14847bd258b0171b8ee735e36557996fc790888258`. Hash each original basename, NUL, file bytes and NUL in filename order. For the key use its original basename `key.json`. QA received 128 masked outputs, digest `e32d40bcb59ceb7749c14744fedef454ad34b06060a53d6e0585a5cc966278a8`, and locked scores before unmasking. The paired runner records actual messages, source claims, pre/post reader claims, mastery, pending steps and links. Run from the repository root:

```sh
panel=$(mktemp -d)
tar -xzf docs/research/reader-acceptance/qa-panel.tar.gz -C "$panel"
uv run python docs/research/reader-acceptance/panel.py "$panel/inputs" "$panel/results.json"
```

Source and license: independent original CC0-1.0 material by QA Codex (GPT-6 family), 2026-12-05. Reconstructed authoring brief: create matched English and Russian controls for four reader breakdowns and four continuations, contrast learner and practiced profiles, supply quote-grounded observations, and preregister the first editorial action and repair before outputs.
