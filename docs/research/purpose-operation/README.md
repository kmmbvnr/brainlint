# Can an observed property justify a purpose?

Keep #168 open. The prospective relation removed one displayed QUD001 in twelve blind cases. On the actual README it preserved the warning at line 3, column 89. It therefore did not solve the reported false positive. The earlier #187 study supplied the extraction roles on its contrast cases; here ordinary extraction and the prospective judgments both came from live calls on the new QA passages.

**Same operation, different purposes.** In three English cases the instrument shows a magnified image of lettering on a seal. For K08 the promised outcome is reading tiny letters. The model recognized that magnification helps, but quoted a display as the entity in the purpose sentence. That sentence names the seal and contains no such display. The validator rejected the decision, and the ordinary warning at 3:1 remained. For K09 the promised outcome is dating the engraving. The model explained that magnification cannot establish when the engraving was made, and the warning remained. For K05 the writer merely promises to assess the lettering. All four selected strings occurred at the claimed source locations, so the positive decision removed the warning at 3:1. The model nevertheless assumed what kind of assessment was wanted. Exact strings can coexist with a weak inference.

**Separate README transfer.** The preceding purpose is helping a writer locate where a reader loses the thread. The next sentence explains that Brainlint reads sentence by sentence and tracks what has already been explained. The model called that operation insufficient and supplied `It (Brainlint)` as current-entity evidence. The parenthetical is absent from the original. The accepted result is therefore ungrounded, and the ordinary diagnostic remains. Even the unvalidated semantic decision would have preserved it. No published warning was suppressed on this known case. [Actual recorded prefix](../purpose-before-mechanism/readme-replay.json) · [Product issue](https://github.com/kmmbvnr/brainlint/issues/168)

## Reproduce

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.purpose_operation > /tmp/brainlint-196.json`, then `cmp /tmp/brainlint-196.json docs/research/purpose-operation/predictions.json`. Replay with the API key unset matched byte for byte. Across the blind inputs and separate README check, 37 paid requests used 34,406 input tokens (26,904 cached) and 4,173 output tokens. Estimated spend was $0.00310574 of $0.015. Reader-prior knowledge was specified in the inputs. No observations of actual readers or training on scored examples were used. [Protocol](protocol.md)

## Independent held-out scoring

| Measure | Ordinary | Proposed |
| --- | ---: | ---: |
| Justified line-3 warnings on insufficient outcomes | 2/4 | 2/4 |
| False line-3 warnings on genuinely supported outcomes | 1/4 | 1/4 |
| Displayed justified warnings retained | — | 2/2 |
| Available false warnings removed | — | 0/1 |
| Ordinary behavior preserved on ambiguous outcomes | — | 3/4 |

Both arms found the engraving-date and pixel-count mismatches at 3:1. Both missed the length and byte-size cases. On supported outcomes three were already quiet and K08 still drew a warning. The only changed first location was K05, from 3:1 to silence on an ambiguous assessment. Both arms also warned prematurely at 1:1 on K04 and K07. The suppression-only policy could not repair these early warnings or introduce a missing justified warning.

Raw decisions recognized all four genuinely supported and all four clearly insufficient outcomes, but abstained on 0/4 ambiguous ones. All twelve responses parsed. Six failed the source-span check, six were accepted, and zero explicitly abstained. Only K03 and K11 combined the correct accepted decision and the right measured entity (2/6). K06, K07 and K10 selected the holder rather than the thread on the spool (3/6 accepted wrong bindings). K05 named the seal but guessed the purpose. Against QA's exact canonical spans, the model matched the promised outcome in 11/12, the operation in 9/12 and the current entity in 5/12. Advice used the passage language in 11/12 raw responses and 5/6 accepted ones: the English K05 produced Spanish. [Independent adjudication](https://github.com/kmmbvnr/brainlint/issues/196#issuecomment-7417107632) · [Released key](gold.json)

**No-go for default suppression.** QUD001 asks the writer to give a reason for introducing a mechanism. A preceding purpose can motivate a method without proving that the method, by itself, delivers the final outcome. In the README, tracking the reader's accumulated understanding gives a reason for reading incrementally. It need not prove by itself that a particular sentence caused confusion. The model's raw demand for evidence that tracking actually detects the sentence sets a higher bar than the diagnostic's editorial question. Correcting the quoted pronoun would fix only the source-binding failure. It would still leave the semantic misjudgment and the original warning. Leave #168 open. These four paired contrasts and one separate transfer do not justify a production change.
