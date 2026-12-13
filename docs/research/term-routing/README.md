# What a first screen costs in missed definitions

[Decision question](https://github.com/kmmbvnr/brainlint/issues/460) ·
[Frozen protocol](protocol.md) · [Results](tables.md) · [Access and burden](burden.txt)

**Both masks fail.** For a prototype, give a term-only reader access
to the full document. Use Astra as the reference candidate generator.
Verify first use, prior knowledge and the adequacy of any explanation
separately before showing advice. No route qualifies as a new default.

## Paired access test

Each family has eight synthetic topics, four per language, three repeats,
one gap and two controls per topic. At 7c8e28a we captured every shipped
screen vector and verified actual Stage 2 access on all 432 CLI lines.
Any trigger qualifies. For example, local topic 10 reaches Stage 2
with a term probability of 0.01. Standard topic 2 stays out at 0.45.
Access at the positive target was stable across repeats for both masks
even when the underlying score changed.

Seven topics stopped at the shipped screen in all three runs. Only
topics 9 and 5 (0.59 and 0.63) enter at 0.50. Topic 2 remains at
0.45. Topics 0, 7, 12 and 13 score just 0.01–0.08. The latter four
would need a different way to find terms for selective review. The
small-frame miss on topic 13 persists even with full access.

We held Astra's output fixed and removed advice on inaccessible lines.
These masks still benefit from full context. Applying the shipped screen
to a different prompt or changing reader state could give other results.
No measured resource saving follows from forwarding fewer lines.

| Family and mask | Lines retained of 216 | Useful of 24 vs direct | Change in points (95% interval) | Topic losses / ties / wins | Sign p |
|---|---:|---:|---:|---:|---:|
| Standard 0.70 | 56 | 12 vs 24 | −50 (−87.5 to −12.5) | 4 / 4 / 0 | .125 |
| Standard 0.50 | 59 | 15 vs 24 | −37.5 (−75 to −12.5) | 3 / 5 / 0 | .25 |
| Local 0.70 | 66 | 15 vs 21 | −25 (−62.5 to 0) | 2 / 6 / 0 | .50 |
| Local 0.50 | 72 | 18 vs 21 | −12.5 (−37.5 to 0) | 1 / 7 / 0 | 1 |

Every topic saved lines. Even the relaxed screen loses a confirmed
benefit in each family, including under inclusive scoring. Sign tests
are weak with so few non-ties. Intervals resample topics within language.
The measured loss rules out a zero-loss decision here. Its population
size remains uncertain. Families use different texts.

CLI admitted 12 standard targets, delivered seven exact hits and helped
on four to seven. For local terms the sequence was 15, nine and eight.
Both fall short of 12 useful. Direct Luna helped on 21 standard and
20–21 local readings but drew joint harm twice and once respectively.
On local texts it drew six joint needless-request judgments. CLI had
three harmful local actions, one under LOD003 and two under other
labels. All three included unsupported claims.

Across 48 positives CLI lost 21 at screening, six at judgment and five
at final verification. Four judgment losses were REF001 deliveries on
local topics 8 and 10. Both judges accepted two and rejected two as
harmful. Crediting any label on the target line yields 20 hits and 14
confirmed useful, versus 16 and 12 under the primary exact rule.
Astra masks cannot predict new CLI judgments at 0.50. Holding earlier
state and all other decisions fixed, six newly accessible readings
could raise CLI to at most 22 exact hits versus 45 for Astra. There is
little reason to rerun CLI solely for that change.

## Check the whole document

Astra missed all three readings of the small-frame convention (topic
13). Both independent AI judges also missed it before seeing edits.
Against the frozen key both judges matched 8/8 standard positives and
14/16 controls, 7/8 local positives and 14/16 controls. They agreed
with each other on 24/24 standard and 22/24 local readings. Both still
had trouble identifying a hostname on the two controls. One disputed
both apple controls. We kept all readings. Restricting to joint matches
leaves Astra at 24/24 and 21/21 useful, with both masks still losing.
The same two sessions assessed 166 distinct masked proposals after
first reading. Repeated contexts were grouped and could influence votes.

Astra had zero exact control hits yet raised earlier alerts on 9/24
supplied and 1/24 informed standard readings, plus 1/24 supplied local
readings. These are alerts to review, not necessarily false diagnoses.
Even the masks retain six supplied standard alerts each. Direct Luna
also hit three standard and one local informed targets. CLI hit no
control target but alerted elsewhere on two supplied readings per family.

Counting only confirmed keyed benefits against all actions gives Astra
24/38 and 21/22, Luna 21/44 and 20/31, CLI 4/18 and 8/15. This
conservative yield leaves off-target benefits uncredited. Astra's 11
unsettled standard actions and one local action limit any safety claim.
No joint harm, invention or needless question was observed for Astra.
Exact hit presence was unanimous across repeats on all Astra cases,
including the stable miss. This does not establish repeatable wording.

Astra cost about $0.951 and 489 summed worker seconds for 45 confirmed
benefits, against Luna's $0.016 and 311 seconds for 41. CLI used $0.069
and 476 seconds for 12 while serving other rules too. Total upper cost
$1.0355891 for 903 requests across 432 jobs, no failures. With higher
cost per useful result than CLI, control alerts and no D9 comparison,
retain defaults under [#437](../../METHODOLOGY.md). Retire this panel.

Keep direct Luna with separate verification as the low-cost challenger.
It found 41 confirmed benefits versus 45 at about 1/60 of the cost,
but three harms, six needless requests and more control alerts make
raw delivery unsafe. The proposed verification is untested.

## Offline verification

From this directory with project dependencies installed and a clean
checkout, restore the archive once. The raw folder is local scratch.
Use the study revision for exact source hashes.

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python archive460.py
python score460.py --pack
python score460.py --score
python report460.py > raw/tables.md
diff -u tables.md raw/tables.md
python burden460.py > raw/burden.txt
diff -u burden.txt raw/burden.txt
python -m pytest -q test_terms460.py
```
