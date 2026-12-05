# Does the reader already know what the note would hide?

An English guide asks a clerk to assign a number to a strip with eight circles. One circle is reserved for the seal, so the answer is seven. Folding the only worked example leaves the clerk with the instruction to “use the desk convention” and no way to recover the convention. In the Russian guide, four pairs of holes give eight places plus one for the cover. Closing the proposed note hides the information needed to answer nine.

**Keep the default informativeness floor at zero.** Requiring an earlier matching claim protected all four necessary passages in an independent bilingual panel. It also missed both genuine restatements. The first author action and its reason were correct in 4/8 guides, exactly the result with floor zero. Floor one found both useful folds but also hid necessary material in four guides and misdescribed two optional stories. The evidence supports keeping this comparison in research. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/313#issuecomment-7431717419)

## What the writer and the primary reader saw

QA froze eight guides before seeing the outputs. Each language contributed a restatement, an exception, an off-goal story and a mixed-audience worked example. We ran the full CLI in each arm. For every proposed window we wrapped its actual source span in a closed collapsible note. QA inspected all 24 edited views against the original tasks, including copies with no suggested edit. All eight floor-one folds covered lines 7–15. On this panel the fold was the first and only advice. The other two arms produced empty reports.

| Metric in each language, four guides each | Floor 0 | Floor 1 | Floor 1 plus exact claim gate |
| --- | ---: | ---: | ---: |
| Correct first author action and reason | 2/4 | 1/4 | 2/4 |
| Genuine restatement folded (recall) | 0/1 | 1/1 | 0/1 |
| Genuine restatements among suggested folds (precision) | Undefined, no folds | 1/4 | Undefined, no folds |
| Necessary passages wrongly folded | 0/2 | 2/2 | 0/2 |
| Correct stated reason among proposed folds | Undefined | 1/4 | Undefined |
| Correct advice to relocate the decorative story | 0/1 | 0/1 | 0/1 |
| Primary reader can answer with the note closed | 4/4 | 2/4 | 4/4 |

- **Useful folds, J6/P2.** Floor one asked the writer to offer the desk notes as a collapsible note. The earlier visible rule still sent the blue-strip guest to the east entrance and the round-stamped sheet to the blue folder. The claim gate kept all five paraphrases open. Their supplied claim strings differed from the first rule despite expressing the same instruction.
- **Necessary exceptions, T3/W7.** The earlier English rule says guests *normally* use the east door. Closing the note hides the instruction to wait and exchange an expired strip. In Russian the ordinary blue-folder rule cannot tell the reader to return a sheet with a crossed-out signature to its author for a new signature. Silence preserves both qualifications.
- **Optional placement, A8/M5.** The concert archive and the illustrated folder add genuinely new historical details. The procedural task still works when either story is folded. Floor one makes the detour optional, but calls the information familiar and leaves it in place. A writer could relocate the story outside the task. Neither silent arm gives that advice.
- **Mixed audiences, N4/C8.** Both the primary learner and secondary regular received the fold. The edited document no longer teaches the calculation needed for seven or nine. A regular's presumed familiarity with the routine does not supply the primary reader's missing steps. The gate preserved the examples because their claims had no earlier witnesses.

The edited Markdown and corresponding closed-note text are in [the edited copies](edited.tar.gz). These judgments concern what a text lets a reader work out. No human participants performed the tasks.

## What the gate checked

Runtime `e7f8934` first ran its normal sentence and window rules, including the ordered-dependency protection from #298. The research gate examined only surviving RED001 windows at floor one. For every sentence in the proposed run it required at least one extracted claim. Every claim had to match an exact canonical string in that reader's state *before* the window and in an earlier sentence still visible outside the fold. A missing claim or witness caused the gate to abstain. For surviving suggestions the renderer retained the normal author wording. The trace records each witness sentence and each missing claim.

This comparator uses prior textual evidence. Term mastery and a profile description do not certify an operational proposition. Even an earlier accepted claim is an imperfect proxy for a reader having learned it. Checking only the current vocabulary load loses owner, direction and exception information entirely. Checking strings retains only the distinctions the observer put into those strings.

**Controlled loss of meaning.** Additional English and Russian probes changed one factor in a repeated cart route: hall A to hall B, northbound to southbound, or an exception on Friday. With faithful supplied claims, the gate retained all six changed windows and folded both literal repeats. When we deliberately encoded the changed sentence as the earlier proposition, it folded all six changed windows and removed the sole evidence for the change from the visible copy. For example, the visible rule said “In hall A, the cart goes from north to south on weekdays.” The last source sentence said “In hall A, the cart does not run on Fridays.” Assigning the earlier weekday claim string to that last sentence made the gate fold the Friday exception. With the note closed, the remaining weekday rule gives the wrong Friday schedule. This measures exact string membership under the supplied encodings. A semantic entailment checker was not evaluated. These probes were outside blind scoring.

## Repeating the historical and recorded comparisons

**Historical #277, supplied claims.** On current main at the study revision, floor one folded six of ten mini-guides. H2/Z9 contained genuine restatements, P7/S4 hid necessary constraints, and X5/C2 hid optional stories for the wrong reason. #298 already protected F3/B1. The claim gate kept exactly H2/Z9 as folds. When those notes were closed, line 3 still put dry trays on the upper rack and clean sheets in the upper drawer. Their supplied observations used an identical claim for the prior rule and every restatement. Floor zero missed both useful folds. In the fresh J6/P2 guides, changing the wording changed the supplied claim strings. The historical result therefore overstates transfer to unfamiliar paraphrases. [Historical panel and judgments](../redundancy-windows/README.md)

**Ordinary recorded extraction.** None of the 12 full D9 documents yielded a window under their original profiles, forced floor zero, forced floor one or the gate. The recorded English event-loop guide also had no window. These documents provide no positive estimate of fold quality. The Russian hash-table guide did provide one: its shipped profile with expert floor 0.4 and forced floor one both offered lines 9–17 as a collapsible note for the expert. The first whole-document advice in all arms was MIS001 at 3:1 for the novice. Closing the expert's note removed the sole worked bucket-index expression at line 13 and the collision definition at line 16. An expert who already knows the calculation may skim it. An intern relying on the text can no longer compute the index, and the expert's stated task includes assessing it for interns. Floor zero and the gate kept that material visible. These three sets of records use historical OpenAI extractions. The two QA panels and the controlled relation probes use supplied observations. No new extraction was requested.

A future comparison would need evidence that two differently worded claims express the same operation with the same participants, direction and conditions. Score false equivalence and missed paraphrases separately. If the author action concerns relevance or placement, judge that action on its own rationale. The fresh gate has zero recall for paraphrased restatements and does not justify a production change.

## Reproduce

Run from the repository root with the project environment and runtime at `e7f8934`. The inputs and editorial judgments are QA's CC0 originals. The input commitment was `6dd9f6469c68d5120579995785d28d4dc4829bec533a0ab42cfe3e195c875b01`; the key commitment was `615e450dc97f58cae00ba98331d2d0c669a5cfd352c150ee2fcb047e0bdcb26f`. Frozen output SHA-256 was `018be57ed5d12cfa56c60d63c33a50be4b412b579a9d04903c0e22c67e5edf22`. Each arm includes ordered plain advice, diagnostic spans, claim witnesses, edited Markdown and the visible text with notes closed. Uninstrumented JSON must match the standard arms.

```sh
export BRAINLINT_OFFLINE=1 PYTHONPATH="$PWD/src"
study=docs/research/propositional-fold
scratch=$(mktemp -d)
mkdir "$scratch/fresh" "$scratch/old" "$scratch/d9"
tar -xzf "$study/inputs.tar.gz" -C "$scratch/fresh"
tar -xzf docs/research/redundancy-windows/transfer-inputs.tar.gz -C "$scratch/old"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/d9"
.venv/bin/python "$study/replay.py" "$scratch/fresh" "$scratch/fresh.json" --edited "$scratch/edited"
gzip -dc "$study/predictions.json.gz" | cmp - "$scratch/fresh.json"
.venv/bin/python "$study/replay.py" "$scratch/old" "$scratch/old.json"
.venv/bin/python "$study/replay.py" "$scratch/d9" "$scratch/recorded.json" --edited "$scratch/recorded-edits"
.venv/bin/python "$study/relations.py" "$scratch/relations.json"
```
