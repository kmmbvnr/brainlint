# Which missing measurements can a sequential reader identify?

On a fictional ink test, the ordinary pipeline flags the right conclusion at line 5, characters 64–118. Its warning repeats that the mark remains legible after drying. The structured extractor tells the author what to add: check whether the same slips are still readable after drying, since the only recorded observation concerns wet slips. Both predictions refer to the same sentence and came from live calls.

The feeder example shows a limit. At line 5 the text claims that every card was delivered singly. The structured response cites that same assertion as proof. The camera count does not appear until line 7. A writer relying on that answer would see neither the earlier gap nor its repair. Full text, offsets and both systems’ answers appear in [the recorded predictions](predictions.json). In those records A is the ordinary pipeline and B the structured candidate.

## Inputs and replay

QA supplied 14 original fictional passages, seven in each language, and kept its key separate until both sets of predictions were frozen. The 34 sentence prefixes generated 68 actual model calls. Both arms used gpt-6-luna. Estimated total spend was $0.00470746 of $0.10, for 52,525 input tokens (36,906 cached) and 5,553 output tokens. Ordinary extraction uses the shipped context builder, canonicalization, reader state, rules and reports. The candidate receives the same prose prefix, explicit reader prior and its own previous gaps. Its schema allows one decision per sentence. That difference in prompt, context representation and output format means the comparison cannot attribute changes to a single field.

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.measurement_extraction > /tmp/brainlint-157-replay.json`, then `cmp /tmp/brainlint-157-replay.json docs/research/measurement-extraction/predictions.json`. This replays both arms from hash-keyed response text, recomputes the ordinary pipeline outputs and preserves each earlier judgment. Each ordinary gap in this run also produced a displayed LOD002 warning. The proposed arm has no shipped writer interface. [Frozen protocol and corpus provenance](protocol.md)

## Independent held-out scoring

| Measure | Ordinary | Structured |
| --- | ---: | ---: |
| First warning at the exact expected span | 5/8 | 2/8 |
| Expected span warned, including after an earlier false alarm | 5/8 | 4/8 |
| Adequate missing observation at target | 0/8 | 3/8 |
| False warnings on non-gap prefixes | 3/26 | 3/26 |
| Clear passages with any warning | 2/6 | 0/6 |
| Later repair correctly linked | 0/2 | 0/2 |
| Prefixes with fabricated measured values or quotations | 0/34 | 0/34 |

The structured arm falsely certified support or repair on four prefixes, the ordinary arm on one. Those judgments used actual words with insufficient evidential force. The structured arm also falsely linked a repair in E3. For the small jars in E2 it asked for measured weight but omitted the other jar sizes. Early alarms on method sentences explain why its exact first-warning score fell below its target-span score. QA scored the answers under aliases X (structured) and Y (ordinary) against the frozen key. [Per-case QA adjudication](https://github.com/kmmbvnr/brainlint/issues/157#issuecomment-7416171542)

Keep the ordinary pipeline. The paired measurements do not support replacing it with this extractor. Test a narrower explanation-only pass on already located claims, with explicit source checks that reject circular support. Freeze a fresh independent sample before considering deployment. This test cannot estimate the coverage of that proposed combination. The controls operationalize corroboration of a result claim, and some writers may reasonably present an outcome as a direct observation. No author articles or human-reader outcomes were scored.
