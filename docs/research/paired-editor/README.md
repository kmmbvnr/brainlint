# Did Brainlint help Astra edit a physics passage?

**Iterate.** Independent QA preferred Astra with Brainlint on 3 of 8 passage/profile pairs, preferred Astra alone on 2 and tied 3. Four pairs received actual warnings. Within those four, the report arm won 2, lost 1 and tied 1. Both report wins with warnings were for novices. The modest differences on four original Russian adaptations do not establish an overall editing advantage.

All 16 edits preserved the rhetorical question and demonstration, and QA found no material new physical error in any edit. All eight novice edits narrowed the original inference gap. Some left a step implicit. QA judged how a hypothetical reader might use each edit; no student or author evaluated the revisions. The texts each received two judgments for different readers, so the eight pairs represent four distinct passages.

| Passage and reader | Ordinary report | QA preference | Accuracy, first gap and editorial trade-off |
|---|---|---|---|
| Gas, graduate | Empty | With report | Both gave the pressure-force balance and the isothermal density relation. The control added a thin-layer calculation and two symbols the reader did not need. The preference cannot be attributed to any warning. |
| Gas, novice | Empty | Tie | Both explained why equal pressures cannot support the weight and why the lower sample contains more molecules on average. The question worked either before or after the equal-area hint. |
| Orbit, graduate | Empty | Control | Both used a valid local area approximation. The control explained why the velocity is perpendicular to the radius at the two extrema. Both retained the drawing. |
| Orbit, novice | Define orbit at line 1 | Control | Both preserved equal times and areas. The control identified the sector to compare and explicitly connected the longer arc to higher speed. The treatment spent its definition on orbit. The geometric step remained partly implicit in both. |
| Screw, graduate | Empty | Tie | Both used equal work, recovered the factor of 500 and doubled the force for the shorter handle. No unnecessary definition or remaining graduate gap. |
| Screw, novice | Define work at line 3 | With report | Both got both force ratios right. The treatment defined work in time to use it; the control gave the force result first. The treatment could still make equality of the input and output work more explicit. QA's preference was slight. |
| Waves, graduate | Missing bridge at line 2 | Tie | Both added four coherent pressure amplitudes and squared the result, keeping the 16-fold intensity local. One edit added an optional clarification about total power. QA judged neither to leave a graduate gap. |
| Waves, novice | Define phase and intensity at lines 2–3 | With report | Both preserved the microphone demonstration and numerical result. The treatment made equal received amplitudes explicit, though its far-field aside was heavy. The control left that assumption implicit and repeated the crest gloss. Neither warning specifically named the deciding assumption. |

Across the four novice pairs, the treatment won 2, lost 1 and tied 1. For graduates it won 1, lost 1 and tied 2. Two of the four empty-report pairs yielded different preferences despite supplying no actionable diagnostic. Independent model variation and the empty-report notice are both possible explanations. A winning treatment edit alone does not show the warning caused the improvement.

For a next iteration, test whether the advice identifies the first *reasoning step* an editor can improve. Here that meant relating area to arc length, placing equal work before the calculated force, or justifying equal received amplitudes. An instruction to define a word helped on the screw passage and diverted attention on the orbit passage. The study gives no basis for changing the default editor workflow.

## Evidence

The [protocol](protocol.md) identifies the official source sections, input hashes, release wheel, profiles and editor prompt. QA locked the [independent annotations](qa-preregistration.md) before any editing and the [blind scores](blind-scores.json) before unmasking. The score file SHA-256 was 77ffffa459f4b38abe7777be0d338bee483d482cfd665c78e8402ffdf6f2042d. Join its case IDs to the [treatment assignments](treatment-letter.json) to reproduce the preference counts. The masked panel SHA-256 was fa6f2cb29e2ccc2e35f0e3380fbbddd18475a6708938237d64d49a43c3513b46. Full edits remain private. The single independent evaluator used an editorial rubric. One generation per arm gives no estimate of run-to-run variation.

## Cost and latency

All 16 Astra responses completed. Usage at published standard rates gives $0.24261384 for 36 calls against the $1 cap. Brainlint made 20 Luna calls for 20 unique sentences. Reading each source for the second profile reused its extraction cache. Each cell below includes that profile's actual incremental cost and elapsed time.

| Passage | Reader | Control USD | With report USD | Control seconds | With report seconds |
|---|---|---:|---:|---:|---:|
| Gas | graduate | 0.01563 | 0.01435 | 5.7 | 5.7 |
| Gas | novice | 0.01431 | 0.01258 | 6.6 | 13.1 |
| Orbit | graduate | 0.02073 | 0.01480 | 10.3 | 6.7 |
| Orbit | novice | 0.01546 | 0.01067 | 8.4 | 11.1 |
| Screw | graduate | 0.01631 | 0.01453 | 6.4 | 13.2 |
| Screw | novice | 0.01454 | 0.01402 | 6.2 | 5.9 |
| Waves | graduate | 0.01452 | 0.01423 | 8.5 | 12.6 |
| Waves | novice | 0.01750 | 0.01844 | 8.9 | 9.1 |

Across the eight pairs, control editing cost $0.12900 and took 61.0 seconds. Treatment editing cost $0.11143 and took 45.1 seconds; the lint step added $0.00218 and 32.3 seconds. The metered token difference includes hidden reasoning: Astra used 2,192 output tokens in control and 1,779 in treatment. The shorter treatment completions account for the lower observed cost in this run. Editor latency is request-to-response; lint latency includes local processing. These timings combine warm and cold report generation. [Per-pair usage and hashes](metrics.json)
