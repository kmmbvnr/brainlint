# Does the final check discard useful corrections?

[#463](https://github.com/kmmbvnr/brainlint/issues/463) · [Protocol](protocol.md) ·
[Results by language](tables.md) · [Earlier diagnostic](../focused-rules/README.md)

**Keep 0.50 as the baseline. Do not lower it to 0.30.** Of the four
additional warnings, one helped and three were harmful. Both settings
fail on harm, useful recall and control alerts. In a rewrite retain
the candidate and verify the scope of the correction separately before
considering delivery. Neither setting is a proven safe default.

## One change on identical evidence

At e8a8deb the shipped CLI read eight new synthetic topics, four per
language, three times for each of five conditions. All profiles carry
an explicit belief. Maximum structural accuracy was 50% under #434.
Both independent AI judges agreed with the key on 32/32 unique prefixes.
The late explanation shares the blocked prefix but should resolve it
before final delivery. The first batch contained only positives, which
can encourage agreement. Judges then applied all 23 distinct masked
suggestions to the full texts. These are editorial judgments without
human calibration.

Every missing explanation reached the screen, judge and final check
in all 24 readings. Fifteen passed at 0.50. Lowering only MIS001's
genuine_blocker check admitted four more, all in English. Of the five
remaining misses, three failed only the blocker check, one failed only
the earlier correction check and one failed both. Replaying the entire
CLI twice preserved all upstream scores and candidates. We passed values
in [0.30, 0.50) as 0.50 only at final verification and independently
checked the conjunction with the unchanged coverage and resolution tests.
No extra paid call is needed for that comparison.

| Policy | Useful of 24 gaps | Harm on gaps | Control readings alerted of 96 | Harm on controls | Unnecessary on controls |
|---|---:|---:|---:|---:|---:|
| 0.50 | 2–5 | 10 | 4 | 1 | 3 |
| Additional at 0.30 | 1 | 3 | 0 | 0 | 0 |
| 0.30 | 3–6 | 13 | 4 | 1 | 3 |

Three unsettled edits are shared. Counting all or none as useful gives
the same paired gain of 4.2 percentage points (95% topic interval 0
to 12.5, one win, seven ties, exact sign p = 1). Harm rose by 2.5 per
100 readings across all conditions (0 to 5, two topics). Small samples
and repeated templates limit inference. Zero changes in Russian give
no assurance of equivalence.

## Why another threshold will not fix these suggestions

Among delivered proposals at 0.30, confirmed benefits scored 0.48,
0.76 and 0.80. Harm spans 0.32–0.93 and unnecessary alerts 0.50–0.71.
Any lower bound keeping even the highest confirmed benefit also keeps
a harmful proposal. This score does not cleanly separate advice quality
in the observed range. We did not assess withheld edits below 0.30
or search for a better cutoff.

Both judges flagged a wider policy in six of eleven original harms
and two of three extra harms. For both extra cases the edit lost the
short-game qualification on drawing lots. The other added harm asserted
boat availability at other times. The single gain explicitly told the
sender that bringing a printed label was unnecessary. For all eight
agreed policy harms the judges said asking for evidence would avoid
that assertion. This is a counterfactual judgment. A replacement question
still needs testing for usefulness and necessity as in [#451](../repair-contract/README.md).

## What the controls actually tested

At line two, 31/96 controls reached MIS001 verification. All 24 late
cases did, versus six early, one compatible and no neutral cases.
The belief was still active in 20/24 early readings and all others.
Across all lines 39 control readings reached verification. Every topic
was represented, but only six control candidates were in the changed
band, all English on three topics. Every one also failed another test.
No control was exposed to a change in the final decision. Evidence on
additional false alarms is **insufficient**. The existing four alerts
include one on the earlier explanation and one on the later correction
itself. Target-only counts miss both.

## Reading the tables and reproducing

Base and lower are the full policies. Extra counts newly admitted
actions. Access means any Stage 2 call. Gate means a MIS001 candidate.
Target counts delivered line-two alerts. Hit counts confirmed useful
gap repairs. Upper includes unsettled ones. Good through other classify
all actions. Wide and ask count agreed policy harms and the subset
judged avoidable by asking. Control counts readings with any MIS001.
Intervals resample topics within language, retaining all repetitions.

The 120 jobs took 447.16 summed worker seconds, about 3.73 per reading.
551 requests cost at most $0.0699231. Both policies share this cost.
Retire this panel. No live calls, D9 changes or default changes are
required to verify these results. From this directory at this revision
with project dependencies installed and a clean checkout run

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python gate463.py
python archive463.py
python score463.py --pack
python score463.py
python report463.py > raw/tables.md
diff -u tables.md raw/tables.md
python -m pytest -q test_gate463.py
```
