# Does a reader's previous state improve the next editorial decision?

This paired study gives a reader model its own accepted history before it reads the next sentence. Twelve six-sentence readings cover two independently authored EN/RU procedure families. Both arms see the same source prefix, reader prior and purpose. Both generate their own claims, rules, questions, gaps and edits; only the feedback arm sees its previous accepted entries. No arm gets QA's expected decisions. The measured author-facing output comes from the experimental [renderer](advice.py), which emits each accepted edit and suggests moving an existing explanation when a later source repairs a recorded gap.

## Results and recommendation

**Keep full ledger feedback out of the default editing workflow.** Independent QA scored the actual first author decision at 4/12 in both arms. Feedback improved the internal judgment at the first decision from 9/12 to 12/12, yet both arms warned during eight of the twelve observations. All twelve final application judgments were correct in each arm. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/250#issuecomment-7422327860)

| Independent QA measure | Prefix only | Prefix plus reader history |
|---|---:|---:|
| Correct first edit or appropriate silence | 4/12 | 4/12 |
| Correct first edit when an edit was needed | 2/8 | 0/8 |
| Appropriate silence when the rule was supplied or known | 2/4 | 4/4 |
| Correct modeled judgment at first dependency (line 4) | 9/12 | 12/12 |
| Correct modeled judgment at next application (line 6) | 12/12 | 12/12 |
| Actual correct linked repair in the two late-rule readings | 0/2 | 2/2 |
| Misplaced author instructions across 72 positions | 10 | 10 |
| Repeated mapping advice, QA count across all readings | 10 | 15 |
| Invalid closures of the opening question | 1 | 8 |

Feedback traded the two correct first warnings in the conjecture cases for two correctly quiet prior-knowledge cases. In the English conjecture case the prefix arm's second edit switched to Spanish and elevated a visitor's guess to fact. The feedback arm also prematurely treated that conjecture as answering the question. Neither arm applied a wrong-owner rule or a conjecture in a demonstrably wrong final decision in these controls. An incorrect early event is recorded separately from proof that it caused a later error. [Locked case-level judgments](qa-scores.json) · [Frozen key](qa-key.json) · [Arm assignments](arm-key.json)

The scoped result is worth retaining: a correct, source-grounded rule plus an accepted earlier block can produce a useful **move the later explanation** edit. Both conditions matter. Feedback offered two correct repair actions but introduced more false question closures, and removal of a previous block could redirect a repair to an irrelevant observation. These runs do not warrant a production switch. A narrower follow-up would compare fallback matching and validation of *existing* gaps directly against the shipped repair path, on additional late-rule cases and wrong-owner controls, before changing it.

## One late rule, step by step

In T4 an English reader can identify the records but does not know what a fork mark means in the kiln log. At line 3 Birch has a mark. The text has supplied an observation and no convention. The feedback ledger mistakenly records a block while the observation is still being introduced. It also incorrectly closes the reader's question about which rack completed firing.

| New source | State before reading | Judgment and accepted change | Author action or next dependency |
|---|---|---|---|
| 4. Birch is declared to have completed firing. | The ledger contains Birch's mark and no usable firing rule. | Blocked. Record the text's claim separately from the unresolved implication at line 4. | Explain that a fork mark in this log certifies completion. |
| 5. The clerk marks a rack only after its firing cycle finishes. | The line-4 gap is still present. | Ready. Accept a source-quoted firing rule for the kiln log and a repair from 5 to 4. | Suggest moving line 5 before line 4. Keep the original prefix judgment in history. |
| 6. Elm has the same log mark and is declared finished. | The new rule, its owner, its source line and the earlier repair are available. | Ready for this new application. The judgment cites line 5. | No new missing-rule edit. Both arms cite line 5 here; the observed difference concerns the repair history, not better final prediction. |

The preregistered deletion check removed only the accepted line-4 block before presenting the same line 5 with the rest of the feedback ledger intact. The model still learned the rule but proposed repairing line 3. Because that premature block existed, the renderer now told the author to move the explanation ahead of the observation. The full run instead pointed to the actual dependency at 4. This is a concrete downstream edit that changed when a single previous update was removed. The model was sampled once per condition; acceptance also requires that the referenced block exist. [Deletion records](ablation.json)

The earliest observable difference in D7 is response availability at line 1 (control failed JSON decoding, feedback recorded the question). The first subsequent comparable semantic difference occurs at line 2. Control says ready; feedback says observe. Both accept the stated rule, and neither issues an edit there. Deleting the earlier question from the feedback ledger left the line-2 observe judgment unchanged. A changed status alone did not improve author advice.

## Why the repair count changed

At line 5, both arms' *raw* responses named the correct earlier sentence in **both** delayed-rule readings (T4 and N1). Feedback produced two usable author-facing links because it had accepted the relevant blocks at line 4. On T4 the control's line-4 response was malformed. On N1 control judged line 4 blocked but used a quote from line 3 as its target; the verifier rejected that block. The control therefore had nothing valid to attach its later repair to. This distinction matters when deciding which production component to change. The published Brainlint pipeline already tracks grounded repairs to previous gaps (#211); duplicating the full experimental ledger is not required by this result.

## Reproduction and limits

The [frozen protocol](protocol.md) includes the QA manifest hashes, pre-call choices and synthetic input provenance. Run `PYTHONPATH=. uv run python docs/research/reader-feedback/verify.py` to replay all 24 ordered traces, author edits and deletion checks with the public response archive, offline and without credentials. [Text and priors](inputs.json) · [Rendered outcomes](outcomes.json) · [Usage by prefix](usage.json)

There were 144 paired positions, 72 per arm. Each arm used 58 unique requests and reused 14 identical requests. The two deletion requests brought the billed count to 118. Estimated spend was $0.0081479 for prefix, $0.0093450 for feedback and $0.0003204 for deletion, **$0.0178133** of the $0.10 cap. All returned model IDs were gpt-6-luna, standard service tier, effort none. The ledger counts 92,888 input and 17,049 output tokens. Eight control positions faced malformed JSON from three unique requests; feedback had none. These positions stay in the end-to-end denominator. A missing result is unavailable, not an informed decision to withhold a warning.

Median measured request-to-decoded-response latency was 1.52 seconds for 55 decoded, uncached control requests and 1.40 seconds for all 58 uncached feedback requests. Their accumulated measured times were 83.29 and 84.63 seconds. The timer did not retain durations for the three malformed control requests, so control's total is a lower bound. The study measures this profile simulation and one sample per distinct request; twelve related readings do not represent twelve independent domains or observed human outcomes.
