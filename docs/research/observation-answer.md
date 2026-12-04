# Does the definition answer the reader's question?

Both recordings of the Feynman I §4-4 passage open the same evidence question at sentence four. In the intact trace the extractor closes it on the thermometer observation at sentence five. Deleting that sentence moves the closure to the definition of heat. The reader learns what the term means but still lacks a way to detect the residual motion. [Source selection, original findings and recording limits](https://github.com/kmmbvnr/brainlint/issues/99)

| Offline pair at `0081294`, built-in target reader | Intact: open / QUD002 | Observation deleted: open / QUD002 |
| --- | ---: | ---: |
| Physics, recorded extract-v2 outputs | 0 / 0 | 0 / 0 |
| Physics, PM's manually annotated extraction | 0 / 0 | 1 / 1 |
| Hatch, independent synthetic annotations | 0 / 0 | 1 / 1 |

Each intact input has six sentences, each deletion five, so all meet the default five-sentence section minimum. The two physics pairs reuse the same passage. Only one of the two recorded variants matched the expected final question state. In the deleted recording the extra LOD002 at the definition concerns a different premise. REF001 and RED001 appear in both recorded variants. The annotated physics deletion puts QUD002 on the question at line 7. The hatch deletion puts it at line 4.

The extractor supplies a valid open ID in both closures. ID validation accepts it, the pipeline removes the question, and the post-pass sees no open question on which to emit QUD002. Changing the section threshold would leave the lost question closed. [ID validation](../../src/brainlint/canonical.py) · [Reader update](../../src/brainlint/pipeline.py) · [Section-end check](../../src/brainlint/rules/postpass.py)

Before closing an evidence question, identify an observable event or reading and the link from that observation to the condition in question. In the hatch pair the visible flag lets the operator distinguish the hidden latch states. The definition tells the operator what engagement means and gives no observation they can make in this setup. A definition can answer a meaning question, or even an evidence question if it supplies an observable test. [Developer proposal #107](https://github.com/kmmbvnr/brainlint/issues/107)

## Reproduction

For the local physics inputs, run both modes on each row. Keep the source and recordings local.

| Input | Recorded fixture | Manual fixture |
| --- | --- | --- |
| original.txt | live-original.json | fixture.json |
| removed-answer.txt | live-removed.json | fixture.json |

```sh
for mode in --reader-summary --explain; do
  BRAINLINT_OFFLINE=1 brainlint check "$input" --backend replay --fixtures "$fixture" "$mode"
done
```

For the redistributable hatch pair, replay all rows and then omit just the flag sentence. Exit 1 indicates findings.

```sh
f=docs/research/hatch-observation.json
for filter in '.extractions[].text' 'del(.extractions[4]) | .extractions[].text'; do
  for mode in --reader-summary --explain; do
    jq -r "$filter" "$f" | BRAINLINT_OFFLINE=1 brainlint check - --backend replay --fixtures "$f" "$mode"
  done
done
```

Hatch text and synthetic labels generated together by Codex (GPT-6), 2026-12-04, repository MIT license. Prompt: write a redistributable observation/definition pair about a hidden state with six sentences intact and five after deleting the observation. The hatch pair checks downstream behavior with specified labels. It supplies no new estimate of extractor accuracy. Zero new model calls and $0 spend.
