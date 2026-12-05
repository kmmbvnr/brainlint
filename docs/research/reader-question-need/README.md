# Which unanswered questions block a reader?

A personal question list matched the independent judgments on **28/36 readings**, up from **0/36** with the shared queue. Under shipped settings both arms missed all 16 needed edits. The texts had three or four sentences and three open questions. QUD002 requires five sentences by default, and QUD003 fires when the count exceeds three. Removing off-goal questions improved the internal list, but the author saw the same silence. [Frozen policy](protocol.md) · [Issue #315](https://github.com/kmmbvnr/brainlint/issues/315)

## What the author saw

**Whole-CLI first finding.** Under shipped settings both arms returned zero diagnostics of any kind on all 36 readings. Silence was warranted on 20/36 and missed a needed question on 16/36. Changing ownership changed the ordinary first finding on 0/36. With experimental thresholds, the full CLI first finding changed on 24/36. The shared arm always started with QUD002 on line 1. The personal arm started there on 12, at line 3 on 12, and stayed silent on 12. The primary score below still uses the registered QUD-only measure. Append `--full` to the replay command to inspect every rule. [Independent QA scores](https://github.com/kmmbvnr/brainlint/issues/315#issuecomment-7431621894)

The visibility control lowered the minimum section length to one and the stack threshold to two in both arms. Neither setting is a production recommendation. QA judged the earliest QUD advice at the source line and the legitimacy of each reader's remaining questions.

| Measure | Default shared | Default personal | Visibility control shared | Visibility control personal |
| --- | ---: | ---: | ---: | ---: |
| Correct first advice or justified silence | 20/36 | 20/36 | 8/36 | 28/36 |
| Needed question reported anywhere | 0/16 | 0/16 | 16/16 | 16/16 |
| Warranted silence | 20/20 | 20/20 | 0/20 | 12/20 |
| Unnecessary edits, including later edits | 0 | 0 | 128 | 8 |
| False stack warnings | 0/36 | 0/36 | 36/36 | 0/36 |

| Reader goal and prior | Needed edit | Default first, either arm | Visibility first, shared | Visibility first, personal |
| --- | ---: | ---: | ---: | ---: |
| Perform operation, absent prior | 4/6 | 2/6 | 4/6 | 4/6 |
| Perform operation, exact prior | 0/6 | 6/6 | 0/6 | 6/6 |
| Perform operation, other-task prior | 4/6 | 2/6 | 4/6 | 4/6 |
| Explain mechanism, absent prior | 4/6 | 2/6 | 0/6 | 4/6 |
| Explain mechanism, exact prior | 0/6 | 6/6 | 0/6 | 6/6 |
| Explain mechanism, other-task prior | 4/6 | 2/6 | 0/6 | 4/6 |

On J4 the author asks for the film-strip instruction at line 1, its reason at line 3 and the maintenance schedule at line 5. The command at line 7 answers the first question. For a reader seeking the reason, the shared queue's first advice asks for the command again. The personal queue points to the missing reason at line 3. An explicit prior containing that reason clears the reader's need. Knowing how to polish the housing does not. For a practical reader without the command prior, the personal arm still asks for the command already on line 7.

## Why eight unnecessary edits survived

Across 36 readings, the two arms preserved identical author summaries, each containing three open questions. Only 12/36 summaries matched the editorial answer key. The four passages with a supplied command or causal answer included a proposed close ID and a sentence claim. The runtime's closure guard requires a source-bound question reference or a distinct given/target prerequisite pair. These recordings supply neither. The postpass consequently receives no accepted closure. Both arms retain the practical question after its command or the causal question after its explanation, even though the reader can proceed.

The shared arm retained 92 extra personal question IDs. The personal arm retained eight, all on the already-answered task. Neither arm dismissed any of the 16 genuine final needs. The personal arm cleared all 12 exact-prior cases and retained the genuine need in all eight other-task-prior cases that required an edit. It kept at most one question per reader, so this panel measures false stack alerts. It has no positive reader-overload case.

**Recommendation for PM:** test an automatic, source-cited match between a reader goal, an exact known answer and the question. Include uncertain matches and readers who genuinely need several answers. Verify closure of a command and closure of its causal rationale independently before changing the warning thresholds. Shared discourse history and per-reader need should remain separately inspectable. This experiment used hand-coded bindings for four goals and six distinct questions, supplied extraction records, and two parallel bilingual settings. It provides no estimate of automatic binding accuracy or observed reader difficulty.

## Replay and provenance

QA Codex (GPT-6 family) authored six original passages on 2026-12-05, under CC0. The reconstructed prompt asked for English and Russian practical and explanatory tasks with a runnable answer, a causal answer or neither, plus an irrelevant maintenance question. It crossed exact, absent and unrelated knowledge while holding text constant and froze first edits and personal unanswered IDs separately from author questions. The frozen CC0 panel (`panel.json`) and researcher coding (`coding.json`) are published beside `replay.py`; the independent scoring key remains local.

The 36 reading pairs were masked independently by reading. Visible stack histories made arm identity partly inferable. The QA key was frozen before scoring (SHA256 05acc721b340964f2e07701c277a3e570e1d4fb001651c3ea3e49d5a11cd592d), and the masked scores locked before unmasking (e8769d3eac4fec12b9ebc98e45dfb76d7359339277e97f1547be61794fe8c6e2). API spend was $0.

The runner expects panel.json and coding.json beside replay.py. Run from the study revision with the project environment active. Both arms invoke the ordinary CLI against the supplied recording. Only the experimental postpass uses the private list. An identity control that retains uncertain questions checks the baseline findings on every reading. The output includes the per-reader advice, goal, question, applicable prior, personal lists after each step and final author summaries.

```sh
PYTHONPATH=src python docs/research/reader-question-need/replay.py | shasum -a 256
```

Expected SHA256 at baseline 8405708 is 2fbf246942f78060cd7afe4bae697e8c3bc18cd710ccae726531f93a4b3135dc.
