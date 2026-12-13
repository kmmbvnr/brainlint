# #441 Do warnings predict independent reader ratings?

[Source credits](ATTRIBUTION.md) · [Protocol](protocol.md) ·
[Raw aggregate output](results.txt) · [Predictions](flags.jsonl)

## Decision for #422

The shipped warnings have a negative association with perceived
understanding. They did not establish a reliable improvement over
text features on held-out pairs. This pilot cannot select an engine.
Keep the human outcomes as an external check. A first stumble and the
benefit of changing a passage need separate evidence.

The primary base model has held-out mean squared error 1.38025 on a
1–5 scale. Adding the fraction of runs with a final LOD002 or LOD003
alert reduces it to 1.35845. Seven pairs improve, three worsen.
The adjusted slope is −0.478 rating points from zero to three alerts
across three runs, counting at most one per sentence per run.
The slope describes the pooled sample. Intervals below concern prediction
gain, not that slope. Each includes zero.

| System | Sentences flagged at least once | Understanding gain (95% interval) | Ease gain | Quiz error gain |
|---|---|---|---|---|
| Shipped CLI | 88/171 | 0.02180 (−0.07950 to 0.11105) | −0.01524 | 0.00021 |
| Direct Luna | 71/171 | 0.01483 (−0.04967 to 0.08651) | −0.00130 | −0.00072 |
| Direct Astra | 94/171 | 0.01917 (−0.04102 to 0.06775) | −0.00683 | 0.00011 |

Positive gains reduce squared loss. Base loss is 1.49834 for ease
and 0.09828 for quiz error. Accounting for reported topic familiarity
and experience with academic articles leaves CLI understanding gain
at 0.02151 (−0.07290 to 0.10739). Under a single-evidence-line
restriction its quiz gain changes sign to −0.00100. On concordant
response indices it is 0.00055. There were only 25 errors.

## Data and limits

The [release](https://github.com/SDS-NLP/PLABA-EVAL/tree/153082e7d58b833d5e2f481b92fdcf9248c60d11)
has 39 pairs, 609 sentences, 1,826 linked ratings and one unlinked
annotation. Both variants of every pair matched the same PLABA article
after normalizing to lowercase ASCII letters and digits and checking
contiguous passage inclusion. OSF data.json SHA-256 was
`8f05c15b02bfe52e1c20ee6422fa7e65265ad285edc4c38f8bc3412053beea9b`.
We restricted processing to ten pairs with explicit CC BY metadata
for the underlying article in Europe PMC. This selects for licensing
and may change subject matter. No conclusion about the other 29 pairs.

- 76 original and 95 simplified English biomedical sentences. Three
  ratings each, 372 released with raw indices and 141 from exact matches.
  Ratings 1 through 5 have counts 29, 66, 101, 120, 197 for understanding
  and 37, 78, 96, 124, 178 for ease. We assume higher means better.
  The release README does not specify endpoint wording.
- 59 distinct workers across 60 reader-document records. One appears
  twice. Hold out both variants together and remove test workers from
  training. Resample workers and pairs jointly as described in the
  protocol. Intervals condition on fitted predictions. Ten pairs
  provide little information about variation between domains.
- The published item alignment in the full sample disagrees with the
  response-level index on 216/935 included responses. In this subset
  three of 240 lack mapped evidence. Among 237 linked responses 192
  have one sentence, 42 have two and three have four. The item mapping
  reproduces the original-to-adapted alignment. The 180 concordant
  responses include 21 errors and the 192 single links include 17.
  A mechanically valid mapping may still miss what a reader used.
- The CLI split two rows of text_38 into two parts each. All parts
  stayed within source lines. Count any alert on the source line once.
  The direct systems see the entire document. The CLI reads incrementally
  then verifies. The same lay reader and goal apply throughout.
  No participant profiles are used in prediction. Two Luna outputs
  and one Astra output failed parsing and contribute zero alerts as
  specified. No replacements. All 180 jobs cost an estimated upper
  $2.331002 across 1,328 requests under the $9 ceiling.

[The #430 review](../literature.md#e7-audience-adaptation-and-llm-simulated-readers)
warns that simulated novices may be more coherent than real readers.
This comparison keeps full-context self-reports separate from open-book
performance. It does not locate the first difficulty, validate a cause
or repair, or test Russian instructional prose.

## Offline analysis

Only public passages and a generic reader entered prediction requests.
[API data controls](https://platform.openai.com/docs/guides/your-data)
allow abuse monitoring retention. The live process never loads ratings,
participant identifiers, feedback, questions or answers. The archive
contains source document identifiers and warning flags, no participant
rows or generated text. Keep downloaded CSVs local in ignored raw/.

From this directory with the repository environment and GitHub CLI,
run the explicit download once. All subsequent scoring is offline.

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python fetch441.py
python predict441.py
python analyze441.py > raw/rebuilt.txt
diff -u results.txt raw/rebuilt.txt
python -m pytest -q test_plaba.py
```

For each endpoint results.txt lists response count, distinct workers,
base loss, gain, lower and upper bounds, slope, pair wins and losses.
The linear probability loss uses unbounded predictions. No thresholds
were chosen from these data.
