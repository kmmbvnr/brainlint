# Can the reader see why this operation comes next?

A reader can understand an operation as a step toward a goal before it delivers the final answer. Pairing a crate's destination with its assigned depot gives the reader the inputs to check for a mismatch. The scanner need not have identified the misrouted crate yet. Pairing paint colours on the same crate supplies no such reason without a colour-to-depot key.

## Independent reader judgments and ordinary extraction

The PM froze six original two-sentence English and Russian passages and a separate key. Before seeing the key or running extraction, the developer labeled the operation and quoted the goal, property and owner (or identified the absent goal). The six readings agreed with all six PM judgments. These are judgments by two project participants. They do not measure six readers or six successful automated decisions. [Locked readings](https://github.com/kmmbvnr/brainlint/issues/168#issuecomment-7417992451) · [Released key](pm-key.txt)

| Case | PM judgment | Ordinary QUD001 on the operation | What the recording contains |
| --- | --- | --- | --- |
| k1, crate destinations | Quiet | Warn, 3:1 | The prefix opens “Which crate went to the wrong depot?” The operation carries crate and depot forward. The question stays open because pairing is only an intermediate step. |
| k2, parcel addresses | Quiet | Warn, 3:1 | The prefix is an instruction. The operation uses the parcel and introduces the scanner. The claim describes comparing the two addresses. |
| k3, crate paint | Warn | Warn, 3:1 | The same English question stays open. The operation carries the crate forward, but compares paint. |
| k4, office addresses | Warn | Warn, 3:1 | The raw extractor assigns the parcel concept to “адрес другого офиса” (the address of another office). Its stated premise repeats the comparison of office addresses. |
| k5, scanner present | Warn | Warn, 3:1 | The dispatch desk has a scanner. The instrument recurs without a task for the reader. |
| k6, scanner present | Warn | Quiet | All three concepts in the mechanism are used, none introduced. The ordinary QUD001 eligibility test never fires. |

Ordinary output matched 3/6, with two surplus warnings and one silent miss. K2 and k4 both carry **all** preceding concept IDs into the mechanism. The current surfaces and full claims distinguish the owners, but that distinction contradicts the extracted ID in k4. K1 and k3 show why a closed-question test cannot establish motivation: neither operation answers the open question, though one advances it. No forward purpose-to-subtask event occurs in these six traces. An existing procedure-history purpose event explains a previous instruction retrospectively.

## README and earlier contrasts

At 3:89, “It” resolves to Brainlint and “the text” to the tutorial. The two introduced surfaces are “one sentence at a time” and “tracks what the text has explained so far”. The prefix gives the target (where the reader loses the thread); the operation maintains the information available at each candidate sentence. That is a reason to introduce incremental processing here. It does not prove that any particular sentence confused a reader. No prerequisite, open question, closure or recorded purpose event supplies this causal interpretation. The two canonical actor/text references alone are insufficient.

Replaying the earlier 25 cases reproduces all 25 QUD001 candidates, including seven that should be quiet. Of 18 expected candidates, 16 appear as primary QUD001 diagnostics under the replay persona; two English controls (no purpose and other actor) have a candidate without a primary QUD001. The baseline still displays justified warnings on the English and Russian ink-colour and missing-signature cases. Those four controls use supplied extractions. The original README uses a production recording. [Earlier study](../README.md)

The #196 run replays byte-for-byte. Its separately recorded README judgment concedes that tracking may help locate a gap, then asks whether it actually detects the gap. Its entity quote adds a parenthetical absent from the source. Changing quote validation alone would leave that stronger evidentiary demand in place. [#196 results](../../purpose-operation/README.md)

## Replay

Run `BRAINLINT_OFFLINE=1 .venv/bin/python docs/research/purpose-before-mechanism/subtask/replay.py` from the checkout. Each JSON line distinguishes the rule candidate from its displayed location. The six new fixtures are ordinary extract-v3 CLI records on the frozen inputs, with stock reader and passage language. They used 10 new calls and two repeated-prefix cache hits across 12 steps. Estimated spend was $0.00092702 against the $0.012 authorization (12,472 input tokens, 10,002 cached, 1,160 output). All six files completed.

## Separate prospective observation

**Keep #168 open and defer deployment.** Asking what intermediate result advances the task did recover the README judgment. It also hid two justified warnings. In each, the model correctly described what was compared and then asserted a link absent from the prefix. No improvement to quote validation would catch either error.

The fixed rubric received only two source sentences per request. It requested task, operation and affected-entity spans, immediate result, justification and one of three decisions. For the editorial comparison, only a grounded *motivated* decision suppresses an ordinary operation-line warning. An abstention or invalid quote leaves the baseline in place. The developer had already seen all eleven passages and expected judgments before writing the rubric. The model received neither labels nor examples. The independent PM key and the earlier blind developer reading remain separate from this automated evaluation. [Frozen rubric](https://github.com/kmmbvnr/brainlint/commit/2d0b6a5)

| Set | Ordinary decisions matching the expected display | With observation | What changed |
| --- | ---: | ---: | --- |
| Six fresh PM passages | 3/6 | 4/6 | Two surplus warnings removed (k1, k2); one justified warning lost (k3). The missing k6 warning cannot be added by suppression. |
| Recorded README opening | 0/1 | 1/1 | Suppresses 3:89. The intermediate result tracks what has already been explained at each sentence. The model gave its reason in Spanish. |
| Earlier EN/RU ink and signature contrasts | 4/4 | 3/4 | English ink-colour warning lost. Both signature warnings and Russian ink-colour warning survive. |

On k3 the model proposed that a paint-colour match could identify a misrouted crate, without a colour-to-depot key. On English ink it said that checking consecutive numbers helps choose their ink colour. Both decisions passed every span check. On k4 the model quoted a carrier office address and abstained because the prefix never connects those offices to the parcel. This preserves the correct warning despite the ordinary extractor's wrong parcel binding. On k6 the observation correctly found no task, but there was no ordinary warning to retain.

Eleven responses parsed. Nine were grounded non-abstaining decisions, one explicitly abstained (k4), and one unmotivated decision failed literal validation (English signature, uppercase “The” in the entity quote). All five motivated decisions were grounded; three were warranted and two invented a mapping. The independent probe did not repeat k4's parcel/office swap. Its entity span on k2, k5 and k6 describes an owned property (address or destination), rather than naming the owner alone. None of these strings establishes a cross-sentence semantic link by itself. Two reasons were in the wrong language (German for k5, Spanish for README). Leave them out of writer-facing advice.

The remaining twenty earlier cases were replayed with their original ordinary observations; no new relation prediction was purchased for them. Run `BRAINLINT_OFFLINE=1 .venv/bin/python -m scripts.subtask_observation` for the eleven separate observations and their checked source offsets. Eleven new calls cost an estimated $0.00086070 under the separate $0.006 cap (3,307 input tokens, 1,060 output). Total estimated across both arms was $0.00178772.

**Published comparison.** Offline replay of QA #210's three Astronomy orders found no QUD001 in the intact order, QUD001 at 6:1 with the bridge deleted, and QUD001 at 4:1 when the bridge followed the same-face claim. In the delayed order the preceding phenomenon motivates the explanation, without a stated reader goal. This tests a different route to local motivation than the dispatch controls. The Russian Pro Git orders displayed no QUD001. These six ordinary replays received no relation calls and lie outside the eleven-case denominator. The missing repair on the lunar passage is tracked separately. [QA freeze and sources](https://github.com/kmmbvnr/brainlint/commit/4527795) · [Repair issue #211](https://github.com/kmmbvnr/brainlint/issues/211)

Before proposing another suppression, freeze unfamiliar natural continuations in which an intermediate result is necessary, merely topical, or refers to a different owner. Require the observer to identify the next comparison the reader can actually perform with that result, including its other input and where the reader obtained it. Score invented mappings and wrong owners independently from quote validity. The paint and ink failures show exactly what this check would have to distinguish.
