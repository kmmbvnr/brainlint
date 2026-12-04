# Checking a conclusion against the measured outcome

The current default found two of three previously adjudicated first-gap locations on the owner articles. Its advice identified the missing measurement at zero of the three. These results come from replaying the actual local responses through the current reader. The documents and responses stay local.

| First affected sentence | What the recorded premise supports | Evidence the reader still needs |
| --- | --- | --- |
| AI discussion, 33:232 | Two stated premises describe the cited findings and repeat the conclusion. No gap is recorded. | Evidence that the same system combines the two behaviors in an argument. Separate outcome measures do not establish their conjunction. |
| Project generator, 48:155 | LOD002 asks whether generated code can undergo correction cycles. | A successful feature-level check against its requirement. Reaching startup and performing corrections leaves that outcome unknown. |
| Skill writing, 55:30 | LOD002 asks for the meaning of an evaluation set. | A criterion for deciding whether the output on each saved request is acceptable. Repeatable inputs alone supply no pass condition. |

The export replay already accepts a performed check as positive support when its annotation says the premise was stated. It also accepts a deliberately wrong stated annotation after startup alone. It preserves the gap and records a repair when a later claim exactly states the successful result. The current v3 target/given fields ground an unstated premise in source quotations. Those fields do not identify a measurement omitted by the extractor, or disprove an incorrectly asserted connection.

## Prefix study

Before implementation, the issue recorded an independent pump conclusion, the pressure measurement it would need, and the supplied-result control. In claim-only replays of both texts the default emits zero findings. That gives one missed first gap, zero adequate explanations at that gap and zero false alarms on one supplied-result control. The claim-only labels model absent extraction evidence. They do not predict live extraction behavior. [Frozen wording](https://github.com/kmmbvnr/brainlint/issues/137#issuecomment-7415738877)

The executable study gives a sequential reader hand-annotated population, outcome and success criterion. An explicit successful observation records a source span. A conclusion consults only observations read through its own line. A later matching observation records a repair linked to the original gap. Run both commands locally.

```sh
BRAINLINT_OFFLINE=1 python docs/research/replay_export_premise.py
BRAINLINT_OFFLINE=1 python docs/research/replay_measurement_support.py
```

| Input before conclusion | Export and pump results |
| --- | --- |
| Startup only | Both conclusions retain a gap. |
| Test performed without a reported outcome | Both retain a gap. |
| Explicit success across the claimed population | Both connect to the earlier result. |
| Explicit success for one unit | Both population-wide conclusions retain a gap. |
| Explicit success after the conclusion | Both retain the historical gap and link a repair at the next sentence. |

On these supplied annotations the prototype identified the first unsupported conclusion in 8/8 variants, retained the required measurement in all eight and raised 0/2 false alarms on fully supported conclusions. Both later repairs name the earlier span. The measurement descriptions were provided as input. These counts validate the state update only. The three owner failures remain open for production extraction.

## Proposed extraction experiment for a PM decision

Freeze unseen conclusions in English and Russian with adjudicated first locations, populations, outputs and pass criteria. Include near misses with a different measured outcome, a smaller population, a test without its result, a result after the conclusion, and ordinary prose making no empirical claim. Keep the author and held-out scorer independent. Request one structured candidate at each sentence using only the prefix: the conclusion and its span, the measurement required, each proposed supporting span, population, observed outcome and acceptance criterion. Permit abstention. Locate quoted spans in the actual prefix and have the scorer judge whether each claimed link supports the conclusion. Report location hits, adequate missing-measurement explanations, false alarms on supplied and non-empirical controls, and correctly linked later repairs separately.

The next decision is whether to authorize this schema experiment and a bounded recording budget on shareable controls. Measure its agreement before proposing a production threshold. The local prototype supplies no accuracy estimate for automatic extraction and makes no paid calls.
