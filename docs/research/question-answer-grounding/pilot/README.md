# Can the default model tell whether a reply answers a question?

The model recognized all eight actual answers on a new English/Russian panel. It also accepted two wrong English commands, one that reversed source and destination, and one that moved content when the reader had asked to copy it. The evidence checker rejected both, but accepted only two of the eight genuine answers. Neither approach meets the frozen criterion for an end-to-end opt-in trial.

## Results on 24 public prefixes

QA wrote and publicly released four new question settings, two per language, each with six alternative replies. There were eight answered and sixteen unresolved readings. The four missing replies count in the denominator. These matched continuations are correlated observations. The panel evaluates closing a proposed question on current source evidence, not discovering a question, the first useful editorial edit or the prevalence of errors in articles. All four command answers assume the local CLI specification printed earlier in the prefix.

| Decision and source | True answers closed, EN | Wrong closures, EN | True answers closed, RU | Wrong closures, RU |
|---|---:|---:|---:|---:|
| Model judgment | 4/4 | 2/8 | 4/4 | 0/8 |
| Literal verifier on model observations | 2/4 | 0/8 | 0/4 | 0/8 |
| Literal verifier on separately supplied observations | 3/4 | 0/8 | 0/4 | 0/8 |
| Separate annotator's direct reading | 4/4 | 0/8 | 4/4 | 0/8 |

The model emitted no uncertain classifications. Across languages it recognized 4/4 valid commands directly and accepted 2/8 incorrect or absent command candidates. The literal verifier accepted 1/4 valid commands and rejected all eight incorrect or absent ones. The supplied observations came from a second reading by the engineering Codex agent before seeing model outputs or QA's key. They are illustrative expert-style annotations, not human ground truth. QA released its sealed judgments after the predictions were locked and independently reproduced all four scores. [Independent verdict](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431389764) · [Released key](../public-pilot/key.json). [Released passages and permission](../public-pilot/README.md) · [Frozen protocol](protocol.md)

## What breaks

- **Command roles.** On J730 the model labeled the reply answered even though its own fields placed the source and destination in the opposite order. On J962 the direct decision accepted a move as a copy even as its fields named the two different verbs. Both false closures would leave the reader following the wrong instruction.
- **Source spans.** J673 contains the correct English command. Its argument values were extracted correctly but the candidate evidence cited the earlier usage explanation, which does not contain the literal argument names. With the extra introductory wording on J163 the verifier accepted the same operation.
- **Paraphrases and inflection.** The English expressions “final bow” and “last bow” fail exact scope equality on J151. The Russian wording uses different grammatical forms for the same screen and drying stage on J341 and J840. The verifier preserved the question even with the correct quantity in the source. Separately supplied observations also missed these three cases.
- **Documented aliases.** The Russian prefix explicitly maps the natural-language cell names to Latin CLI operands. Direct judgments used both correct commands. For J587 the model cited the prefix dictionary on the question side, while the verifier accepts only a literal anchor inside the question. J230 also has unsupported candidate-side quoting. The failure involves a genuine earlier source, its location, and the binding of both operands.

A narrower next hypothesis is to represent an explicitly documented alias or argument position as a separate evidence span in the earlier prefix, and validate its use at the current command. The two false closes also show why accepting the model's direct final answer without checking its supplied role assignments is unsafe. This panel provides no estimate of the effect of such a change. It gives no basis for changing shipped closure behavior or the golden/D9 baseline.

## Provenance, cost and reproduction

Inputs were public and explicitly permitted for this provider experiment before the first call. The QA publication is commit 1bca9c4, input digest `67bd9f3ec209f333487fad885f62bdfca891c2b9c7828d146c156dbc1f053768`. Commit 770da74 froze the model prompt, schema, spending guards and separate annotations. Only the current public prefix, question and candidate were sent. No private QA material, prior fixture, correctness label or held key was included.

24/24 attempted once, 24 completed and parsed. The Responses API used gpt-6-luna, reasoning effort none, and store false. Reported usage totals were 10,846 input tokens and 3,625 output tokens. At the project rates, charging all input at the full rate gives **USD 0.0028971** against the authorized USD 0.02. No request was retried or skipped. No production extractions were purchased. [PM authorization](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431320622)

Run `python docs/research/question-answer-grounding/pilot/run.py` with the project dependencies to recompute the two decisions from the recordings; default mode does not create a client. Locked output SHA-256 is `c93db439c5ff90fce475908e9fadf78559a2504c8cf9ef2e7c0088a437e41931`. The [request ledger](responses.jsonl) contains full automatic observation text, token counts and cost, while [manual.json](manual.json) contains the separately frozen engineering annotations. There is one stochastic run per input, and results on these fictional tasks do not measure ordinary CLI warnings on other prose.
