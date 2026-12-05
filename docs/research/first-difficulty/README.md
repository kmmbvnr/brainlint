# When should a later explanation change the first edit?

A beginner is told to raise a flap when a named mark passes a stripe. The next sentence identifies the mark. Moving that definition forward would make the instruction usable. A second passage asks the reader to *guess* which mark has that name. Moving the very same definition forward would spoil the exercise. Brainlint recognized the unfamiliar term in both passages, found its definition at line 3, and withdrew both line 1 warnings. The author saw silence in both cases.

Across 12 new English and Russian passages and two reader profiles, independent editorial QA judged the first edit or silence complete in **18 of 24 readings**. The beginner received complete advice or warranted silence in 6/12, the operator in 12/12. Both profiles lacked the causal mapping from the indicator to the machine state. Only the operator already knew the indicator's name. The supplied observations and simulated readers limit these results to offline replay. [Independent scoring and release](https://github.com/kmmbvnr/brainlint/issues/281#issuecomment-7431327934)

## What the author actually saw

All 18 readings that needed an edit needed it at line 1. Twelve got the complete action, four got a useful but incomplete action, and two stayed silent. The six readings that warranted silence stayed quiet. No author was asked for another edit at line 3 or 5. Each row groups one English passage and its Russian counterpart. Lines 1, 3 and 5 correspond to sentences s1, s2 and s3.

| Cases | Source and expected first edit | Beginner, actual first edit | Operator, actual first edit |
| --- | --- | --- | --- |
| E4/S8 | The instruction requires the label. Move its line 3 definition before the action. | Silent. LOD003 existed at s1 and was withdrawn using s2. | Correct silence. No prefix warning. |
| G2/H3 | Guess the label, then reveal it. Preserve the order. | Correct silence. Same LOD003 withdrawal using s2. | Correct silence. No prefix warning. |
| N5/B2 | The instruction needs a name and a causal link. Line 3 supplies only the name. | Asked for the causal link. The postpass withdrew the definition request. Following the edit still leaves the name unexplained when needed. | Correctly asked for the missing link. |
| C9/A7 | The same two needs occur. Line 3 supplies only the causal explanation. | Asked for a definition. LOD002 survived as a secondary rule ID. The ordinary message omitted the available causal explanation and its location. | Correctly asked to move the explanation from line 3. |
| K1/R4 | The mark is already identified. Move the explanation of clearance from line 3. | Correct move, with repair line. | Correct move, with repair line. |
| V3/D6 | Line 3 describes a different machine. Supply the missing justification for this one. | Correct request, without a move instruction. | Same correct request. |

The final line in each passage gives an independent instruction. Keeping it quiet matters. The beginner in C9 can follow the displayed edit by adding what *tavel* denotes. They still cannot infer clearance from the position of the mark. A single complete edit would identify the mark at first use and bring the existing clearance explanation forward. For the operator only the second change is warranted. Across the six readings where moving the causal explanation alone sufficed, all six named line 3.

## Earliest observable loss

**A term needed before an action.** The fresh beginner traces contain eight prefix LOD003 candidates. Six were withdrawn at finalization. Two withdrawals preserved the intended reveal, two erased the instruction's only definition request and two removed one part of a simultaneous need. In E4 the supplied role was instruction. In G2 it was claim and the source explicitly asked the reader to guess. In both, the decider correctly raised LOD003. The postpass matched a later introduction to the term within its two-sentence window. It did not test whether the intervening task could be performed before that introduction. The source still contains evidence of the difference. The records supply no independently validated general judgment of when the reader can wait.

**Two needs at one span.** The fresh panel contains 16 prefix LOD002 candidates. None was withdrawn. Fourteen became displayed warnings. In the other two (C9/A7 beginner), LOD003 ranked first and LOD002 survived only in the diagnostic's secondary metadata. The reader history recorded both the causal gap at s1 and its repair at s2. The renderer adds a repair line to a displayed LOD002 signal. Ranking had already removed that signal from the displayed list. In N5/B2 the two candidates also existed at s1, but withdrawal promoted the causal signal. The later definition resolves what the term means without making its original timing useful. These are different points where information was lost.

**Two missing premises of the same rule.** In an additional supplied-observation probe, a panel is declared ready for storage. Two prerequisites say the surface must have dried and the seal must have set. With both unfamiliar, reversing just their array order switches the sole displayed premise. The omitted premise is already absent from the candidate list. The first-prerequisite loop in the decider stops after the first eligible LOD002. Exposing all existing secondary candidates would not recover the other premise. This is a mechanism check, outside the independent score.

**A delayed reference.** Another probe begins with “Insert this shim.” The following line opens a lid. When line 5 introduces the shim, the prefix REF001 and LOD003 are both withdrawn with s3 as evidence. Replacing the line 5 definition with one of a pad leaves the original REF001 visible. The source and alternate survive in the trace in both arms. These probes establish which referent matches and where. They have no editorial verdict about delaying that identification.

## Checking the earlier #310 failures

We reran the 32 original cases with both profiles through the ordinary CLI at `0ac4aa1`. The private historical texts and QA key remain in their original location. The earlier study compared two state-update policies. This audit follows the shipped path only. [Earlier independent comparison](https://github.com/kmmbvnr/brainlint/pull/323)

| Historical learner readings | Prefix, final decision and first edit |
| --- | --- |
| P12 (RU), P22 (EN) | At line 1 the sorting instruction produced LOD003. At line 3 the term was introduced. Finalization withdrew the candidate at s1, citing s2. Both full reports were silent. The practiced reader had no corresponding first-use gap. |
| P11/P14, P16/P25, P35/P40 | All six line 1 comparisons produced a sole LOD001 candidate. It survived. All six first messages named the operands and asked for an earlier introduction. The author needed to separate the two comparisons before selecting a difference. The second sentence was dependent, clarifying or unrelated across the three pairs. None changed that first instruction. |

The six overload observations retained the comparison in the source and claim. The overload branch reduced its evidence to the count and names of the loaded terms. Its suggestion then prescribed an earlier introduction. No alternate comparison-specific edit entered ranking. Moving definitions or changing the withdrawal window cannot recover that edit.

The 64 historical readings produced 37 prefix candidates: 12 RED001, seven LOD003, six LOD001, six LOD002 and six MIS001. Three LOD003 were withdrawn. Two pointed forward to a definition. The third (P38 learner) pointed *back* to s1, where the term had already been reported. That was duplicate suppression, not later repair. All 34 surviving candidates were displayed. The count includes 12 RED001 suggestions and says nothing about their editorial quality.

## Scope of the postpass

The sentence pass checks each candidate before choosing the first survivor. REF001 and LOD003 seek later introductions. Partial term coverage can re-anchor a surviving LOD003 to the unaddressed term. LOD001 seeks coverage across consecutive examples or analogies. QUD001 can be withdrawn by a related question or motivation. The default late-resolution and example windows are each two sentences. The pass also suppresses some repeated reports using earlier anchors. LOD002 uses reader-history repairs in the message and can remain visible after a later explanation. The table and totals above count actual withdrawals. The other branches are described from the implementation and covered by the existing postpass tests. [Postpass implementation](../../../src/brainlint/rules/postpass.py) · [Postpass controls](../../../tests/test_postpass.py)

Preserve a reader's first difficulty, its span and any later repair as separate facts when studying interventions. Test whether the next action needs the missing information before withdrawing its warning. In a separate comparison, render one author edit that can cover both surviving needs when they are distinct. Score whether carrying out that edit actually fixes the instruction, and keep the guessing exercise, wrong machine, practiced reader and duplicate-report controls. A numeric window change alone cannot separate E4 from G2, whose definitions arrive at the same distance.

## Reproduction

The CC0 QA archive contains all 12 original texts, profiles and observations. The released key records the judgments frozen before scoring. The compressed trace contains the exact ordinary plain messages, complete ordered diagnostic data (except local paths), each validated extraction, source span, prerequisite mastery, prefix candidates and secondary signals, final decisions, withdrawal targets and reader events. Offsets are half-open character offsets into the source. Each instrumented run must match an uninstrumented ordinary CLI JSON run. Signals without their own span inherit the recorded sentence span. Whole repair sentences and their offsets are available by following the sentence ID in the same reading.

Run from the repository root in the project environment. For historical reproduction use the production runtime at `0ac4aa1` with the scripts and archive in this folder.

```sh
export PYTHONPATH="$PWD/src" BRAINLINT_OFFLINE=1
study=docs/research/first-difficulty
scratch=$(mktemp -d)
tar -xzf "$study/inputs.tar.gz" -C "$scratch"
.venv/bin/python "$study/replay.py" "$scratch" "$scratch/frozen.json"
.venv/bin/python "$study/replay.py" "$scratch" "$scratch/events.json" --events
gzip -dc "$study/trace.json.gz" | cmp - "$scratch/events.json"
.venv/bin/python "$study/probes.py" "$scratch/probes.json"
shasum -a 256 "$scratch/frozen.json"
```

Input commitment `b83ac725489b0928b381f1693c3d0239399d509d02669f3f82fd7e90494e5366`. Key commitment `b49b929cea05cb66e73fa3877675ed1d4538b860d50a7211459413013b229e57`. QA hashed sorted filenames, NUL, contents, NUL. The pre-scoring output SHA-256 was `c9748d53feb8664363ef19dc8588cfccb75a3d02c9ce61956c7616e937cf33be`. The supplementary event trace reproduces that file exactly after removing each row's added events and serializing with the same options. The historical panel can be verified locally by passing `/private/tmp/qa310/blind` to the same replay command. No live extraction or human reader experiment was performed.
