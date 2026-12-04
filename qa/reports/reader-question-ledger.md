# Which questions still need an answer?

QA #144 used the built-in target reader on three private owner articles. Normal CLI runs used the gpt-6-luna extract-v3 cache offline. The independent English controls use supplied extraction signals. The editorial judgments below come from QA reading the passages.

## Functional verdict

Both #133 and #120 passed on #141 at 8b0fa15 and integrated main at 87a4b3b. I reran every listed control on main. All three complete owner JSON reports matched the candidate, including source locations and question history. For each owner article I ran `brainlint check ARTICLE --format json` and `brainlint check ARTICLE --reader-summary` with BRAINLINT_OFFLINE=1. The three JSON runs made zero model calls.

| Article or control | Expected and observed |
|---|---|
| Skill bibliography, 85 hits | The linked title in the second entry remains in history as s84.q1, line 66, raw offsets [6945, 6987). The summary and QUD002 omit it. Two other questions remain open at 29 and 53. Asking the author to answer a paper title would interrupt the references. |
| Seedkit, 47 hits | Both genuine unresolved prose questions remain at 62, each with QUD002. Questions at 48 and 52 also remain. The bibliography change preserves the author's stated limitations. |
| Argument, 34 hits | Heading 21 gains an equivalent extracted anchor at 23, then both close at 25. The heading at 29 and question at 31 close at 31. Only the fault-name request at 35 remains open and gets QUD002. Naming a remedy cannot tell the reader what to call the fault. |
| Matched words, different functions | The same “Can a jar leak?” is ignored as a linked title and stays open as prose at 7. In a fresh two-entry rail bibliography the title on 8 maps to [85, 102), exactly “Can a rail drift?”. The adjacent “Can the stop move?” remains open on 8. An ambiguous numbered note and plain prose keep the rail question open. |
| Negation | For “Why do we expect the pump not to start?” followed by “Why do we not expect the pump to start?”, both remain open at 3. After “We have no information about the power supply.” at 5 only the heading remains. No equivalence or propagated closure appears. An independent valve substitution also passes both prefixes. |
| Float and naming | Matching float events close together, sinking stays distinct from jamming, a remedy leaves the fault name unanswered, and an explicit fault name closes it. Open counts 0, 1, 1, 0. Matching load circumstances preserve the heading, question and answer anchors at 1, 3 and 5. Different circumstances keep the heading open. |
| Original #107 | Recorded Feynman passage, intact versus answer deleted, produced zero versus one open observation (QUD002 at 7). Hatch intact versus deleted gave zero versus one at 4. The tray indicator tied to seating closed the question. A tray indicator tied to the room door and a mere definition both kept it open. The same definition answered a meaning question. |

The archived source offsets are explicit for the bibliography. Equivalent-event JSON carries line, sentence and source text. It does not expose raw start/end offsets for both anchors. The replay controls verify those locations by matching their unique text in the raw input.

## Editorial verdict

Before running the new rail tutorial I marked the unanswered observation at line 5. The target knows what a guide rail is and wants to reset it. “Stand beside the guide rail.” is clear. “How can we tell whether the carriage has stopped?” asks for a sign. “Reset the guide rail.” requires that sign. The summary located the question exactly. The ordinary diagnostic view gave zero findings, one silent miss and zero false alarms.

Adding two straightforward introductory steps moved the same question to line 9. The default check now gave QUD002 and proposed “Give the answer before the section ends.” That identifies the omission. The reader needs the answer **before resetting**, so the end of the section is too late if the instruction comes first. I inserted “An amber light turns on only when the carriage has stopped.” immediately before the reset, preserving the opening and the instruction. In this original fictional example the reader can now decide when to act. With its answer recorded, both variants closed the question and gave zero diagnostics. The longer version had one useful location, a partial reason, zero misses and zero false alarms. The tool supplied the placement guidance. QA supplied the indicator and its meaning. [Short-passage tuning #153](https://github.com/kmmbvnr/brainlint/issues/153)

## Recheck

Run both research scripts and the focused tests with the repository interpreter and BRAINLINT_OFFLINE=1.

```sh
python docs/research/replay_reference_titles.py
python docs/research/replay_heading_questions.py
pytest -q tests/test_question_equivalence.py tests/test_observation_closure.py tests/test_bibliographic_questions.py
```

The scripts give the jar and float/naming outcomes above. All ten focused tests passed. The guide-rail text and exact extraction instructions are in #153.
