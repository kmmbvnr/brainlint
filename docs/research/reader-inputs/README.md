# #440 What does the incremental reader need?

[Issue](https://github.com/kmmbvnr/brainlint/issues/440) ·
[Protocol](protocol.md) · [Tables](tables.md) · [Sources](SOURCES.md)

## Diagnostic result for #422

Retain access to earlier sentences and explicit reader knowledge.
These short texts did not test accumulated state across topics. Keep all substitutions experimental.

### Delivered advice

| Task | CLI useful | Reset useful | CLI minus reset, lower and upper scenarios | Direct Astra useful |
|---|---|---|---|---|
| Premise | 8/24 | 7/24 | +4.2 points in both (95% interval −8.3 to 20.8) | 22/24 |
| Term | 15–18/24 | 15–17/24 | −8.3 (−33.3 to 8.3) to +12.5 (0 to 29.2) | 18–23/24 |

The intended state comparison did not expose independent topics to
different inputs. On positives only 2/24 premise and 3/24 term readings
had learned terms or stumbles at the target, all in the namespaces
topic. The remaining 22/24 and 21/24 Stage 1 payloads were identical
between CLI and reset. These contrasts mostly measure run variation.
[#455](https://github.com/kmmbvnr/brainlint/issues/455) requires longer
passages and verified exposure before spending on a new test.

Of the 20 CLI premise hits, eight useful edits survived review. Eleven
were harmful, often supplying a premise as fact, and one was rejected
without agreed harm. [#451](https://github.com/kmmbvnr/brainlint/issues/451)
will isolate the effect of requesting evidence from the author.

Neither comparison establishes a state advantage or equivalence. Removing
topics with disputed controls gives +4.8 and 0 points on settled successes
with only seven and six topics. All arms produced confirmed harm on each
task across all labels. On premise documents CLI had 13 such edits and
Astra two. On term documents CLI had two and Astra one, the latter
outside LOD003. For term advice Astra had 18 credited edits among 29
LOD003 alerts, including four alerts on 54 settled control readings.
The other 90 messages require separate review. Across all 119 messages
the primary yield drops to 15%. No arm qualifies for promotion.

### Reading before verification

The prefix matters when it contains the answer. In the supplied cases
without a relevant prior the reset reader proposed a missing premise
at line three 3/24 times and an unexplained term 0/24 times. With only
the current sentence these counts rose to 19/24 and 20/24. After the
gate the corresponding comparisons are 1 vs 18 and 0 vs 20. Final
decisions also differ in lookahead and deduplication. Use the earlier
comparison to isolate text access.

When an explanation is absent but the reader explicitly knows it,
the full pipeline raised the target alert at line three 0/24 times
for each rule. Swapping the supplied background with another topic
raised those counts to 17/24 for premises and 18/24 for terms.
Reset also gave 0/24 on each. For the same informed readers direct
Luna and Astra flagged the premise at line three 13/24 and 11/24 times,
respectively, and the term 0/24 each. Both judges found four of Luna's
13 harmful, rejected six others and left three unsettled. They rejected
five of Astra's 11, accepted three and left three unsettled. These are
edit ballots independent of the key. Explicit knowledge with the
pipeline checks sufficed for restraint here. Direct systems differ in
prompt and lack a second check, so attribution to a model is unwarranted.
The paired control measures responsiveness to supplied information.
It cannot establish that we know real readers' backgrounds.

On positives the full pipeline locates 20/24 of each, reset 19/24
and 20/24. Removing the entire profile yields 12/24 and 4/24, also
removing the goal. Both standalone systems saw the full text. Direct
Astra located 24/24 on both tasks. On term documents it also emitted
90 LOD002 suggestions, direct Luna 83. Separate those from LOD003
precision. An additional suggestion can address a different issue.

## Scope and independent readings

Four English and four Russian published sources span two families.
Each is adapted twice, once per rule, and contributes one primary
opportunity per rule. These controlled omissions do not describe
defects in the published material. The three controls supply the
explanation in text, prior or both. Reader expertise is confined to
the stated fact. There are no general expert or misconception tests.

Both independent AI judges agreed on the first blocking line or
absence of a block on 64/64 prefixes. Each matched the key on 55/64,
including 8/8 positives per rule. On LOD002 controls each matched
21/24. On LOD003 controls each matched 18/24. They identified a
missing stopping threshold on Job, an unstated update scope on labels
and an unexplained distribution mechanism on replicas. Keep these
nine cases in the original denominator. The tables separate the
settled controls and repeat the primary contrast without affected
topics. First readings identify locations, not proof of causal diagnosis.

All twelve #434 screens had balanced accuracy at most 50% for
length, position, profile and combined features. Combined shuffles
matching or exceeding the observed score numbered 300/300 except
LOD003 EN edit (203), both languages prefix (204) and both languages
edit (228), each of 300. Fixed positive counts and target position
are warnings. Each isolated request sees a single treatment, with
the same third line in all four conditions. No filenames, keys,
ratings or case IDs enter the prompt. Correlated examples and familiar
public material limit transfer to new domains.

## Visible inputs

| Arm | Stages 1 and 2 | Final author advice |
|---|---|---|
| cli | Shipped Luna, prefix, profile, state | Shipped retrospective gate |
| reset | Same with accumulated reader state cleared at each step | Same gate |
| current | Reset, sentence and profile only | One step per gate with no other sentences |
| neutral | Full state, placeholder role, empty goal and no vocabulary or overlay | Same neutral profile |
| shuffle | Full state, other family's prior in language, fixed role and goal | Same swapped prior |
| Direct Luna and Astra | No incremental decision | Numbered whole text and original reader |

All pipeline arms use plain text with no headings, code or table rows.
All lack misconceptions, so MIS001 is unavailable. Reset reinstates
initial mastery, clears taught terms, reports, stumbles, misconceptions
and history, and rebuilds the extraction context. Current also removes
prefix, local lookahead and cross-step verification state. The shipped
predicates, thresholds, local guards and rule choices are preserved.
Profile changes occur upstream of those guards. The saved payloads
allow checking the reader, prefix and absence of indirect context.
At the target the shipped reader had learned terms or recent stumbles
in just 16/96 premise and 17/96 term readings. This limits the contrast.

[Study #423](../stability/README.md) found 21.9% reproducibility of
ever-emitted D9 sentence cells. Here a stable target includes repeated
silence. [Study #424](../d9-direct-vs-iterative/README.md) found 76.5%
for direct Astra on D9 and no comprehension alarms for either system
in the expert control. Its five-rule prompt and long documents differ.
No new D9 volume, long-range memory or promotion claim follows.

## Reproduction

The 1,344 fresh jobs made 5,730 requests. The conservative usage
estimate was $2.818574 under $16. Each job used an empty local cache.
Elapsed time includes concurrent service delays. All pipeline decisions
replay offline. The direct responses retain the parsed findings.
The same two judges reviewed all 767 distinct proposals in seven
shuffled blocks each. Similar proposals were grouped during review.
Some initial diagnoses were read in abbreviated form. Full-text checks
before final scoring changed 19 and four ballots respectively. The
[initial tables](initial.md) preserve the earlier sensitivity. Neither
primary CLI versus reset result changed. Repeated material, shared
model family and recognition of style may correlate judgments.

From a clean checkout in the project environment, run here

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python inputs440.py
python compare440.py
python archive440.py
python chunks440.py --initial
python score440.py --score
python report440.py > raw/initial.md
diff -u initial.md raw/initial.md
python chunks440.py
python score440.py --score
python exposure440.py
python report440.py > raw/tables.md
diff -u tables.md raw/tables.md
python -m pytest -q test_inputs440.py
```

This panel is retired. No production code changed.
