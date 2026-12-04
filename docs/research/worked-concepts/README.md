# Which operation did the example teach?

Keep the shipped setting pending a stronger transfer test. In three matched pairs, requiring a named concept and literal evidence removed a spurious promotion of clip inventory. It accepted one of three worked prefixes. The two failures have different causes: one response rewrote an identifier, and another supplied a plausible subtraction that the passage never expressed in those words. Treating either failure as evidence that a writer omitted a step would over-warn.

## What was compared

QA supplied six original CC0-1.0 passages on December 4, 2026, produced by its Codex GPT-6 agent for #215. Each pair shares a task and a later rule. Only the opening changes. Two pairs concern the same spatial operation in English and Russian. The third concerns recording duration in Russian. Task and repair are at lines 3 and 5, respectively. Two simulated readers can already do the arithmetic. Only the knowledgeable reader starts with the target domain rule. These twelve reader–passage combinations share six texts, three task wordings and two operation families. [Inputs and priors](inputs.json) · [QA provenance](https://github.com/kmmbvnr/brainlint/blob/bb8288d/qa/samples/independent-comprehension/README.md)

All three policies answered the same conditional question. Given the named requirement for line 3, which configured concepts are usable after line 1? A missing requirement predicts a gap. A previously missing requirement available after the later rule predicts repair. Prior-only keeps the initial overlay. Shipped uses the actual extractor, reader update and reader levels from integrated main at `655f73d`. Grounded maintains a separate set of usable concepts, adding an exact configured ID for a worked operation or executable rule. The worked decision must quote the inputs, operation, result and entity from the current sentence. A rule must quote the operation and entity. The model sees both vocabulary entries and the sentence alone. QA placed the target first in all six vocabularies, so this trial cannot exclude an order cue. The script translates Russian identifiers for shipped configuration, which requires ASCII. Production histories and diagnostics are recorded separately. [Frozen protocol](https://github.com/kmmbvnr/brainlint/commit/4be95b3) · [Identifier mapping](https://github.com/kmmbvnr/brainlint/commit/0ee8603)

## Evidence at acquisition

| Case | Line 1 | Shipped novice mastery at task | Revised evidence decision |
|---|---|---|---|
| M1 | Inventory of trays and dividers | Neither concept | No operation |
| M2 | Four bays, three gaps, one clip per gap | Gap count and clip stock | Gap count only |
| M3 | Old log of bays and leftover clips | Neither | No operation |
| M4 | Five trays imply four dividers | Neither | Rejected worked response |
| M5 | Ten minutes including a two-minute pause yield eight recorded minutes | Neither | Rejected worked response |
| M6 | Numbers printed on two objects | Neither | No operation |

In M2 the accepted input and entity both point to “Four bays”. The operation quote “three gaps between them” and result “three clips” are literal. The whole sentence ties clips to gaps, although the selected operation fragment alone omits “one for each gap”. The gate checks substring presence and ID equality. It does not test whether a binding entails the operation. M4's quotes are literal, but `число промежутков` fails exact matching against `число_промежутков`. M5's subtraction quote is paraphrased, and its entity quote points to the tape. These failures stay in the denominator. A richer validator could distinguish an implicitly shown transformation from an invented one, but relaxing the gate on these same examples would require a new test. [Exact responses, source sentences and concept levels](trace.json)

The revised arm returned explicit uncertainty on the shared English final rule (two of twelve sentence decisions, one distinct request). It returned three explicit negatives, two rejected worked responses, one accepted worked response and four accepted rule responses. No malformed responses. The Russian gap-count rule passes the literal check, though its operation quote omits what the reader subtracts one from. The tape rule similarly cites subtraction without its minuend. Inspect the full sentence before treating a passing span check as complete semantic evidence.

## Independent scores

| Conditional probe | Prior only | Shipped state | Grounded state |
|---|---:|---:|---:|
| Novice acquired the demonstrated target | 0/3 | 1/3 | 1/3 |
| Exact novice set of newly usable concepts | 3/6 | 3/6 | 4/6 |
| Correct novice first gaps on incidental prefixes | 3/3 | 3/3 | 3/3 |
| False novice first gaps on worked prefixes | 3/3 | 2/3 | 2/3 |
| Genuine later repairs at line 5 | 0/3 | 0/3 | 2/3 |
| False repair links on worked controls | 0/3 | 0/3 | 2/3 |
| False neighboring concept promotion, both readers | 0/12 | 2/12 | 0/12 |

All three overlays preserved prior target competence and predicted no gap or repair for all six knowledgeable-reader trials. Only shipped acquired an extra stock concept for one knowledgeable reader. Grounded correctly linked novice repairs on M1 and M6, abstained on M3's final rule, and incorrectly linked M4 and M5 after rejecting their worked prefixes. The arithmetic on repairs keeps genuine and false links separate. [Independent QA score, frozen key references and reconstructed authoring prompt](https://github.com/kmmbvnr/brainlint/issues/214#issuecomment-7418277579)

QA's reconstructed generation instruction called for original English/Russian matched pairs, a fixed quantitative task, a worked transformation written in words versus incidental mentions, a neighboring unworked concept, two priors and a delayed repair. The supplemental pair changed to tape duration. QA fixed acquisition, gap and repair judgments before seeing model output.

## Actual shipped localization

The ordinary pipeline generated a novice gap at line 3 on M1 and M3, missed M6, and raised the same location on the worked controls M4 and M5. For M1 the explanation asks for the number of internal gaps. For M3 it says that last week's clips must still be available, a different issue that also produces a gap for the knowledgeable reader. On the three expected novice gaps this gives two location hits and one correct operation explanation. The two worked controls and knowledgeable M3 account for three false gap locations among nine expected negatives. There were zero explicit repair events on the three expected repairs. Viewed through its supplied target, shipped mastery alone would predict a novice gap on M6. Its task extraction supplied no prerequisite. The end-to-end miss shows the importance of measuring the actual requirement extractor as well as the state update. [Per-reader histories and diagnostics](trace.json)

## Replay and limits

From the repository root, run `env -u OPENAI_API_KEY BRAINLINT_OFFLINE=1 uv run python -m scripts.worked_concepts > /tmp/worked-concepts.json`, then `cmp /tmp/worked-concepts.json docs/research/worked-concepts/trace.json`. The default transport only reads recorded responses. The frozen run used 27 distinct gpt-6-luna calls, 26,032 input tokens including 20,700 cached, and 3,167 output tokens. Estimated spend was $0.00232370 against the $0.03 cap. No paid retries. [Metered records](responses.json)

The reported outcome is agreement with an independent editorial judgment of what each passage supplies. To measure reader learning, ask novice and experienced participants for an unaided answer on fresh quantities and a reason for the operation after randomized worked or incidental prefixes. Sweller and Cooper measured errors and time on subsequent algebra problems; in Experiment 3 participants lacked access to the example sheet during the test. That distinction matters when using a source citation as an indicator of acquisition. [Sweller and Cooper, original experimental report](https://www.scribd.com/document/983089028/1985-Sweller-Cooper-WE-Problem-Solving-in-Algebra)

