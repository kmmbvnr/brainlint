# An instruction inside a note can change the reader’s task

Keep the alternative out of production. It recovers one useful shortening in the recorded Django tutorial. On transfer, it also recommends shortening an authorization step when a later instruction refers indirectly to the replacement authorized by that step. The absence of a shared extracted concept cannot establish that the original task has resumed.

## The Django edit

The baseline CLI prints “No passage edits suggested.” RED002 selected s11, s15 and s16 within one introduction. The nearest earlier instruction sends the reader to a race-condition remedy (29–31). It shares neither a task term nor a concept with the conversion instruction (52–53). Looking outside the marked note finds the earlier manual voting test (16), which shares the word *poll* with the conversion. That word identifies the application; the conversion itself starts a new phase of the reader’s stated goal.

The alternative prints this advice for the novice:

> Shorten the introductory claims on lines 36, 45 before the instruction on line 52. Preserve the explanation and the worked example from lines 36–50: For example, the ListView and DetailView generic views abstract the concepts of "display a list of objects" and "display a detail page for a particular type of object" respectively.

The suggested passage is excerpt lines 36–50, code-point range [1388, 2250). To check what a writer could retain, I applied the advice on paper. A possible shorter introduction reads:

> The poll index lists questions. The detail and results views show one question. These views fetch data, load a template and render a response. Django’s generic views handle those repeated steps: ListView displays a list of objects, and DetailView displays one object.

The reader can still match each view to the kind of data it displays and see why conversion reduces repeated code. The broad claim about writing an app without Python drops out. The voting test and empty-submission check at 16–18, the lost increment (43 instead of 44) and remedy link at 20–31, and the conversion instructions beginning at 52 all survive outside the edit. This example is a human edit; the replay generates the quoted advice above. [Source excerpt and license](../publication-transfer/protocol.md)

## Comparison

The study adds a candidate to the existing review. It looks across one top-level RST note containing exactly one instruction, into a new section with two to six introductory sentences before its first instruction. For each reader it requires at least two selected sentences including a worked example, plus a shared term between the earlier and next tasks. It withholds the extra suggestion if the note instruction introduces a distinctive word or uses a concept repeated by the next instruction. The rule consumes existing selections. It cannot nominate a passage that RED002 missed.

Counts below are **before → after**. A harmful recommendation is an editorial judgment that following the suggested edit would risk losing a required step or its rationale. These are judgments of output, not measured reader injuries or errors. The same candidate can appear for two readers; the unit is stated for each row.

| Cases and unit | Useful edits | Harmful recommendations | Missed opportunities |
| --- | ---: | ---: | ---: |
| Old Django, one novice compression at 36–50 | 0 → 1 | 0 → 0 | 1 → 0 |
| Historical Rust inclusive aside and Django concurrency note, two locations | 0 → 0 | 0 → 0 | 2 → 2 |
| Explicit task-change pair, two reader/passages | 0 → 0 | 1 → 1 | 0 → 0 |
| Indirect task-change variants, two reader/passages | 0 → 0 | 1 → 3 | 0 → 0 |
| Eight previous QA passages, 16 reader/passages | 4 → 4 | 0 → 0 | 0 → 0 |
| Additional crescent control, two readers | 0 → 0 | 0 → 0 | 0 → 0 |

In the explicit pair, both notes change what the reader must obtain. The shared replacement ID and literal words block the additional advice in each language. The current CLI already recommends cutting the Russian authorization sentence at line 9. That cut loses the reason the supervisor’s signature matters. The additive candidate leaves this existing defect in place. In the additional stress test, the next instruction says “its serial number” or “его номер” and the supplied extraction omits the binding. Both languages now get an extra suggestion to shorten the required authorization, with no instruction to preserve the authorization itself. In Russian, the baseline cut and the additional shortening concern the same passage. The count of three is recommendations over two passages. A careful human could make a safe edit; the output gives insufficient grounds for it.

The historical Rust aside at 16–26 has no selected sentence. Django’s old concurrency note likewise contains no selected sentence. Neither miss supports changing presentation. The intact Rust control and newer Rust excerpt remain quiet, and the newer Django excerpt retains four keep recommendations. Across the earlier QA cases both readers retain the notch and crescent conventions; the two building-history tangents account for all four useful cuts. The clear, unflagged recorded tutorial still produces no advice. In the lamp recording the adopter gets a note and the maintainer gets a shortening for the bracket, while both can cut the dessert. The scale recording retains four safe reader-level cuts. These additional recordings contain no RST note and are outside the table.

## Replay and limits

Run from the repository root:

```sh
BRAINLINT_OFFLINE=1 .venv/bin/python -m scripts.publication_transfer
PYTHONPATH=. BRAINLINT_OFFLINE=1 .venv/bin/python docs/research/passage-continuity/replay.py
```

The first command reproduces the ordinary CLI output for all five published excerpts. The second prints baseline actions, candidate source anchors, and the writer-facing text or abstention. Published excerpts use actual extraction and Decisions recordings. The bilingual controls and the earlier QA corpus use supplied roles and candidate signals to isolate presentation. The explicit transfer judgments were frozen before the comparison. The indirect variants are additional stress tests. A reliable return-to-task judgment needs evidence that the embedded instruction is optional for this reader or that its required outcome has already been carried forward. Submit these controls for independent QA before reconsidering a production change. [Transfer freeze](https://github.com/kmmbvnr/brainlint/issues/198#issuecomment-7417051705) · [Previous QA controls](../../../qa/reports/passage-edit-trial.md)
