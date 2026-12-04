# Worked examples, missing premises and observation questions

All cases used the built-in English reader with the API key unset and `BRAINLINT_OFFLINE=1`. The original Python and physics runs replayed saved extractor responses. The independent controls below supply their own extraction annotations. They test how the CLI uses evidence it receives. They do not establish how often a live extractor will produce that evidence.

| PR and candidate | Baseline failure | Independent verdict |
| --- | --- | --- |
| #118, `f5f4fcab084d8a78a1d56709b0a09874719b2cbb`, parent `c675b39` | Python §4.1 flagged its example cue as filler (3:65), the explanation after the transcript as unmotivated (21:1), and a keyword with its expansion as overload (21:70). | **Pass**, also on `079aa5a7998f28de7920596dc28af65b93b7b09b`. All three disappeared. Adding a reference to a nonexistent calibration rule still produced REF001 at 25:1. The independent meter passage still flagged the repeated claim at 2:1 and four distinct concepts at 3:1. [PR verdict](https://github.com/kmmbvnr/brainlint/pull/118#issuecomment-7415462320) |
| #125, `a2b54b266e9316dd22478e7a112a7d709203f0cb`, parent `06ae794` | The energy introduction asked the writer to gloss the field at 3:142. That premise is unnecessary to follow why the author chose an example. | **Pass.** The introduction exited 0. The gate control still flagged the unsupported bolt position at 2:1 and explicitly requested the missing power-loss rule. Supplying the mechanism left it clean. [PR verdict](https://github.com/kmmbvnr/brainlint/pull/125#issuecomment-7415462617) |
| #128, `8b569fd63bc9d81e242f19520232a5b45e49afa0`, parent `7d543ff` | The recorded physics passage lost its observation question even after the thermometer evidence was deleted. The later definition supplied a meaning, but no measurement. | **Rework on initial head.** The recorded pair was corrected: zero open questions intact, one open question and QUD002 at 7:1 after deletion. The annotated hatch pair kept the same distinction at 4:1. A light indicating door position still falsely closed a question about tray seating. [PR verdict and exact reproducer](https://github.com/kmmbvnr/brainlint/pull/128#issuecomment-7415470561) |

## Fresh wording and boundaries

- **Worked example.** “For instance:” precedes a fenced `fold(sheet)`, followed by “The fold function bends the sheet.” The cue is tagged filler and the explanation introduces the fold function. The candidate cleared both warnings. Substituting `weigh(sheet)`, mentioning fold only in a comment, or printing it as a string kept RED001 at 1:1 and QUD001 at 7:1. The independently varied fact was whether the fence demonstrated folding.
- **Missing premise.** “The supply to the clamp failed.” → “Therefore the jaws opened.” Loss of supply does not establish which way the jaws move. Under both claim and transition roles the new-schema replay requested the missing spring fallback at 2:1. Adding “Without power a spring separates the jaws.” suppressed it. Giving the extractor an unsupported quotation about an overheated motor also suppressed the allegation. Older clients reject the new target/given fields, so the parent comparison used the original recordings and legacy gate controls.
- **Observation.** After three setup sentences the operator asks “How can we tell whether the tray is seated?” An operational definition connecting a yellow flash to seating closed the question. “A seated tray rests against the rear stop.” answered a meaning question but left the observation question open. The false closure arose when the reported light belonged to the tray but indicated the *room door*. The reader still could not determine tray position. For each synthetic variant the last extraction proposed closing the same question ID. This distinguishes validation of a proposed closure from failure to extract one.

## Repeat the checks

Run `brainlint check "$input" --backend replay --fixtures "$fixture" --format json`. Read the diagnostic rule, location and message alongside `texts[0].summary.reader_outcomes[0].open_questions`. An exit of 1 can describe entirely unrelated findings: in the original physics pair REF001 at 1:1 and RED001 at 5:1 survived in both variants. The deletion also kept LOD002 at the later definition, 9:1.

The repository includes instructions to reproduce the [Python controls](../../docs/research/python-example.md), [gate controls](../../docs/research/missing-inference.md) and [hatch controls](../../docs/research/observation-answer.md). Keep the original physics passages and their recordings local.

## Combined-main verdict

**All three fixes passed on `0977a1ed819f981a9a44b55b25476aad543f23bc`.** I repeated the Python, energy, gate, physics, hatch and original fold/clamp/tray controls together. Python and energy were clean; the broken Python passage retained only REF001 at 25:1. The missing gate fallback retained LOD002 at 2:1. The deleted physics observation retained QUD002 at 7:1 under both the original recording and the independent manual annotation. The intact versions had no open question.

On revised #128 head `131dc9b5d1b008cc71b2c1461ed6feeee2fff6a5` and merged main, the tray question stayed open at 4:1 when the light indicated only door position. The positive seating observation still closed it, and a definition still answered the meaning question. [Revised #128 verdict](https://github.com/kmmbvnr/brainlint/pull/128#issuecomment-7415651488)

The first two fixes also passed together before #128 landed. [Integrated #118 check](https://github.com/kmmbvnr/brainlint/issues/102#issuecomment-7415584330), [integrated #125 check](https://github.com/kmmbvnr/brainlint/issues/104#issuecomment-7415584530)
