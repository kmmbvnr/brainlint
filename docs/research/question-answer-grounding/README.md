# When may an answer close an open question?

**Decision on #308.** The first candidate removed half of the golden QUD002 false positives but still told authors to add answers already on the page in all eight independent positive controls. We withdrew the runtime change. A second study established which additional evidence can help when a person supplies its meaning, and how the verifier can still be misled. The product defect remains open. [Legacy transfer verdict](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431215151) · [Evidence trial and independent verdict](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431277279)

## Ordinary output with the original observations

We replayed the checked-in golden recordings with unchanged labels. The existing guard checks a named reference from the answer in the question, preserving order, or a prerequisite with source evidence. All proposed relaxations below still start with an extracted ID that refers to an open question.

| Legacy policy | QUD002 hits / misses / FP | QUD003 hits / misses / FP | Hard OK hits / misses |
|---|---|---|---|
| Existing (72b6ce7) | 6 / 0 / 28 | 3 / 0 / 3 | 202 / 100 |
| Accept closure ID alone | 6 / 0 / 0 | 3 / 0 / 0 | 220 / 82 |
| Corroborate the ID by any extracted claim | 6 / 0 / 0 | 3 / 0 / 0 | 220 / 82 |
| Existing guard or a source-grounded shared concept and a claim | 6 / 0 / 8 | 3 / 0 / 0 | 212 / 90 |
| Candidate 6f18a23: existing guard or shared concept with ordered references plus an additional source term in the question and answer | 6 / 0 / 14 | 3 / 0 / 0 | 212 / 90 |

The first two permissive alternatives can close a question on an unrelated claim. A genuine shared subject alone also fails: reporting the weight of a card does not supply its status. The stricter candidate was frozen before independent scoring. On the 12 complete D9 documents it added zero QUD002/003 warning locations. QUD002 reader-locations fell from 55 to 54, with the analogy opener at line 83 of the Russian TLS tutorial no longer flagged. QUD003 stayed at five. Across 34 marks, the aggregate scores remain 1/32 exact rule + line and 14/34 span overlaps. Comparing individual marks found no lost or added exact/overlap matches. The candidate emitted 332 warnings overall, against 334 on the frozen pre-candidate baseline. These measurements use stored extractions. [D9 protocol and original marks](../../../qa/reports/d9-replay/README.md)

QA's separate EN/RU panel has 28 passages large enough for ordinary section-end warnings. Each prose candidate carries an existing closure ID, including wrong-owner/value/field cases. Fenced commands are present in the source and have no separate closure relation. The candidate matched baseline on all 28 open-question histories and QUD002 outputs. All 20 genuine omissions warned at the correct place, but all six true prose answers and both correct commands also warned. Both languages scored 10/14. These supplied observations deliberately leave the coreference evidence absent. A zero-warning answer must actually close the question to count. [Independent QA freeze](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431158065)

In the recorded README (#278), the correct command, help, and empty fenced blocks have different source text but identical recorded prose observations. The readme source explicitly supplies the offline replay/older-format commands. The practical reader can use them. A policy that sees only those historical closure fields cannot distinguish the three fence variants. A source-reading relation judge could in principle distinguish them. Discourse question ownership and whether a given command implements the requested operation are separate problems. [Original README experiment](../question-ownership/README.md)

## Source-anchored feasibility trial

QA independently froze 18 new bilingual passages and withheld judgments. The developer saw the source and candidate evidence, manually annotated what field was requested and supplied, and indicated participant/scope roles. No gold answers were seen before the predictions were locked. The verifier tests these annotations; it does not infer them. The quote-only comparator checks that the nonempty proposed answer actually occurs in the source. The structured comparator also checks requested and supplied field equality, anchored values for each required role and an anchored result. Reversing the source and destination roles or changing the trial scope breaks equality when the annotations preserve the source meaning. No domain terms or question patterns appear in the verifier. [Frozen protocol](protocol.md) · [Verifier](binding.py)

| Outcome on the 18 held judgments | Quote only | Source-grounded fields and roles |
|---|---:|---:|
| True answer closed | 4/4 | 3/4 |
| Nonanswer wrongly closed | 10/14 | 0/14 |
| Correct outcomes (EN / RU) | 4/9 / 4/9 | 9/9 / 8/9 |

The structured arm accepted both valid prose answers and the English command. It rejected the unrelated field, wrong owner/scope, reversed command arguments, wrong item and absent evidence. Exact role values could not link a valid English command to the Russian-language argument names. Inventing a translation in the validator would conceal a new inference. Separately, we corrupted two valid-looking English annotations, swapping source/destination in one and labeling a duration as the requested property in another. Both then closed incorrectly even though every quote was real. The verifier trusts the observer's assignment of meaning and roles. An independently grounded command signature or source-specific value mapping could support a stronger check.

The input SHA-256 is `4389bccbad6c483078cec78c1a39377eb54e15dc4eec72a899515d508849205a`, prediction digest `5eb2bde9acdc231772e9e49387fe1d36b92bc7adfe7f3c55e05381f013996b33`, and QA key digest `a7c9b4f2e35d4585844cf0284a70d2af6f1943031f490c39677e52a5f0f3dd31`. Raw independent passages and annotations were kept local. The repo includes an original card-status example so the comparison can be run without them. [QA record](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431277279)

## Decision needed before a live comparison

No new API calls were made. For a prospective test, use up to 46 short, independently authored public EN/RU passages, with one candidate answer per passage. Freeze 28 legacy-style prose and command contrasts and 18 fresh scope/value/field contrasts before calling the provider. Send only the prefix up to the candidate sentence or code block, including an earlier command signature if one exists. Ask the default model for the requested field, supplied field, participants/positions, value, exact evidence, or an explicit abstention. Use one request per passage, no retries, and a cumulative USD 0.02 hard ceiling enforced before each request by bounding input and output tokens using the configured model prices. Retain incomplete/malformed responses in the denominator. Obtain authorization for the material, maximum requests and spend before this test. No proposal to change the full extraction prompt has been measured.

The pilot would decide whether to build an opt-in, end-to-end extraction trial. Require source-supported substantive gains on both languages' previously missed true answers, including actual commands, while preserving genuinely open negative controls. Report wrong attachments, not just overall accuracy. Passing would still require a newly versioned production extraction prompt, independent controls and cache/replay compatibility before considering a default. A miss or invented attachment keeps the current default and the defect open.

## Reproduction

Use `PYTHONPATH=src BRAINLINT_OFFLINE=1 python -m tests.quality_gate` on the frozen candidate commit 6f18a23 for the ordinary golden and D9 measures. Use the integrated baseline after #307 for the default gate. To exercise the supplied-evidence comparator, run `python docs/research/question-answer-grounding/binding.py docs/research/question-answer-grounding/example.json`. The status reply prints two true decisions and the weight reply prints true only for the quote check. The final study does not alter the baseline, tests, prompt, cache or runtime policy.
