# Which instruction needs the unanswered observation?

In the English carousel passage P08 a novice asks how to recognize completed indexing. At the instruction to insert the first record, the ordinary pipeline displays no warning. The proposed extractor identifies the question at characters [63,120) and the instruction at [122,174). It asks the author to supply the observable sign of completed indexing. Only at [176,251) does the passage describe the white square. The proposed extractor links this later answer to the blocked instruction and preserves the earlier warning. Moving the square criterion above the instruction would give the novice the information in time. A trained operator who already knows the criterion gets no proposed warning in P04.

The reversed order exposes a failure. In P12 the white-square criterion already comes before the instruction. The proposed extractor treats the criterion itself as a gap and calls the later action a repair. In the Russian early-answer control P06 it asks how to tell whether the glue is dry while correctly describing the indicator already in the text. Both cases matter for writers deciding whether to add redundant explanations.

## What was measured

These are actual predictions on independently authored inputs and a frozen QA rubric. The supplied dependency links in [the preceding rule study](../unanswered-observations.md) tested only reporting behavior. This study runs ordinary extraction, canonicalization, reader history and displayed diagnostics with the selected reader profile. It compares that output with an experimental model decision on every prefix. Ordinary extraction does not expose the target's free-text stereotype to its model prompt. The proposed arm receives that prior directly. Reader-prior test results therefore apply to each system as configured.

There are 42 sentence positions across 12 passages and 84 arm-position predictions. Identical request hashes recur in paired passages, giving 42 paid calls, 30,978 input tokens (20,178 cached) and 3,158 output tokens. Estimated spend was $0.00286078 of the $0.05 cap. The inputs cover two procedures, with language and procedure paired. Generalization to other domains, real tutorials and actual readers remains unmeasured.

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.instruction_dependency > /tmp/brainlint-162-replay.json`, then `cmp /tmp/brainlint-162-replay.json docs/research/instruction-dependency/predictions.json`. Full predictions include original spans, open/closed question state and ordinary diagnostics in addition to the candidate's emitted decisions. [Protocol and provenance](protocol.md)

## Independent QA scores

| Measure | Ordinary | Proposed |
| --- | ---: | ---: |
| First dependent instruction at exact span | 1/6 | 6/6 |
| Correct question and instruction with semantic dependency | 0/6 | 6/6 |
| Names the needed observable condition | 0/6 | 6/6 |
| Supplies a verified physical cue at the missing prefix | 0/6 | 0/6 |
| True repairs linked to the blocked instruction | 0/2 | 2/2 |
| False warnings on non-gap prefixes | 4/36 | 2/36 |
| Clear cases with a false warning | 2/6 | 2/6 |
| Silent or explicit abstention | 37/42 | 31/42 |

Counting the candidate's extra false repair gives 3/36 incorrect interventions on non-gap prefixes. Neither model had evidence for a particular physical cue at any missing prefix. Asking for the relevant condition was the achievable explanation. In P05 the ordinary history happens to point to the question, but its warning explains why the action is permitted and omits how the reader could know it is time. Both arms stayed silent for both independent actions and both knowledgeable readers. [Independent per-case scoring](https://github.com/kmmbvnr/brainlint/issues/162#issuecomment-7416288386)

Keep the default. The six successful paired anchors justify a prototype that suppresses a gap when an earlier answer already gives the requested observation. Require new independent domains and order-reversal pairs before integration, including cases where the wrong indication mentions the right object. Preserve later repair links without clearing the historical first warning. The current candidate fails both early-answer controls.
