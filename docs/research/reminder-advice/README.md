# Can MEM001 tell the author what to remind the reader of?

Keep the current production policy. Naming a missing item helped on two form-filling tasks when we supplied the target location. Both requests were already possible with the shipped wording. Neither appeared in the ordinary CLI. Across eight tasks that required the item's distinguishing feature, the source-bound alternative supplied that feature zero times. [Scoped question](https://github.com/kmmbvnr/brainlint/issues/343) · [Independent QA scores](https://github.com/kmmbvnr/brainlint/issues/343#issuecomment-7431756541)

## Fourteen independent readings

QA wrote seven English procedures and seven Russian counterparts. These include a case identified by its handle and a folder identified by its stitching. QA supplied the observations for replay and froze its judgments before seeing the findings. We held the clock, rule priorities and renderer ordering fixed. Each column below describes the edit available **if the target location were known**. [Frozen protocol](protocol.md)

| What the next task required | Shipped name reminder | Source-bound reminder | Silence |
| --- | --- | --- | --- |
| Restore an earlier distinguishing feature (8) | 0/8 supplied it | 0/8 supplied it | 0/8 supplied it |
| Give the case or folder name on the form (2) | 2/2 supplied it | 2/2 supplied it, with an earlier sentence | 0/2 supplied it |
| Preserve the adequate inline cue (2) | 2 unnecessary repetitions | 2/2 left intact | 2/2 left intact |
| Identify the object when only the photograph date was available (2) | Repeated the name | Abstained on both | Abstained on both |

In two of the eight feature tasks, moving the other owner's distinguishing feature would have misdirected the reader. The source-bound arm made zero wrong-owner insertions there. It also missed the correct earlier feature in both. In the photograph controls, the author would have to supply new information.

**First ordinary advice.** Only the two long-inventory readings emitted MEM001, both as the first finding at line 58. Both repeated a name the text already gave. Suppression avoided that repeat and still left the feature missing. Ten readings had no ordinary finding, including the two adequate inline cues and both missing-name tasks. The remaining two opened with a useful first-use LOD003 in the photograph controls. All 14 target observations had a used reference, and none had a target prerequisite linking the present task to an earlier feature. The earlier contrast could be read in prose. This algorithm had no task-specific evidence to choose from it.

## Twelve articles with recorded model extractions

We replayed all 12 D9 articles with their original recorded extractions. The current CLI emitted 330 diagnostics. Eight articles contributed 42 MEM001 warnings. All 42 came after an earlier finding of another rule. Each matched a distinct archived warning by rule, line and entire message. Independent historical QA graded all 42 unnecessary. Fresh QA rechecked the passages, their cited earlier sentences and the proposed edits. [D9 judgments](../../../qa/reports/d9-evaluation/adjudication.json) · [Five individual source checks](https://github.com/kmmbvnr/brainlint/issues/343#issuecomment-7431759324)

Of the 42 observed references, 36 were marked named and six unnamed. Four of 42 had a prerequisite for the same concept. None produced a task-bound feature. The alternative suppressed 37 warnings, losing zero necessary ordinary reminders in those cases. The remaining five still asked for names. None supplied information needed for the next task.

| Article and target line | What the proposed edit would do |
| --- | --- |
| Airlint EN Luna 164 | Replacing “these” with “research notes” excludes scripts and outputs from a list of research artifacts. |
| Airlint EN Luna 205 | “Human ratings” adds optional provenance. “Ratings” already suffices to locate the QA material. |
| Airlint RU Luna 114 | Describing two research directories as parameter rationale narrows their documented contents. |
| Brainlint RU Luna 63 | Adding “reader” before “personas” leaves the distinction between shared extraction and persona-specific decisions unexplained. |
| Brainlint RU Luna 73 | Substituting the project goal of reader modeling for the reader's prior experience misdescribes the configuration field. |

These results establish neither a better default message nor a case for disabling every ordinary reminder. The D9 set contained zero necessary ordinary reminders. The independent challenge set had only two task families and supplied observations. The source-bound arm would need both an observed task-to-feature relation and evidence that a real active warning requests a useful edit before warranting a product trial. No human reader performance was measured.

## Replay

The [runner](replay.py) executes the ordinary CLI, then derives each alternative from the prefix of the same recorded observations. Its name branch uses the most recent prior anchored, named reference with the same concept ID. Its feature branch requires a matching target prerequisite and a prior quote in a single-owner statement. A concept ID can group non-equivalent phrases, as the five D9 cases show. The conditional name arm abbreviates the shipped instruction to its author action. The active rows retain the literal CLI message.

Run from the repository root. The panel contains QA's original CC0 texts, configs and supplied extractions. QA authored them with Codex (GPT-6 family), December 5, 2026, following the contrasts in issue #343. The twelve article inputs come from the existing D9 runtime archive. There were zero new API requests. The author inspected one format example before freezing the protocol. QA kept the answers sealed until predictions had been submitted.

```sh
unzip -q docs/research/reminder-advice/panel.zip -d /tmp/brainlint-343-panel
PYTHONPATH=src uv run python docs/research/reminder-advice/replay.py /tmp/brainlint-343-panel | shasum -a 256
```

Expected output digest at e7f8934 is `dc5cbb8b10d6b3467f1f81c9d0e42417b095ad3f60c94c9ddb2ce1c87852ae27`.
