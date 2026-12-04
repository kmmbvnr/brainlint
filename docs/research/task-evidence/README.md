# Can a task observer ask for the right missing mapping?

Keep this comparator isolated. Independent QA credited its first advice on five of six novice tasks that required an unstated mapping. The ordinary analyzer scored zero on the same six. The experiment used twelve short passages from two synthetic procedure families, with stipulated reader knowledge. The comparator prints a separate per-reader task report. It has no effect on the warnings an author sees in Brainlint. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/235#issuecomment-7419620566)

## What failed in the earlier observer?

In the #228 recordings, ten of eighteen task responses put a sentence ID in the convention field. The parser rejected those tasks. A different path caused four false edit requests. At B05 and B11 the task cited the correct teaching sentence, but its teaching observation had failed validation. B15 also cited rejected evidence. B09 omitted the link altogether after a rejected demonstration. State preparation treated all four as novices without support and the renderer asked for a missing rule. On B17 the observer recognized ambiguity but cleared the prerequisite, leaving the author with no clarification. [Recorded observations and earlier comparison](../operation-binding/README.md)

The frozen comparator gives the generator separate enumerations for vocabulary keys and earlier sentence IDs. Empty values remain possible. At each sentence the parser checks the ID and source quotations. The task observer separately judges whether a mapping was supplied, missing or uncertain. A novice gets a missing-mapping request only on an explicit missing judgment with no contradictory teaching or rejected observation in the prefix. A claimed support link must point to accepted teaching of the same convention. Unverifiable evidence gets a visible notice. A task with an unresolved owner or field gets a clarification for both readers when the observer recognizes that ambiguity. A later teaching can link to an earlier gap for the same reader and convention. Earlier snapshots stay intact. [Frozen implementation](https://github.com/kmmbvnr/brainlint/blob/8b4ea83/scripts/task_evidence.py)

On the eighteen previously scored tasks, no generated reference crossed domains. The four redundant novice edits disappeared. B09 and B15 cite support. B05 and B11 remain unknown. A legal ID and a verbatim quote can still name the wrong operation.

## Fresh independent judgments

QA froze the English puppet-cue and Russian mold-register controls before seeing the candidate. Both readers can handle the elementary inputs. The knowledgeable reader knows the named local conventions. The shared observer sees neither the profiles nor the expected task locations. These are project judgments about author advice. Human task performance was not measured. [Inputs](inputs.json) · [Released key](judgments.json)

| Frozen task report | QA result |
|---|---|
| Useful first edit on a missing novice mapping | 5/6 |
| Redundant novice edits on supported tasks | 0/4; all four cite line 3 |
| Supported by configured knowledge on unambiguous expert tasks | 10/10 |
| Clarify an ambiguous field | 2/4 reader positions, both on V06 |
| Link a delayed rule to the novice gap | 1/2, V01 |
| Unknown notices | 3 across both readers; zero invented formulas |

On the English wrong-owner control V03, the novice is asked how the fox's marks determine its entrance cue after an owl demonstration. On Russian V12 the observer chose the blue mold but cited the gray mold's teaching. The state check produced unknown. On V10 it accepted the quote “Заполните графу” as evidence for a specific result even though the sentence never names the field. Both readers lost the clarification. On V07 it recognized the later repair and quoted the rule but left its convention ID empty. The parser rejected the link and both readers saw unknown. Stronger reference typing cannot decide whether a quote identifies a unique result.

The ordinary CLI remains important to the verdict. On V03 it gives an earlier line-3 QUD001 about the owl's purpose. Simply adding the candidate's line-5 advice would leave that as the first edit. On V04 and V11 ordinary warnings ask for support at the earlier demonstration despite the task being answerable. On the historical shelf failure P01 the ordinary CLI still asks both readers to subtract at line 5. The comparator instead asks how the endpoints determine the shelf code for the novice and credits the expert's prior. On the worked P04 control it credits the novice's line-3 example. Ordinary P04 still warns on the example itself. [Original ordinary CLI replay instructions](../../../qa/samples/task-operation-binding/README.md)

Further evaluation should require the observer to identify which quoted words select the requested field among the available alternatives, and test that requirement on new elliptical instructions. Measure first advice with the ordinary analyzer and verify both wrong-owner and genuinely supported cases before considering a production change.

## Offline reproduction

All study inputs are public originals. QA created the new passages using Codex GPT-6 on December 4, 2026 and released them under CC0-1.0. The [response ledger](responses.json) contains 79 distinct requests for the historical and blind task observations and the blind ordinary baseline. Estimated aggregate spend was $0.00797432 of $0.025. Predictions were frozen at SHA-256 `25b5ded778175de0918e462382692f3857dc8a2150c43a182f4b4f20a1f69128` before QA released the key.

From the repository root, these commands print the original comparison, historical comparator traces, fresh task report and ordinary blind warnings in that order.

```sh
export BRAINLINT_OFFLINE=1
python -m scripts.operation_binding > /tmp/old-binding.json
python -m scripts.task_evidence > /tmp/historical-task.json
python -m scripts.task_evidence --inputs docs/research/task-evidence/inputs.json > /tmp/blind-task.json
python -m scripts.task_evidence --inputs docs/research/task-evidence/inputs.json --ordinary > /tmp/blind-ordinary.json
```
