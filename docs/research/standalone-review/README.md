# Which reviewer gave the better first edit?

**Standalone Astra won this head-to-head.** Independent QA preferred Astra on 5 of 8 passage/profile pairs, Brainlint on 1 and tied 2. Against the frozen first-location-and-reason key, Astra scored 5/8 and Brainlint 2/8. Astra identified 3/4 required edits; Brainlint identified 0/4. Both correctly stayed quiet on 2/4 readings keyed for silence. The eight comparisons cover four original Russian adaptations, not eight independent source passages.

The clearest difference came from the bead calibration. For both readers, a statement extended a low-speed relationship to every speed. Astra identified the first offending line and recommended limiting the claim to its supported range. Brainlint gave no warning. Following Astra's advice would keep the valid measurement and remove an unsupported generalization. Brainlint's one preferred result came on the graduate slit reading: it stayed quiet, whereas Astra wanted to add a formula to a qualitative demonstration the graduate could already follow.

| Passage and reader | Brainlint's first review | Astra's first review | QA preference and likely editorial consequence |
|---|---|---|---|
| Mirror, novice | Line 2: explain why shortest distance gives shortest time at constant speed | Line 2: state the physical least-time principle | **Astra.** The geometry is accessible to this reader; the physical basis for optimizing the path is a more useful addition. Both missed the frozen key of silence. |
| Mirror, graduate | Same line-2 reminder | Silence | **Astra.** Repeating the constant-speed relationship would interrupt an already accessible construction. |
| Carts, novice | Silence | Silence | **Tie, shared miss.** Both leave the novice to work out how to subtract camera velocity with the correct signs at line 4. |
| Carts, graduate | Silence | Silence | **Tie, correct silence.** This reader can change reference frames and check the signs. |
| Bead, novice | Silence | Line 4: restrict the calibration's range | **Astra.** Prevents extrapolation while retaining the valid low-speed doubling test. |
| Bead, graduate | Silence | Line 4: same restriction | **Astra.** The reader's prior does not make the universal claim true. |
| Slit, novice | Silence | Line 4: connect narrowing the aperture to greater angular spread and a wider distant band | **Astra.** Supplies the missing qualitative prediction without removing the individual-impact demonstration. |
| Slit, graduate | Silence | Line 4: introduce a quantitative width formula | **Brainlint.** The formula imposes extra notation for a prediction this reader can already make. QA found no material new physics error. |

The intentionally clear mirror construction exposed a weakness in the key. QA originally expected silence for both readers because the geometry was fully developed. On seeing the masked novice reviews, QA recognized a different gap: knowing how to minimize travel time does not tell a beginner why the physical ray takes that path. The key stayed locked; Astra received a preference win there but no exact-key credit. Crediting that defensible, unanticipated suggestion separately gives QA’s practical first-action count of 6/8 for Astra and 2/8 for Brainlint. [Independent verdict](https://github.com/kmmbvnr/brainlint/issues/252#issuecomment-7422507539) No card contained a second finding. No proposed edit was judged to introduce a material factual error. QA evaluated possible editorial consequences, not actual changes in student learning.

## Time and spend

| Reading | Brainlint seconds | Astra seconds | Brainlint USD | Astra USD |
|---|---:|---:|---:|---:|
| bead, graduate | 0.02 | 3.10 | 0.00000 | 0.00889 |
| bead, novice | 6.35 | 3.17 | 0.00043 | 0.00904 |
| carts, graduate | 0.01 | 2.25 | 0.00000 | 0.00726 |
| carts, novice | 8.76 | 11.12 | 0.00069 | 0.01791 |
| mirror, graduate | 0.02 | 2.86 | 0.00000 | 0.00901 |
| mirror, novice | 10.93 | 5.56 | 0.00074 | 0.01196 |
| slit, graduate | 0.02 | 7.84 | 0.00000 | 0.01570 |
| slit, novice | 8.20 | 7.78 | 0.00060 | 0.01580 |

Across eight reviews, Brainlint cost $0.00245872 and took 34.30 seconds. Astra cost $0.09557 and took 43.70 seconds. Total estimated spend was $0.09802872 of the $0.50 cap. Brainlint made 20 Luna requests; the second profile for each passage reused sentence extractions. Each Astra review made its own request. The time comparison mixes warm and cold Brainlint runs. Measured costs use returned token usage and standard published rates, not a billing invoice. [Per-case input/output hashes and usage](metrics.json) · [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

## Passages and study design

Independent QA wrote the four Russian passages below from ideas in previously unscored sections, with original examples and editorial choices. They are neither translations nor evidence of a defect in the lectures. The research team used them only after QA locked the sources, intended author moves and reader-specific judgments. The English lectures are copyrighted by Caltech, Michael A. Gottlieb and Rudolf Pfeiffer. The Russian adaptations and native reviews remain private study materials and are not distributed with this report. The [source manifest](source-manifest.json) gives exact boundaries, hashes and provenance.

| Adaptation | Scored idea and boundary |
|---|---|
| Mirror | Construction of a shortest reflected route, Fig. 26–3, stopping before the virtual-image interpretation. [Vol. I §26–3](https://www.feynmanlectures.caltech.edu/I_26.html#Ch26-S3) |
| Carts | Equal masses sticking together as seen in two inertial frames, Fig. 10–4 through the half-speed result. [Vol. I §10–3](https://www.feynmanlectures.caltech.edu/I_10.html#Ch10-S3) |
| Bead | Low-speed viscous drag and the change of regime, ending before sliding friction. [Vol. I §12–2](https://www.feynmanlectures.caltech.edu/I_12.html#Ch12-S2) |
| Slit | Vertical spread of particle momentum in the single-slit argument following Fig. 38–2, before the grating example. [Vol. I §38–2](https://www.feynmanlectures.caltech.edu/I_38.html#Ch38-S2) |

These are four distinct sources, each reviewed for a novice and a physics graduate. The first arm ran the ordinary Brainlint CLI at 071faac3f576b50b2663680d0f8f15e764820124. Its production source matches release 0.1.0b1. The other arm asked standalone gpt-6-astra for the earliest actionable line, reason and minimal edit, with explicit abstention available. No reviewer rewrote an article. Astra saw the whole passage in one request. Brainlint's gpt-6-luna extractor saw prefixes, and the normal CLI finalized its diagnostics after reading. Each had the same source, reader description, vocabulary, declared prior and goal. [Frozen protocol and API settings](protocol.md)

The QA panel and profiles were frozen at 19:48:46 UTC, before either reviewer ran. The input aggregate SHA-256 is 38e9a9c94ff55560d907881d8237465c04eee159f027d9aa0c95d43059337331. The held QA key SHA-256 is 3820bacba55efb65a6063d7e77849a8c85b9f3b7f366c80792424cc4a70d04b9. The reconstructed QA authoring instruction was to select four new short sections, write independent Russian adaptations (including at least one intentionally clear passage), vary the novice and graduate priors, and freeze the intended teaching move, first difficulty or justified silence and essential content to preserve. QA used Codex (GPT-6 family, exact serving variant unavailable), 2026-12-04 UTC.

All 16 reviewer reports were available; the eight native Brainlint diagnostic lists replayed identically without a key. Neutral cards SHA-256 a74f6ab38eab97a287c4559298808ca64914db84cfad71692056d79c2e338366. QA locked the [scores](qa-scores.json) at 19:51:43 UTC, SHA-256 a535c5757e08924a4917e1189597a27aed06827b072e81caee65b5cd9bf4b792, before receiving the [arm key](arm-key.json). The [preregistered judgments](qa-key.json) remain unchanged. Native output hashes are public, while exact replays require the private source/config and recordings. A single evaluator, one generation per reviewer and four topics limit the result. Recognizable templated prose could reveal a reviewer despite masking. The finding directly supports investigating loss of conditions of applicability, particularly when both profiles see the same unsupported conclusion.
