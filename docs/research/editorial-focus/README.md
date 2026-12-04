# Which thought could the writer move?

**Give passage-level advice as an optional editorial review.** In the Seedkit article, move the fallback architecture at line 64 to a maintainer note for prospective Django adopters. Keep the hybrid proposal at line 60: it answers the title’s question about how a skill and a scaffold might coexist. For maintainers, both proposals belong in the comparison; the fallback can be shortened. These are one researcher’s editorial judgments about recoverable information. We did not measure reading time or reader comprehension.

## Reading Seedkit in order

At the opening the adopter wants to know whether to try this generator and what it can reliably deliver. The maintainer wants to know what to change or test next. At each row below, the first-read judgment uses only the prefix. Returns and dependencies become visible later. Coordinates refer to the original cached default-reader run at `103cb7b`.

| Original thought | Question on arrival and thread introduced | Return or later dependence; suggested edit |
| --- | --- | --- |
| 11, s2–3, assembly analogy | Why prefer a configurable tool? The analogy introduces a reason to value participation. | The comparison with fixed templates resumes at 13 after two sentences; the conclusion reuses the metaphor at 81. Keep its setup if the ending stays. |
| 17, s8–9, author’s Django history | What motivated this alternative? The paragraph introduces the author's experience and desire to encode it. | The design appears in the next sentence at 19. No later numerical result relies on the biographical detail. A one-clause shortening is plausible for an adopter; the author's voice gives a reason to keep it. |
| 38–40, s22–24, validation steps | What does refinement actually test? The example gives the configurations, startup check and instruction repair. | The interpretation at 42–44 and reliability claim at 48 depend on those steps. Keep the example and the scope caveat at 48. A claim about successful startup still needs extra evidence to support feature readiness. [Evidence audit](https://github.com/kmmbvnr/brainlint/pull/138) |
| 56, s35–36, missing deployment choices | What remains unreliable? A concrete missed option motivates a proposed fix. | The discussion shifts to model capability at 58. For an adopter preserve the limitation even if the two implementation examples are compressed; a maintainer needs an example to reproduce the omission. |
| 58–62, s37–41, smaller models, hybrid design and compatibility | Can a skill replace a fixed scaffold under these constraints? The hybrid allows a qualified answer. Compatibility is still open. | S39 explains s38; s40–41 delimit the claim; s42 depends on the smaller-model premise. The title comparison returns at 81. Keep the alternative and the uncertainty for both readers. |
| 64, s42, backup architecture | After the compatibility question, the writer introduces a conditional fallback for who asks the questions and who generates code. | This branch lasts one sentence. The adopter's action resumes at s43, line 68, under the heading at 66. The commands and the conclusion (s43–47) do not require the fallback. Keep it accessible for the maintainer. |

**Worked edit.** Four local variants changed only s42 or its placement. The original file was read only. The shortened replacement was *If smaller models fall short, a questionnaire could hand generation to a stronger model.* The note version moved the original paragraph after the conclusion under a maintainer heading. The cut version removed only the paragraph. Whitespace-delimited counts include Markdown; they indicate position, not measured reader effort.

| Variant | Words before the installation heading | Author-side recovery check |
| --- | ---: | --- |
| Keep | 804 | Main claim (48–50), validation (38–40), uncertainty (48 and 62), installation (68 onward) and full backup plan available. |
| Shorten | 780 | All four core elements and the two-stage fallback remain. Specific model examples and the context-management detail disappear. |
| Move to note | 766 | All four elements remain and the full fallback is available to a maintainer. The extra note follows the original rhetorical ending; an endnote link would help discovery. |
| Cut | 766 | All four core elements remain, but a maintainer loses the only account of this particular fallback. Moving offers the same path length to installation. |

The default command on the original returned no RED001/RED002 warnings (47 cached extractions). We also ran the same code rules on the four actual variants with adopter and maintainer profiles and the fixed original extractions. The shortened sentence used a synthetic claim extraction. None of those eight profiled replays emitted a RED warning. For moved text, reusing the sentence's old extraction holds it fixed despite the changed prefix. No owner input or replacement was sent to a service. The live opt-in test below uses separate originals.

## Fresh controls and comparison

The [frozen cases](cases.json) have 11 sentences across two tutorials, two reader goals and 22 editorial judgments. The opening of the lamp tutorial poses the delivery check. Its paired-witness analogy prepares the agreement test, the concrete green-lamp example supplies the operating decision, and the dark-lamp caveat prevents an unsafe inference. S5 spends one sentence on servicing the bracket before s6 resumes the check. S7 introduces an unrelated dessert before s8 returns to the slip. The three-sentence stripe tutorial needs zero edits.

A worked public revision can retain s1–4, move the bracket sentence to a service note, retain s6, cut s7 and finish with s8. A maintainer's shorter inline alternative for s5 is *The bracket folds away for servicing.* Either revision preserves the paired-lamp claim, green example, inconclusive-reading caveat and recording instruction. Cutting s5 instead loses the only service detail. Cutting s7 loses none of these items for either reader. Cutting the analogy erases its explanation of why to compare both readings.

| Baseline | Actionable leads found | Missed detours | Flags at frozen keep locations | Harm if every flag becomes a cut |
| --- | ---: | ---: | ---: | ---: |
| Default RED001 (RED002 off), projected to both goals | 0/4 | 4/4 | 0/18 | 0 cuts |
| RED001 with explicit profiles | 0/4 | 4/4 | 0/18 | 0 cuts |
| Opt-in RED002 plus RED001 | 4/4 | 0/4 | 1/18 | 3/5 flagged reader locations |

Each core sentence introduced a new literal claim in its fixed extraction. RED001's filler/paraphrase check therefore gave no lead. On actual opt-in Decisions responses RED002 flagged the service aside and dessert for both readers, plus the analogy for the adopter alone. All five flags appeared in diagnostics. For the adopter it found 2/2 opportunities but a blanket cut would harm 2/3 flagged locations. For the maintainer the corresponding counts are 2/2 and 1/2. Both readers kept the worked example and caveat; neither received a flag on the clear tutorial (0/6). The frozen readers disagreed on the preferred action at 1/11 locations: move versus shorten at s5. Both received the same warning there. A RED002 signal identifies possible irrelevance; it does not distinguish those edits.

The public originals and fixed extractions were generated by Codex (GPT-6) on 2026-12-04 under repository MIT; prompt and scoring are in the protocol. The live experiment used 22 actual calls, 7,627 input tokens and estimated **$0.0007627 of $0.10**. Reproduce without calls using `BRAINLINT_OFFLINE=1 uv run python -m scripts.editorial_focus`. These scores are conditional on two constructed documents, one editorial judge and the supplied extraction. [Protocol](protocol.md) · [Recordings](goals.json) · [Runner](../../../scripts/editorial_focus.py)

## External evidence and limits

Grosz and Sidner distinguish a discourse segment's purpose from its surface topic and describe how an interrupted purpose can resume. This motivates recording the return point and checking later dependencies. It does not prescribe cutting an interruption. The UW–Madison Writing Center’s reverse-outlining exercise gives an editorial check: describe each paragraph’s work in the argument, then compare possible placements. [Grosz and Sidner](https://aclanthology.org/J86-3001/) · [UW–Madison reverse outlining](https://writing.wisc.edu/handbook/processandstructure/reverseoutlines/)

Harp and Mayer manipulated interesting, irrelevant details in explanatory science lessons and measured recall and transfer; placement affected the results. That supports experimentally comparing deletion with relocation. It does not establish that a technically useful fallback or an analogy impairs this particular audience. [Harp and Mayer, 1998](https://doi.org/10.1037/0022-0663.90.3.414)

Prior #24 validation already found threshold sensitivity: at 0.5 the separate annotated-passage check caught 4/6 marked off-goal cases without negative controls; at 0.9 it caught none. QA also found that deleting a five-sentence hash-table window for an expert would remove material needed by another reader. Better CLI grouping can make this disagreement visible, but it supplies no evidence that a shorter article improves understanding. [#24 transfer results](../decider-comparison.md) · [QA reader disagreements](../../../qa/reports/integrated-reader-advice.md)

For a prototype, show the exact removable thought, the reader and active purpose, where the thread resumes, and what changes if the writer accepts the edit. Preserve the original prefix judgment. Use RED002 as a possible lead; allow an editor to retain a passage or move it to a note. Before release, have independent writers judge paired revisions on unfamiliar articles, including productive digressions and zero-edit controls. Track harmful cuts as well as missed detours. [Developer proposal #154](https://github.com/kmmbvnr/brainlint/issues/154)

## Can a narrower RED002 decision safely recommend deletion?

**Keep RED002 opt-in.** The second study asks whether a stricter deletion prompt improves on the current goal-relevance question at the same 0.5 threshold. All original labels were preserved. We froze an additional eight-sentence scale tutorial, two reader priors, expected edits and the revised question before running either arm on the holdout. Each pair received identical sentence, extraction, goal and prefix state across arms. Only the predicate instructions changed. This is one held-out passage with two simulated readers and one editorial judge. [Frozen revision](revision-protocol.md) · [Holdout](holdout.json)

| Cases and rule | Correct cut suggestions / desired cuts | Harmful cuts / protected locations | Missed desired cuts |
| --- | ---: | ---: | ---: |
| Lamp and stripe, current RED002 treated as cut | 2/2 | 3/20 | 0/2 |
| Lamp and stripe, revised deletion question | 2/2 | 3/20 | 0/2 |
| Scale holdout, current RED002 treated as cut | 4/5 | 0/11 | 1/5 |
| Scale holdout, revised deletion question | 5/5 | 2/11 | 0/5 |

The original scores were unchanged at the operating threshold. On the scale holdout both versions correctly marked the unrelated curtains at s6 for both readers and the empty filler at s7 for both readers (0/2 missed filler for either version). RED001 alone caught the empty filler for 2/2 readers and the unrelated but informative curtains claim for 0/2. RED001 uses redundancy; the curtains introduce a fact that serves neither task.

The novice had 2/2 desired cuts and no harmful cuts in either arm. For the experienced dispatcher the revised question recovered the once-only tare gloss, improving correct cuts from 2/3 to 3/3. It also marked the worked subtraction at s4 and the wet-crate caveat at s5, raising harmful cuts from 0/5 to 2/5 protected expert locations. The caveat specifies when to wait before weighing. Familiarity with net weight does not imply knowledge of that condition. Both versions would still delete the lamp analogy for the adopter and erase service information for both readers. Asking a stricter question did not protect the detail both readers preferred to shorten or move.

We reproduced the earlier mixed-layout failure with the expanded #24 first-repetition recordings and the historical adapter: en-01 s1 still gives the target RED002 for motivating the scraper, while the novice's former RED001 deletion is now suppressed. In en-04 s2 the empty-praise comparison gives RED002 to target and expert only, missing the novice. We also inspected the #24 isolated shared recording for ru-12: at 0.5 the expert falsely flags the first recovery instruction (0.74); the preview itself stays below threshold for all three. The separate individual-reader replay in #62 kept that useful preview for all three. These are distinct request layouts. [Reproduction instructions](../../../qa/reports/optional-decisions.md) · [Historical scraper verdict](https://github.com/kmmbvnr/brainlint/issues/73)

Across all three original tutorials the two arms used 76 actual calls in total, 28,921 input tokens, estimated $0.0028921 of the $0.10 cap. This total includes the first 22 calls reported above. Offline replay reproduced the row-level candidates and displayed findings. Preserve the current default and defer the revised deletion prompt. The scoped developer proposal is for an **optional passage-review prototype** with explicit choices and independent QA. These data support testing whether that interaction helps a writer; they supply no release evidence for a default cut operation.
