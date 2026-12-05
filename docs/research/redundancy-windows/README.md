# When does RED001 recommend folding new information?

At revision `84ddf19`, the shipped reader configuration produced **zero window findings in 12 D9 documents**. Raising each reader's informativeness floor to one still produced zero. Four RED001 sentence findings survived at either floor. They have a separate cause and a different proposed edit.

## Recorded documents

| Input and reader settings | Original sentence / window | Forced floor 0 | Forced floor 1 |
| --- | ---: | ---: | ---: |
| Twelve full D9 articles, one assigned reader per article | 4 / 0 | 4 / 0 | 4 / 0 |
| English event-loop guide, three readers | 0 / 0 | 0 / 0 | 0 / 0 |
| Russian hash-table guide, three readers | 0 / 1 | 0 / 0 | 0 / 1 |
| Russian spring passage, two readers | 0 / 0 | 0 / 0 | 0 / 0 |

Counts are rendered diagnostic objects. All runs reuse fixed extractions. The D9 baselines use the #261 original Markdown and reader profiles at floor zero. Their warnings were recomputed with the evaluator revision above. The examples use their recorded OpenAI extractions and configured readers; the spring case uses the recorded regression fixture. The paired overrides change only the floor. For the multi-reader examples, “forced” applies to every reader and neither their prior knowledge nor their goal changes. Per-document output includes the affected readers, exact proposed edit and source span in [recorded-results.json](recorded-results.json).

**Sentence decisions.** The ordinary code path tests for a filler or paraphrase role, no introduced concept, and no claim outside the reader's existing claim set. Structural table entries are exempt. Other rules can take priority. At lines 3, 3 and 3–4 respectively, the English Airlint Astra, Russian Brainlint Astra and Russian Brainlint Terra outputs propose cutting a repository snapshot label or repository link. Applying the suggested cuts loses a label or provenance. At line 26 of the Russian TLS guide the cut removes cipher suites from the list of data the client sends. None of these four edits is warranted on inspection. Changing the floor cannot repair this sentence-level problem.

**Window decisions.** Within a section the postpass seeks a contiguous run of at least five steps whose concept load is strictly below the floor. Protected table entries and competing findings break a run. A question opened or closed inside the run guards the whole run. A later prerequisite can also guard it if it quotes a sentence inside the run as given evidence and its dependent sentence comes after the run in the same section. The detector never requires each claim to have been established before. At floor zero a nonnegative load cannot pass. At floor one even a new local constraint can pass if its words are all familiar.

The Russian hash-table example illustrates why the actual wording matters. The expert’s original floor is 0.4. Lines 9–17 form one window with five prose sentences, two mechanisms, one claim, one definition and one analogy. The span also encloses the bucket-index code example. The expert has implemented a hash table, so folding a refresher may help that reader skim. Their stated task is to assess the guide for interns. Hiding the only worked index expression and the collision explanation from interns would make that review harder. The output recommends a collapsible note. It keeps the passage accessible but adds an extra action for any reader who needs it. Its value for this mixed audience is unresolved.

## Independent paired guides

QA froze ten original CC0 mini-guides and their editorial judgments before seeing the outputs. The five English and five Russian guides use supplied extractions and explicit known levels for the same nouns within each language. Each passage has identical observations, goal and overlay at both floors. These controls measure the decision given those observations. They do not measure extraction frequency or comprehension in human readers.

| Source IDs (EN / RU) | Floor zero | Floor one | Consequence with the note closed |
| --- | --- | --- | --- |
| P7 / S4, new operating constraints | Quiet | Fold lines 7–11 | Hides the exception for a cracked dry tray or torn clean sheet and the capacity constraint. Two harmful folds. |
| H2 / Z9, genuine restatements | Quiet | Fold lines 7–11 | Line 3 already gives the entire rule. Two useful folds, both missed at floor zero. |
| X5 / C2, decorative facts | Quiet | Fold lines 7–11 | These details can sit outside the task, but the stamps or drawings are new facts. Two useful placements with an incorrect redundancy rationale. |
| N8 / V6, retrieval question | Quiet | Quiet | The recorded open question breaks the case for folding. Two warranted silences. |
| F3 / B1, observation and dependent instruction | Quiet | Fold lines 7–12 | Hides the tag convention, the observed tag and the instruction that relies on it. Two harmful folds. |

QA scored floor zero **8/10** and floor one **4/10** for correct action *and reason*. At floor one, two folds correctly identify redundancy, four hide necessary material, two improve placement for a different reason and two guides stay quiet. Neither arm emitted sentence-level RED001 on these ten passages. Each row represents two languages of one family. The twenty configurations are ten paired passages, not twenty independent editorial problems. [Frozen key](qa-key.json) · [Full CLI predictions](transfer-results.json) · [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/277#issuecomment-7430953356)

The source trace explains the difference between the last two rows. N8/V6 open a question at line 9. F3/B1 also contain evidence of a dependency: the final instruction’s recorded prerequisite names the white-tag observation at line 10. That instruction itself has low load and lands **inside** the proposed window. The guard only searches for consumers after the window. H2/Z9, on the other hand, have five claim-role sentences whose recorded claim repeats line 3. This is positive evidence for redundancy independent of the reader knowing the two nouns.

**Disposition.** Keep the default floor at zero. These results support a targeted follow-up for opt-in windows. Test whether every substantive claim already appeared with the same participants, direction and qualifications, and check dependencies whose consumer is inside the proposed fold. Evaluate the section with the proposed note closed, including whether an earlier claim still answers the task. Preserve genuine restatements. A separate relevance judgment would be needed to justify moving decorative information. The D9 corpus supplied no window positives, and this study tested no replacement rule.

## Reproduce

Use the locked repository environment with Python 3.12+ on `84ddf19`. Run from the repository root. The scorer launches the ordinary CLI with the replay backend, checks the exit code and requires a complete text result. It reads each emitted diagnostic’s variant and slices the original source using the reported offsets. The original RED001 settings and the absence of any live review calls are common to both paired runs.

```sh
study=docs/research/redundancy-windows
scratch=$(mktemp -d)
mkdir "$scratch/d9" "$scratch/transfer"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/d9"
tar -xzf "$study/transfer-inputs.tar.gz" -C "$scratch/transfer"
.venv/bin/python "$study/replay.py" "$scratch/d9" > "$scratch/recorded.json"
.venv/bin/python "$study/replay.py" "$scratch/d9" --controls "$scratch/transfer" > "$scratch/transfer.json"
cmp "$study/recorded-results.json" "$scratch/recorded.json"
cmp "$study/transfer-results.json" "$scratch/transfer.json"
```

QA’s CC0 inputs and observations were frozen with digest `0222df1075549e7dfd71b801ac14c2ae5e04129ee55f5bb82e6e8443fd6415f6` (sorted filenames, NUL, raw bytes). The precommitted key SHA-256 is `e681ab2dc126852fc523a13bfee7aeaf93af4615d130cefa6d6568bea59eb207`; the predictions delivered before release hash to `a0048c2b603e37a0aa872a89751573c06760c42101e59b40db6c7d50bf19aab5`. All scoring concerns the edit proposed to an author. No actual reader performance was measured.
