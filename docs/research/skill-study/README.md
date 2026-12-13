# Can independent readers replace the shipped CLI?

[Question](https://github.com/kmmbvnr/brainlint/issues/464) ·
[Protocol](protocol.md) · [Methods and replay](methods.md) ·
[Results](tables.md) · [Eight documents](sources.md) · [Skill](brainlint-study/SKILL.md)

**With gpt-6-luna at low effort, the CLI and the study skill found
different problems.** Test complementary detectors. Keep a reproducible
term check and evaluate a whole-text reader for missing steps and
wrong expectations. Every arm missed most marked needs. Even the best
matched only 12 of 90 opportunities and missed 78.

On the [205 proposals with original ballots](sensitivity.md), Luna
and Qwen confirmed 17 CLI diagnoses versus 12 for checked D. The
useful edit gap nearly disappears (12 versus 10). Pairing Luna with
Haiku on those same proposals yields 24 versus 10 diagnoses and 17
versus five useful edits. Direction holds, magnitude depends on judges.
Four recovered packets bring Qwen to 42 complete packets. The full
analysis below pairs Luna with Haiku throughout.

## Detection comes first

Each arm read eight new developer documentation excerpts with a new
and an informed reader three times each. Two independent initial
readers shared 30 keyed needs. The 90 opportunities below include
repeats. Ten of the 30 needs were explained later. Keep separate
the count of correct diagnoses anywhere and the stricter test of
identifying the same need on its original physical line.

| Arm | Messages | Joint diagnoses | Matched needs / 90 | Informed messages | Useful edits | Harm |
|---|---:|---:|---:|---:|---:|---:|
| A shipped CLI | 200 | 70 | 12 | 10 | 43 | 9 |
| B single call | 32 | 19 | 1 | 13 | 10 | 0 |
| C whole reader before checker | 48 | 29 | 8 | 28 | 17 | 1 |
| C checked | 21 | 14 | 5 | 10 | 7 | 0 |
| D sequential reader before checker | 75 | 21 | 5 | 27 | 13 | 0 |
| D checked | 29 | 16 | 4 | 9 | 8 | 0 |

D lost 1.125 confirmed diagnoses per reading against A (paired 95%
interval −1.708 to −0.604). It matched zero of 42 English opportunities
and four of 48 Russian ones versus four and eight for A. Exact lines
penalize nearby locations. Informed readers can have real needs.
The rows are dependent, with only four documents per language.

## Exploratory breakdown by proposed rule

[Confirmed diagnoses / messages](tables.md#exploratory-diagnoses--messages-by-proposed-rule)
include repeat runs. Judges saw reasons without rule labels.

| Proposed rule | CLI | Whole reader before checking | Sequential reader before checking |
|---|---:|---:|---:|
| LOD003 | 66/174 | 5/8 | 6/12 |
| LOD002 | 0/1 | 16/27 | 6/39 |
| MIS001 | 3/4 | 7/12 | 6/14 |
| REF001 | 1/5 | 1/1 | 3/9 |
| RED001 | 0/16 | 0/0 | 0/1 |

Across runs A had 45 distinct confirmed document/profile/line triples,
B plus both unchecked readers had 39, with eight in common. Sharing
a line need not mean identifying the same problem. Pooling three
strategies gives extra opportunities. Test complementary coverage
on fresh material before combining messages or estimating a gain.

In [#424](../d9-direct-vs-iterative/README.md) direct Astra produced
43 helpful warnings on 12 documents versus 44–47 for CLI. Different
tasks and models prevent attributing this study's loss to the prompt,
model or skill format. A stronger skill model and native agent host
remain untested. No arm tests a diagnosis-only detector.

## Four comparisons

- **Isolation.** C against B lost 0.104 confirmed diagnoses per reading
  (−0.313 to 0.104). Fresh context alone cannot be isolated from the
  additional verification call. B did not write the supplied text.
- **Checking.** C dropped 27 proposals including 15 confirmed diagnoses.
  It replaced eight edits with questions, removing the only confirmed
  harm. D dropped 46 including six confirmed diagnoses and replaced ten
  edits. A checker should preserve the initial observation separately
  when rejecting an edit. Before checking, location validation already
  rejected two outputs each for B and C and twelve for D.
- **Reading in parts.** Before checking, D found 21 confirmed diagnoses
  and five keyed needs versus C's 29 and eight. The skill instructed
  readers to keep pauses resolved later and the whole-text checker to
  remove already resolved findings. Final D therefore cannot test
  sequential detection. In a [post-freeze audit](delays.md), D recorded eight proposals linked
  to needs with later answers. Four were dropped. Three drops were the
  same amoCRM need in all three runs, first seen at line 3 and resolved
  at 44 in another part. C dropped three of four linked proposals. We
  know which were removed and when the explanation became visible.
  The checker returned actions without reasons, so the number removed
  specifically because of later answers is unidentified. Only 12 of
  30 repeated pause opportunities crossed a part boundary. A true
  first-reading check needs a sentence-level boundary.
- **Beliefs.** No final arm reliably identified the queue timeout
  expectation. A identified the Rich conflict twice and the display
  buffer once, missing the database case. B identified the database
  issue twice and the buffer three times but missed Rich. C retained
  none. D retained only the buffer in all three trials. These counts
  require both judges to recognize the supplied conflict. Explicit
  corrections in a source can justify silence after reading the whole
  text. Four profiles cannot establish misconception recall.

## Downstream writing and cost

The prespecified endpoint credits at most one jointly useful repair
per line per reading. D produced eight versus A's 42, a difference of
−0.708 per reading (−1.042 to −0.417, seven document losses, one tie).
C produced seven and B ten. On 48 readings D used $0.064 and 453
summed worker seconds versus A's $0.934 and 3,421 seconds. Per confirmed
useful line this is about $0.008 and 57 seconds versus $0.022 and
81 seconds. No faster arm met the benefit requirement. Line repeatability
was low throughout. Only 22/112 ever flagged reader-lines in A and
2/24 in D appeared in all three runs. See the [full tables](tables.md)
for per-document costs, tokens, time, burden and missed needs by third.

There are 125 unsettled A actions and 20
unsettled D actions in the full comparison. Absence of agreed harm is
weak safety evidence. The observations cannot support a release or
identify a best general model.

The archive accounts for $1.627223 in returned usage including probes,
incomplete judgments and retries. Reserve another $0.975286 for 18
rejections or transport failures and three incomplete Claude invocations
with no usable receipt. The latter have empty reservation records.
Total conservative bound $2.61 under the $25 cap.

## Boundary for a rewrite

Use a script for repeatable runs, stable source positions, quote checks,
profiles, saved inputs and CI exit status. Preserve an immutable record
of the reader, need, evidence and earliest affected line. Later evidence
can add a resolution span and a reason for suppressing display. It cannot change what was visible at first.
An external writing model can use that record or request missing
evidence. Its wording and safety are separate evaluation targets.
No skill was installed. Retire these documents from fresh comparisons.
