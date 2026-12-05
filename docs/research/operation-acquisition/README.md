# Does crediting only a worked operation improve advice on the next task?

**Keep the shipped default.** A narrower mastery update recovered all four needed task-line edits and removed eight false credits for a neighboring concept. It also requested a rule on five readings where the reader already had enough information to act. Every recovered edit came after an unnecessary definition request. The first displayed decision was correct on 6/20 readings with each policy. [Independent blinded verdict](https://github.com/kmmbvnr/brainlint/issues/273#issuecomment-7431365168)

## Same task, different preparation

QA froze two new calculation tasks, one English and one Russian. Within each language the target stayed fixed. Five histories supplied a mention, a worked operation, a general rule, practice, or a rule only after the task. Each history was read by a simulated newcomer and a reader who already knew the operation. The panel tests two transfer tasks across 20 readings. Its sentence observations and late repair fields were supplied by QA. All three arms used the ordinary CLI, original observations, full prefix, same profiles and identical rendering. No live calls or human performance measures were involved.

| Outcome, judged on complete blinded reports | Shipped | Remove example promotion | Require operation in same clause |
|---|---:|---:|---:|
| Correct first displayed edit or justified whole-report silence | 6/20 | 6/20 | 6/20 |
| Useful advice at the subsequent task when needed | 0/4 | 4/4 | 4/4 |
| Correct task silence when reader has sufficient support | 14/16 | 10/16 | 11/16 |
| Unnecessary task-line requests | 2/16 | 6/16 | 5/16 |
| Correct operation mastery immediately before task | 14/20 | 14/20 | 15/20 |
| False credit for a neighboring concept | 8/20 | 0/20 | 0/20 |
| Late explanation linked to the blocked task | 0/2 | 2/2 | 2/2 |
| Unnecessary first-line definition requests | 14/20 | 14/20 | 14/20 |

The shipped state assigns every concept in an example at least operational mastery. That made the newcomer appear able to perform both tasks after a mere mention, and before the rule appeared in both late conditions. In those four readings there was no task warning to help the writer. Removing that update surfaced the missing rule but also removed genuine support from the two worked and two practice passages. Neither shipped nor removed promotion credited the two explicit rules for newcomers.

The third policy accepts a clause only when a grounded reference identifies a single concept and the clause expresses a transformation using the frozen grammar. It credited one Russian worked operation. It still missed the English worked operation, both executable rules and both practice cases. Its recognizer fired on one of ten passages, shared by two profiles. The trained reader's configured mastery was preserved across all ten tasks in every arm. Silence on those tasks gives no evidence of teaching from the passage. [Frozen protocol](protocol.md) · [Transition](replay.py)

## Historical recordings give a different view

We also replayed the 12 original #226 passages with two reader profiles each and their archived model extractions. These were model-generated observations from an earlier run; the 20 fresh readings above used independently supplied observations. The historical corpus, original profiles and task lines are available in the repository. [#226 inputs and baselines](../example-ablation/README.md)

On integrated `0ac4aa1`, the bounded recognizer credited no operation across the historical passages. Its rendered warnings matched the remove-promotion arm on 12/12 documents. Two documents changed relative to shipped. On P01 the ordinary line-5 advice asks which rule determines the local shelf code. Removing promotion replaces it with a generic request to define the code. On P04 the same change adds that generic definition request where shipped gave no task-line warning. Neither new message identifies the required calculation. The original #226 report used an earlier revision that could prescribe the wrong subtraction; this integrated replay must not be read as a reproduction of that obsolete wording.

The separate [failure-aware acceptance study](https://github.com/kmmbvnr/brainlint/pull/323) starts with an observed breakdown and asks whether its claims should enter a reader's accepted state. Here the acquisition update operates even after an intact example. A repair-link gain in the present comparison means that exposing the initial gap let the existing procedure history link a supplied late repair. It does not establish that the reader learned from practice or that live extraction can recover the operation. The four task-line gains warrant keeping task-location and wrong-credit controls in future studies. They do not outweigh the five unnecessary task requests or establish a better first edit.

## Reproduce

The runner and three transitions froze at `268bf20` before execution. The ordinary arm was checked against an uninstrumented CLI call for every document/profile configuration. The study ran offline for **$0**. From the repository root:

```sh
uv run python docs/research/operation-acquisition/panel.py /tmp/273-historical.json
uv run python docs/research/operation-acquisition/panel.py /tmp/273-transfer.json --panel "$LOCAL_QA_INPUT_DIR"
```

The first command needs only committed files. The second uses QA's locally retained manifest and its source/config/record siblings. Primary input digest `77faf13f47c86a472897e4e4e3bcd551e77ab394fa1a3f1d9c540e0e46e4fe36`. QA locked the key before execution, received 60 complete masked outputs (digest `c3d3982e23cfe22a5d93235e0b094ca6d75f8f38257d69a23c73293ef0b7ce95`), and locked scores before receiving assignments. Source and license: independent original CC0-1.0 QA Codex material (GPT-6 family), 2026-12-05. Reconstructed prompt: write two unfamiliar calculation tasks, hold each fixed across five teaching histories, supply a trained prior and an untaught neighboring concept, and preregister competency, first edit and any later repair. These are author-action judgments, not measured reader transfer.
