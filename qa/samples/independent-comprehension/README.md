QA wrote these original English and Russian controls on 2026-12-04 for #215 using Codex (GPT-6). They are released under CC0-1.0. The dispatch-priority cases test whether a later claim supplies the earlier premise. The worked-operation cases hold the task constant across two prefixes and specify the reader's prior knowledge. The target and vocabulary are for evaluation; withhold the task target from an extractor being scored for concept selection.

The dispatch folder contains CLI inputs and supplied replay fixtures for the six blind cases. Each first sentence requires the supplied relation. All second sentences introduce the same broad dispatch-priority concept and are supplied a prerequisite repeating their own explicit assertion. Only the source relation and its participants differ. These controls test interpretation of a supplied observation. They do not estimate how often a live extractor emits it.

```sh
d=qa/samples/independent-comprehension/dispatch
BRAINLINT_OFFLINE=1 brainlint check "$d/K1.txt" --lang en --backend replay --fixtures "$d/K1.json" --reader-summary --explain
```

Use English for K1, K3 and K6, and Russian for K2, K4 and K5.

The deferral folder holds supplied question-opening observations at the final sentence of a five-sentence section. D1–D4 were frozen blind. D5 is a separate public transfer control. Use the language in the filename and the corresponding JSON recording. D2 places two questions at one anchor. To check one question's eligibility for QUD002 independently, project that row to each question in turn. For example:

```sh
d=qa/samples/independent-comprehension/deferral
for index in 0 1; do
  jq --argjson i "$index" '.extractions[-1].extraction.questions_opened |= [.[$i]]' "$d/en-D2.json" > "/tmp/brainlint-en-D2-$index.json"
  BRAINLINT_OFFLINE=1 brainlint check "$d/en-D2.txt" --lang en --backend replay --fixtures "/tmp/brainlint-en-D2-$index.json"
done
```

Index 0 is the workshop question. Index 1 is the scanner question. Compare both projections with the original two-question outcome and its expanded history.

The provenance controls compare an earlier example, a later passing mention and an explicit premise for novice and experienced readers. The English and Russian winding examples have supplied extractions. For the published gear finding, use the actual recorded observations from #209:

```sh
d=docs/research/comprehension-audit
q=qa/samples/independent-comprehension/provenance
jq -jr '[.extractions[].text] | join("\n\n")' "$d/gear_ratio-incidental.json" > /tmp/brainlint-215-gear.txt
BRAINLINT_OFFLINE=1 brainlint check /tmp/brainlint-215-gear.txt --config "$q/gear.yaml" --backend replay --fixtures "$d/gear_ratio-incidental.json" --reader-summary --explain
BRAINLINT_OFFLINE=1 brainlint check "$q/ru-repeat.txt" --config "$q/ru.yaml" --backend replay --fixtures "$q/ru-repeat.json" --format json
```
