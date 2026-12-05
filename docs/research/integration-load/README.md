# What does a load warning ask the writer to fix?

On 14 English and Russian passages read with three levels of prior knowledge, Brainlint gave a warning at the expected line in 16 of the 24 readings that needed an edit. **None of the 24 received a useful first suggestion.** A copy instruction and a nested calculation used the same four dial names. The reader model counted four in both cases, even after four preceding instructions had explained the dials. Repeating those definitions would leave the calculation just as difficult.

Keep the current ceiling. These results give no basis for selecting new weights or a wider sentence window. Any ceiling applied to two identical scores treats both passages alike. A follow-up study could test whether a sequential observer can identify which earlier result an instruction uses, the condition that selects a branch, and the operands required there. First test whether it can recover those relations on unfamiliar text. Then test whether a writer can act on the rendered suggestion without changing the procedure.

## What the CLI measured

The runtime was main at `0048f30`. All runs used the ordinary CLI with recorded extractions. Each trace records the source, extracted roles, prerequisites, reader state immediately before the decision, candidate rules and final ordered messages. A second run without instrumentation had to produce identical CLI JSON. The observations cover three distinct samples.

| Sample | Readings | Purpose |
| --- | ---: | --- |
| D9, original documents, configurations and recordings | 12 | Count visible LOD001 warnings and match both original editorial marks |
| Independent QA, 7 passages per language × 3 priors | 42 | Judge the first actionable edit and needless edits on clean controls |
| Engineering probes, 6 conditions × 2 languages × 3 priors | 36 | Change a recorded role, a cross-sentence dependency or modifier placement under controlled conditions |

The decision uses the number of distinct eligible references in the current sentence. A concept below mastery level 2 or marked cold contributes one. Previously introduced concepts, configured vocabulary and source-grounded terminology can qualify a used reference. The unfiltered reader-state count and the eligible count can differ. The load candidate requires the eligible count to exceed the reader's ceiling. A competing rule can take precedence. Prior mentions influence activation and teaching influences mastery, so the same sentence can have different scores for different readers.

## Independent editorial comparison

QA froze the passages, profiles and judgments before seeing any output. The three overlays assign all four dials level 0 (unseen), 1 (heard of) or 2 (known). The configured ceiling is three. QA supplied the same names across the matched contrasts. The recordings lack typed operand dependencies. Each row below gives the sequence of eligible counts across a passage. Both languages produced the same pattern.

| Passage | Levels 0 and 1 | Level 2 | First displayed action at levels 0 and 1 |
| --- | --- | --- | --- |
| Copy four dials / nested calculation | 0, 4 | 0, 0 | Define a dial, line 3 |
| Copy / calculate after four explanations | 0, 1, 1, 1, 1, 4 | All zero | Introduce one dial before the others, line 11 |
| Two adjacent complex instructions | 0, 4, 4 | All zero | Define a dial, line 3, then another request at line 5 |
| Single late spike | 0, 0, 4 | All zero | Define a dial, line 5 |
| Procedure already split into branches | 0, 2, 2, 4, 2 | All zero | Define a dial, line 3 |

At the end of the recently explained passages all four dials were level 1. Their last mentions were one instruction apart. Their activation values, in order of mention, were −0.83, −0.63, −0.28 and 1.00. None was cold. Each still contributed one unit, the same contribution as an unseen configured dial. For level 2 the branch calculation was silent even though familiarity with the labels does not tell the reader which operands to use.

Of the 16 readings warned on the expected line, 12 prompted a definition and four prompted an earlier introduction. The other eight readings needing an edit were silent. On 18 clean readings, six stayed quiet and 12 drew needless advice. Across all 42 readings there were 40 suggestions (32 LOD003 and eight LOD001), including 20 on clean passages. Four asked the writer to introduce dials that had already been taught before a simple list. Six readings warranted another adjacent branch edit. Four got another definition request and two stayed silent. Overall, six of 42 readings delivered either a useful first action or warranted silence.

QA tried the implied edit. Restating dial meanings adds work for readers who already saw them. A faithful revision would first test A > B, then use D < A to choose between B+C and D−C as specified in the source. The writer must preserve the exception and both calculations. The original instruction gives no action for A ≤ B. The staged controls already make those decisions explicit. [Independent verdict and preregistered evaluation](https://github.com/kmmbvnr/brainlint/issues/275#issuecomment-7431134611)

## Where the evidence is lost

In a controlled one-sentence probe, changing all four recorded mentions from used to introduced left the loads at 4, 4 and 0 across the three priors. It changed the displayed action for levels 0 and 1 from a definition request (LOD003) to an earlier introduction (LOD001). Moving a time modifier to increase the distance between subject and verb also left all three loads unchanged in both languages. These probes isolate the effect of supplied observations. Live extraction accuracy and human reading difficulty were outside the study.

The cross-sentence probe first describes two bands left by wax on mesh. The next instruction uses that count to choose ink and felt. One recording includes a validated prerequisite linking the observation to the choice. Another omits that prerequisite but keeps the exact text. A third uses an independent tray number. All three score 2 then 2 for unseen or heard-of terms, and 0 then 0 for known terms. The first two profiles see a definition request at each position, and the known profile sees silence. This separates two failure points. The QA fixtures omit typed interactions. In the engineering ablation the dependency reaches the decider, yet the load calculation still gives the independent and dependent instructions identical scores. Adding adjacent counts would also raise the independent pair's score.

## D9 historical controls

The CLI produced 334 diagnostics across 1,056 sentence positions. The unfiltered load exceeded the configured ceiling at 182 positions. After reference eligibility, 104 positions exceeded the ceiling and generated LOD001 candidates. Competition with other rules left 62 visible LOD001 warnings, 29 in English (546 positions) and 33 in Russian (510 positions). None of the 62 displayed warnings was withdrawn. Exactly one of the two original LOD001 marks matched rule and line. The two original marks are insufficient to judge the other 61 warnings as false alarms.

| Document | Visible LOD001 | First CLI finding | First LOD001 line |
| --- | ---: | --- | ---: |
| EN Airlint Astra | 11 | RED001 line 3 | 18 |
| EN Airlint Luna | 5 | QUD001 line 5 | 23 |
| EN Airlint Terra | 5 | REF001 line 3 | 69 |
| RU Airlint Luna | 8 | LOD001 line 1 | 1 |
| EN Brainlint Terra | 7 | QUD001 line 7 | 15 |
| RU Brainlint Astra | 4 | RED001 line 3 | 41 |
| RU Brainlint Luna | 10 | MIS001 line 5 | 57 |
| RU Brainlint Terra | 9 | RED001 line 3 | 10 |
| EN database index | 0 | QUD002 line 21 | — |
| EN event loop | 1 | QUD001 line 5 | 78 |
| RU Git rebase | 0 | QUD001 line 1 | — |
| RU TLS | 2 | LOD001 line 3 | 3 |

EN Airlint Luna line 64 was the twelfth displayed finding. Six recorded introductions exceeded the ceiling of three. The warning advised an earlier introduction. The author still has to separate, for example, CMUdict pronunciation from Kokoro timing. In EN Brainlint Terra line 26 the extraction supplied four used references. Only the previously taught state-update concept qualified. The raw count was four and the eligible count was one. The extracted roles did not capture aggregation and postpasses as distinct operations for this comparison. Lowering the ceiling cannot recover that missing distinction. [Original D9 evaluation](../../../qa/reports/d9-evaluation/README.md)

## Replay and provenance

Run from the repository root with the project environment installed. For exact historical reproduction use the runtime at `0048f30` with the study scripts and archives in this folder. The outputs include the full ordered findings and every position, including silence.

```sh
export BRAINLINT_OFFLINE=1 PYTHONPATH="$PWD/src"
study=docs/research/integration-load
scratch=$(mktemp -d)
mkdir "$scratch/d9" "$scratch/qa"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/d9"
tar -xzf "$study/qa-inputs.tar.gz" -C "$scratch/qa"
.venv/bin/python "$study/replay.py" --d9 "$scratch/d9" > "$scratch/d9.json"
.venv/bin/python "$study/replay.py" --transfer "$scratch/qa" > "$scratch/independent.json"
.venv/bin/python "$study/probes.py" > "$scratch/engineering.json"
for sample in d9 independent engineering
do
  gzip -dc "$study/$sample.json.gz" | cmp - "$scratch/$sample.json"
done
```

QA released its original CC0 passages, supplied observations, profiles and editorial judgments for this study. The archive contains the inputs and `qa-key.json` contains the released key. The frozen input digest is `3a667c924024ed350fa345cba6f148ad6342b56d6bc0356b0aff48e5e9d88d20`. The key commitment is `1ea749747a7eefe932133c8c388f9897895939ab5f272cfaefed4944c32703d6` (sorted filenames, NUL, contents, NUL). The SHA-256 of the uncompressed independent predictions delivered before unblinding is `a9374745941f2e1ec896b222bc980b208e3f22da5b4801d7366b4233e26e9ca0`. The engineering probes have no independent editorial labels.
