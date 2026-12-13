# #455 Retained names under a short reading window

[Protocol](protocol.md) · [Tables](tables.md) · [Issue](https://github.com/kmmbvnr/brainlint/issues/455)

## Decision for #422

**Do not treat a stored name as proof of understanding.** Keep the reader's
explicit background and retrieve the earlier explanation with its span.
Separate a mention, a usable definition and a prior blockage. Retrieval
is a design recommendation. This test did not evaluate its accuracy.

The controlled intervention fails the recall and harm requirements.
When a term had been taught, adding its name to a three-sentence window
cut target alarms from 10/24 to 0/24. All ten were English. Four topics
improved and four tied (−41.7 points, stratified interval −50 to −33.3,
two-sided sign p = 0.125). On all four Russian missing topics neither short-window arm
reached a threshold. LOD003 ranged from 0.02 to 0.47. The judge never
saw these sentences. With an injected stumble the same targets passed
and received 11/12 final alerts. This contrast measures routing too.

### What the screen decided

[Archived probabilities](gates.md) repeat exactly in all three runs
of every diagnostic case. For outcomes decided by the screen these
repetitions add no independent evidence. The 12 vs 6 alerts below
represent four topics versus two. Two topics crossed thresholds on
other rules. An unrelated name moved topic 1 from 0.52 to 0.43 on
LOD002 (limit 0.50), with LOD003 falling from 0.48 to 0.21. Topic 2
fell from 0.74 to 0.47 on REF001 (limit 0.70) even as LOD003 rose
from 0.33 to 0.45. The separate LOD003 threshold is 0.70.

Across eight missing topics the LOD003 probability rose in five and
fell in three. Two topics show a selective response to teaching. On 0
and 3 the correct name moved the term score from 0.79 to 0.00 and
0.73 to 0.48. Unrelated names gave 0.83 and 0.75 respectively.

### Does the effect depend on the right name?

The two threshold crossings reduced delivered alerts, from 12/24 to 6/24 on
missing definitions. Confirmed useful edits fell from 5 to 2 and upper
counts from 10 to 5. No-loss is unsupported. On both sets the empty
window sees identical text at the target within each topic. Differences
between 10 and 12 can arise from repeated sampling.

An exploratory difference of those two changes gives −16.7 points
(−50 to +16.7, two topics in each direction, four ties, sign p = 1).
There is no evidence of general term suppression from the unrelated name.
The English run counts per topic are below,
with each cell showing target alerts in three runs. All corresponding
Russian cells are zero.

| Topic | Taught retained | Taught window | Unrelated retained | Unrelated window |
|---|---|---|---|---|
| 0 | 0 | 3 | 3 | 3 |
| 1 | 0 | 2 | 0 | 3 |
| 2 | 0 | 2 | 0 | 3 |
| 3 | 0 | 3 | 3 | 3 |

On weak introductions the injected stumble raised target alerts from
12 to 23, but confirmed useful edits from only two to three. Ten edits
were harmful vs four. A stumble can steer the model to a term without
identifying a safe repair. An explicit prior kept both diagnostic arms
silent on all 24 known targets.

## What shipped systems actually saw

The unmodified CLI retained the exact taught name (case insensitive)
in just 1/24 taught readings. Any taught or stumble entry was present
in 4/24. It still saw the introductory sentence in its prefix and had
zero final target alerts there. A weak first mention led to an exact
stumble record in 11/24 readings. It proposed ten incremental warnings
at use and delivered none there. Earlier warnings were common.

The direct systems see the whole document. On missing definitions
Astra located 24/24 and supplied 20–21 useful edits, with three agreed
harms across all messages. CLI located 9/24 and supplied 3–7 useful
edits, with two harms. On weak introductions the key asks about the
first required use on line eight. Astra located only 2/24 there but
raised 20 alerts on the opening line. In the exploratory either-line
analysis 19/24 received accepted advice there or at use, compared
with 18 for direct Luna and four for CLI. An earlier fix can help
even when it misses the first required use. This cannot replace the
frozen localization result.

## Design and limitations

Thirty-two readings across eight synthetic topics. Two independent AI
judges both matched all 32 prefixes, then each reviewed 256 distinct
proposals in full, grouped by 31 passage-reader combinations with
some reused wording. No human outcome. Two families overlap in task
structure. Each packet hides arm identity, though style may reveal it.

A first draft of the structural screen passed the answer location as
a feature and perfectly predicted the label. Before judging or inference
we corrected the input to the visible target position for both classes.
Length, profile, position and combined scores then peaked at 62.5%.
Combined shuffled counts at least as high were 57/300 EN, 248/300 RU,
51/300 overall. Order and fixed counts are not exposed to the model.
The same final line occurs in all four histories. All 32 diagnostic
input pairs differed only by injected history in offline probes. We
verified this again on all 96 live pairs. This proves exposure, not
learning. The state is supplied at no cost in the diagnostic estimate.

The natural and direct arms see eight sentences. Window and retained
skip earlier decisions, see only lines five to eight and evaluate
line eight, including verification. There is no test beyond the shipped
prefix budget. No D9 or default change. 480 jobs, 1,478 requests,
estimated upper usage $1.324994 of $14. All 288 pipeline jobs replayed.

## Offline reconstruction

From this directory on a clean checkout

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python memory455.py
python archive455.py
python gates455.py > raw/gates.md
diff -u gates.md raw/gates.md
python score455.py --pack
python score455.py --score
python report455.py > raw/tables.md
diff -u tables.md raw/tables.md
python -m pytest -q test_*.py
```
