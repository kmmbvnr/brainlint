# Does the reader already have the answer at the first action?

In the English procedure the author asks how a reader can tell that a slide carrier has aligned with its window. The instruction asks the reader to copy a number once the carrier is aligned. The answer tells the reader to look for the two triangles on the carrier meeting tip to tip. The order test keeps every sentence and the novice prior identical across C06, C08 and C12. It moves only the answer: between question and action, before the question, or after the action. C07, C09 and C11 make the same three-way comparison with a Russian page template. The absent-answer controls omit only the criterion. The wrong-object and knowledgeable-reader controls test whether a warning depends on who can recognize which state.

The ordinary arm runs the shipped extraction, rules and reader history. The #162 arm uses its original prompt, schema and earlier-gap context. The revised arm distinguishes asking a question, describing a sign and performing an action. At an action it searches all prior sentences and the reader prior for a sign of the right object's state. At a later observation it can link the repair to an earlier action. Its deterministic checks validate source IDs and literal quotations. Whether those words actually answer the question remains a semantic judgment.

Research on procedural text uses step order to track changes in entity state. Here the outcome is whether a reader could recognize that state with the information already supplied when asked to act. The same wording at different positions lets us test that editorial judgment directly. [Nandy et al., 2024](https://aclanthology.org/2024.naacl-short.74/) · [Tandon et al., 2020](https://aclanthology.org/2020.emnlp-main.520/)

## Reproduce

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.answer_order > /tmp/brainlint-185.json`, then `cmp /tmp/brainlint-185.json docs/research/answer-order/predictions.json`. Each row preserves its original sentence span, ordinary events and displayed diagnostics, both model predictions and the revised validator's decision. The evaluator uses the recorded requests and never revises an earlier warning using later text. QA held its gold labels until after all three arms were frozen. [Protocol and source manifest](protocol.md)

## Worked order reversal

In C06 the question occupies [53,115), the carrier criterion [117,206), and the action [208,268). The revised extractor links the action to that earlier criterion. Leave this passage alone. In C08 the same criterion comes before the question. At the action the model cites the correct earlier sentence but omits the question ID. Validation turns the result into silence. The writer avoids a false warning, but the reader trace has lost the support link.

In C12 the instruction instead arrives at [117,177), while the carrier sign first appears at [179,268). Move the sign before the instruction so a novice can check alignment before copying the number. The revised arm records both the earlier gap and the later repair. Its explanation is in Spanish despite the English passage, an additional obstacle for the intended writer. In C03 the lid's triangles indicate that the lid is closed. They do not show whether the carrier aligns with its window. The revised arm quotes this real but unrelated sentence as support. Its missing question ID prevents the false link from reaching the output, but the reader still receives no warning at the unsupported action. The Russian wrong-object control C05 follows the same pattern.

All 132 arm-position outputs came from 78 distinct paid requests after reuse. Estimated spend was $0.00570262 of $0.03 for 49,512 input tokens (24,662 cached) and 5,942 output tokens. Three distinct revised responses contained invalid JSON and were treated as unavailable predictions at C04 s1/s2 and C06 s3. Each incurred its actual charge and none was retried. The source validator also rejected 14 non-abstaining revised outputs across positions, including repeated prefixes. Predictions and usage remain available for inspection.

Of all 44 revised positions, 18 returned a valid semantic abstention, 3 were technically unavailable, 14 returned a non-abstaining answer that failed validation, and 9 produced an accepted gap, support or repair. All 44 stay in the end-to-end denominator. Replaying with `OPENAI_API_KEY` unset and `BRAINLINT_OFFLINE=1` reproduced the three unavailable positions and the entire output byte for byte. The committed response ledger remained byte-identical. No new request or charge was incurred.

## Independent QA results

| Measure | Ordinary | #162 | Revised |
| --- | ---: | ---: | ---: |
| First blocked action at exact location | 2/6 | 5/6 | 4/6 |
| Language-appropriate, actionable observation requested | 0/6 | 5/6 | 2/6 |
| False gap at action when answer preceded question | 0/2 | 2/2 | 0/2 |
| False gap at action when answer followed question but preceded action | 1/2 | 0/2 | 0/2 |
| Correct earlier support with source anchor | 0/4 | 0/4 | 1/4 |
| Blocked action found despite wrong-object indicator | 0/2 | 1/2 | 0/2 |
| False gap for reader who already knows the observation | 1/2 | 2/2 | 0/2 |
| Correctly linked late repair | 0/2 | 2/2 | 2/2 |
| False dependency warnings on non-gap prefixes | 3/38 | 4/38 | 0/38 |

The revised arm cited the reader prior in both knowledgeable-reader cases. On the two wrong-object cases it accepted zero wrong links, while its raw predictions attempted to certify both wrong indicators. In both cases the validator withheld the false support and missed the blocked action. The #162 method also emitted false repairs in both between-answer controls and in the Russian distractor case. Ordinary output included four other diagnostics on the 38 non-gap prefixes; they are excluded from the dependency-warning count. [Per-case independent judgments](https://github.com/kmmbvnr/brainlint/issues/185#issuecomment-7416759400) · [Released key](gold.json)

**No-go for a default change.** The revision avoided early-answer false warnings and retained both late repairs, but lost one blocked action relative to #162 and supplied language-appropriate advice on only two of six. Silence on three of four early-answer controls also leaves little evidence that it can reliably locate the earlier support. Keep the existing default. These findings concern two fictional procedures paired with two languages, with repeated wording across twelve cases. This experiment did not evaluate real writers or tune another prompt on the scored set.
