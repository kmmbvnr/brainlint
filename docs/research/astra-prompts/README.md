# Can a prompt cover a long-guide review?

P, D and E are candidates for broad discovery. For an author pasting a whole guide,
[D](../../../prompts/brainlint-prompts.md#paste-a-guide) is the simpler
candidate. It needs fresh confirmation. Keep the CLI for repeatable
diagnostics, source offsets and CI. No production changes.

| Workflow | Useful recall | Jointly useful / emitted | Joint harm | Exact primary quote |
|---|---:|---:|---:|---:|
| P · #475 plain | 67.3% | 59/63 | 0 | 63/63 |
| Q · #475 focused | 46.1% | 29/32 | 0 | 32/32 |
| A · #477 0A | 32.3% | 17/17 | 0 | 9/17 |
| B · #477 0B | 4.6% | 2/2 | 0 | 0/2 |
| C · first revision | 28.9% | 23/23 | 0 | 16/23 |
| L · CLI with Luna | 0.9% | 40/149 | 3 | Native positions |
| D · exploratory paste | 63.9% | 60/62 | 0 | 62/62 |
| E · exploratory paste with checks | 59.9% | 54/54 | 0 | 52/54 |

**Limits of the ratings.** Two fresh GPT-6 Codex agents marked needs and
later matched and rated the answers. Their exact model build was not logged.
We cannot establish model independence from Astra. Both read Django in full
before generation. The final 110-item Django packets were saved at 05:31:32
Almaty time. The agents relied on their earlier read, marks and masked
packets without reopening that source. The complete vote files followed at
05:31:56 and 05:32:02. These rapid ratings are weak evidence for technical
correctness. The local manifest dates to 05:18 before the first replies.
Its digest became public at 05:30, after collection had begun.

Both readers accepted 244/253 Astra comments, with no harm vote from
either. This near-ceiling result does not distinguish precision or safety
between the prompts. In #475 other judges accepted 57% for the plain
question on different guides with Sonnet.

| Prompt | P | D | E | Q | C | A | B |
|---|---:|---:|---:|---:|---:|---:|---:|
| Comments per guide | 10.5 | 10.3 | 9.0 | 5.3 | 3.8 | 2.8 | 0.3 |
| Useful marked hits per comment, averaged over keys | 0.42 | 0.41 | 0.45 | 0.58 | 0.46 | 0.76 | 1.00 |

Coverage generally rose with output volume. A covered fewer needs with
shorter lists. P and D have no demonstrated advantage per comment.
B emitted only two comments. The [reviewer's guide bootstrap within
languages](https://github.com/kmmbvnr/brainlint/pull/478) gave P minus D
+3.4 points [−5.5, +13.6] and P minus E +7.4 [−4.0, +20.2]. These data
do not establish an order among P, D and E.

**The first revision failed the planned criterion.** C delivered more
useful comments than A but covered fewer original needs. A was selective
and B was silent on four guides. The two B suggestions were judged useful
even though neither main quote matched literally. Free-form output
often shortened a quote or changed markup. The earlier #475 results
do not describe these two published prompts.

**A practical trade-off.** D returned 62 comments and 57 quotes occurred
exactly once. E returned 54 comments, all judged useful, and 50 unique
matches. P and Q supplied correct line/quote pairs for all 95 findings.
A user with numbered text can disambiguate repeated quotes that way.
No joint harm on a small panel does not establish safety.

**Long guides.** On the 2,138-line Django page D reached 52.3% and E
61.4%. On the 1,607-line React page D reached 42.9% and E 28.6%.
In the final third of the six guides, D covered 18/36 reader marks and
E covered 22/36. This exploratory breakdown counts each reader's marks
separately. Content and position vary together. The numbers cannot
establish an attention effect.

**Why the CLI result looks so low.** 138 of its 149 warnings were term
glosses. The readers accepted 40 actions, mostly outside their initial
keys. Only one reader matched any CLI diagnoses, at Fastify line 787
and SvelteKit line 693. Only the former received two useful votes.
Match recall before action filtering was 2.0%. The 0.9% result concerns
coverage of these particular keys, not a fraction of correct warnings.
Neither the reader marks nor the CLI cover every plausible difficulty.

Both readers flagged three CLI actions as harmful. On [SvelteKit](sources/en3/guide.txt)
line 200 the proposed gloss confused data from the paired server load
with data from earlier loads. At line 575 it suggested automatic tracking
of every data source. On [Django](sources/en1/guide.txt) line 1050 it
implied that a lookup modifies keys. These are judgments of supplied
advice. A later writing model could make different edits. No downstream
writing pass or author outcome was measured.

**Spend.** All 42 guide responses and 30 probe responses completed on
gpt-6-astra ($8.656905). All six CLI runs completed with 2,577 metered
calls ($1.127308). Total $9.784213 of $23, including the supplementary
runs. Reserving $9.79 leaves $18.10 of the prior $27.89. This excludes
unmetered reader sessions. The comparison is descriptive and too small
for a release decision.

## Design

[Protocol](protocol.md) · [first reads](first.md) · [sources and licenses](sources.md) · [role and goal](profiles.json) · [results](tables.md)

Three English and three Russian technical guides, 670–2,138 physical lines
and 2,402–9,566 words including code and markup. One run per guide per
workflow. This is a new convenience sample. A page is the unit, not a
finding. The longer pages still fit a single request. Nothing here tests
book-length input, context truncation or a real author using the tool.

| Key | Workflow |
|---|---|
| P | Exact #475 plain request, numbered input |
| Q | Exact #475 focused request, numbered input |
| A | Published [#477 version](original.md) 0A, free-form response |
| B | Published #477 version 0B, up to ten findings |
| C | [Pre-run alternative](candidate.txt), task decisions, free-form response |
| L | Shipped CLI with Luna and an explicit reader profile |
| D | Exploratory plain paste, open question, JSON output |
| E | Exploratory plain paste, additional checks, JSON output |

Astra ran in independent Responses requests at low effort. All six
guides used the same 7,000 output token limit per request. P and Q use
language-specific instructions and numbered nonblank lines. A, B, C, D
and E use the same original English header with the complete unnumbered
source and no supplied belief. D and E were added **after seeing the
first outputs**, before matching. They reuse these guides. Their
[separate protocol](supplement.md) cannot confirm the original hypothesis.
P, Q, D and E ask for at most 12 items. Prompt comparisons across formats
measure bundles of changes. They do not isolate the effect of JSON,
language, line numbers, safety instructions or response length.

L uses the repository CLI at af57e92 with gpt-6-luna, one target persona,
the role as background, the same goal and no misconception. The #464
in-process recording wrapper selects RST for Django and Markdown for the
other pages. We scored the CLI's delivered diagnoses and edits. The CLI
and prompts differ in model, parsing, visibility of later text, types of
checks and the form of advice. These differences matter when comparing
the two workflows. This experiment cannot establish a causal advantage
for a model or a particular prompt component.

## Scoring

Two isolated Codex readers marked 38 and 46 difficulties before collection.
They had no shared conversation. Neither marked a complete task blocker.
This matters for 0B, which explicitly asks for blockers. A silent answer
can follow that instruction while missing realistic sources of confusion.
This panel cannot establish sensitivity to catastrophic omissions.

Both readers then received [the same instructions](ballot.md), a separately
shuffled list of individual findings, and their own original marks. We
removed method names and rule labels where possible. Free-form wording,
suggested edits and JSON-like fields can still reveal the workflow.
The readers also judged usefulness and harm. Their views are correlated
with the keys, and neither reader is a human. Each rating is a one-based
mark index (0 for no match) and Y, N or H. The two keys are never pooled
by line. A new useful finding outside a key contributes to useful share
but earns no recall credit.

For useful recall each need counts once per reader and guide if matched
and both readers approve the proposed action. Match recall ignores advice
quality. Average the two reader scores per guide, then the six guides
equally. Useful share counts all emitted items with two approvals divided
by all emitted items. Joint harm requires two H votes. Disagreements on
usefulness and harm can overlap. Silence earns zero recall. It is not
evidence of high precision. No confidence claim or release decision
follows from one reading per guide.

For JSON we check the quote field verbatim. For free-form responses we
identified the primary evidence line for each item in the archived answer,
then extracted the quoted passage, excluding section names and later
references. See LOCATION in [replayastra.py](replayastra.py). Exact means
a literal substring in the source, including case, Markdown and whitespace.
Elisions or line wrapping may fail despite a valid diagnosis. Unique means
one occurrence. These are separate retrieval measures. A literal match
does not validate the claim. CLI evidence uses native positions and is
excluded from this quote comparison.

## Short controls

Each [single-rule probe](checks.json) pairs a short English challenge
with a contrast. We inspected the original replies. These deliberately
simple controls do not test generalization, long-range reading or
rates of false positives.

- LOD003, LOD002 and REF001 raised the intended local question on the
  challenge and stayed silent on the contrast.
- MIS001 stayed silent twice. The first text distinguishes hiding from
  permanent deletion. It may already rebut the supplied belief, so this
  pair is inconclusive. The revised library keeps this diagnosis separate
  from writing an edit.
- QUD001, QUD002, RED001, RED002, LOD001 and MEM001 flagged only the
  challenge. Some returned replacement prose. The short depot case
  tests a competing cue, not actual forgetting. QUD003 grouped the
  verified shared dependency and emitted an empty answer for independent
  ones, as allowed by its silence instruction.
- The three-reader bonus explicitly ordered a cut on the repetition
  example. On the qualified example it retained the payment restriction.
  Neither result warrants automatic deletion. The revised bonus removes
  that instruction. We repeated both probes after revising MIS001, QUD003 and the bonus.
  MIS001 again found no conflict. QUD003 explicitly distinguished the
  independent questions. The bonus now suggested reviewing repetition
  and recognized the payment exception without ordering deletion.
  These are regression checks on seen examples only.

## Reproduction

[Archived calls](runs.json.gz) include exact Astra inputs, replies and
usage, plus CLI recordings. The original library in this directory is
historical evidence and contains superseded advice. Use the [current
library](../../../prompts/brainlint-prompts.md) for actual review.

With repository dependencies installed, run offline from this directory.

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c freeze.sha256
shasum -a 256 -c supplement.sha256
python replayastra.py | diff -u tables.md -
python -m pytest -q .
```

The replay checks exact requests, usage, native CLI findings, all ballot
IDs and the table. Only the live collectors require credentials. Do not
reuse these six guides as a fresh validation set.
