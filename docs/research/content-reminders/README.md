# Do content-sensitive reminders help the author?

**Keep the default.** The ordinary word clock missed all eight needed reminders. Marking a competing referent found six of the eight locations, but the resulting edit still asked the author to name an object that the target already named. None of the six arms asked the author to supply the identifying feature. The independent panel comprised 22 readings, 11 in each language. [Issue #311](https://github.com/kmmbvnr/brainlint/issues/311) · [Independent scores](https://github.com/kmmbvnr/brainlint/issues/311#issuecomment-7431684219)

| Decision arm | Needed locations found / 8 | Unnecessary reminders / 14 | Warranted whole-reading silences / 12 | Correct first advice or silence / 22 |
| --- | ---: | ---: | ---: | ---: |
| Shipped clock | 0 | 0 | 12 | 14 |
| Identifying inline gloss (coded) | 0 | 0 | 12 | 14 |
| Similar competitor (coded) | 6 | 2 | 10 | 12 |
| Any other intervening named concept | 8 | 8 | 4 | 6 |
| Splitter section change | 0 | 2 | 10 | 12 |
| Change of scene (coded) | 2 | 0 | 12 | 14 |

English and Russian had the same counts in every arm. In each language, four readings needed a reminder, six warranted complete silence, and one needed initial teaching instead. The six arms above found respectively 0, 0, 3, 4, 0 and 1 of the four locations per language. They emitted 0, 0, 1, 4, 1 and 0 unnecessary reminders among the seven other readings. All six preserved the two initial-teaching decisions. Each arm scored 0/8 for an actionable reminder.

## What changed at the reference

**Inline reminder.** An identifying gloss supplies the earlier object's distinguishing feature. A generic same-topic gloss leaves that information missing. Every target was warm under the ordinary word clock, so the primary panel had zero baseline warnings to suppress. In a separate transport check we inserted a 600-word neutral interval before the target in each language. The clock then warned on both identifying glosses. The coded gloss suppressed 2/2 and preserved both warnings on topic-only glosses. It preserved the two taught, bare cold positives and the two recap and two mere-mention exemptions. Padding tests the suppression branch; it does not validate the elapsed-time threshold.

**Interference.** On the two short competitor passages, the semantic and count signals both found 2/2 target locations. On their equal-length unrelated controls the count signal warned on 2/2, the semantic signal on 0/2. Across the full panel the semantic signal still requested two unnecessary repeats after identifying glosses. In one English target the name was already present. The useful cue was the shape of the notch distinguishing the trays. A link back to sentence 1 did not specify which feature to restore. Van Dyke and McElree manipulated overlap between available retrieval cues and competitors under controlled encoding conditions. Our supplied relation approximates this overlap. The comparison counts editorial decisions, with no human retrieval-time measurement. [Van Dyke and McElree, 2006](https://pubmed.ncbi.nlm.nih.gov/18209744/)

**Boundary.** The section proxy warned at both headings and missed both scene changes in continuous prose. The independently scored target needed a reminder on both real shifts and on neither heading-only contrast. The coded event signal located 2/2 shifts and stayed silent on both same-context controls. Speer and Zacks studied narrative temporal shifts and access to preceding information. This study used a change of workplace as a proposed analogue. A heading contributes layout evidence and adds word time; alone it supplies no evidence that a reader needs the object's distinguishing cue. [Speer and Zacks, 2005](https://doi.org/10.1016/j.jml.2005.02.009)

**Recommendation for PM.** The observed failures warrant a bounded test of advice that names a source-grounded distinguishing feature and suppresses the edit when that feature already appears. Require an independent test of automatic feature extraction and of genuinely actionable edits before proposing a production threshold or rule. Neither a heading nor a raw concept count warrants a new default. The measured source relations were supplied by research, and both language versions share one workshop setting.

## Reproduction and provenance

The baseline is integrated main 3c58ae0, including #300. The runner verifies identical native and instrumented clock diagnostics on every input. Each other arm changes only the cold flag passed into the ordinary decider on a copy of the reader's state. It preserves rule precedence, original state updates and rendering. The row references in coding.json are manual source annotations for this offline test. The count and section arms use ordinary recorded names and splitter output. [Frozen design](protocol.md) · [Replay](replay.py)

QA Codex (GPT-6 family) wrote the original CC0 EN/RU passages, profiles and offline observations on 2026-12-05. The reconstructed prompt requested two named workshop trays with one identifying feature, fixed priors and matched word counts, contrasts in gloss specificity, competition and actual scene change, plus taught-delay, mere-mention, immediate and recap controls. QA locked the target and identifying detail before predictions. Independent scoring of 132 shuffled cards locked at 02fb0a766e35eeb0d11308ba41da263900b142f2f386f12c67c88dd10faa5770. The study used zero provider calls and cost $0.

The frozen panel is held offline (input digest 4ae4152a52a7513a5807cdc91efe23ee8a4e4c5b730339ce7c106f2b4d63a7c0). Pass its directory as the argument from the repository root. The key is unnecessary for replay.

```sh
PYTHONPATH=src python docs/research/content-reminders/replay.py /private/tmp/qa311/blind | shasum -a 256
PYTHONPATH=src python docs/research/content-reminders/replay.py /private/tmp/qa311/blind --long-gap | shasum -a 256
```

Expected hashes are f8757a4e658da38f8c5adffba63c1d524a78fe44dac3dbf3b786b0ae8469bfc0 and 7cf8814f7dde569bac78f85c7691e250f3978282f5049f35f9e47cff08212dcf.
