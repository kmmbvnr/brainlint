QA wrote these original English and Russian controls on 2026-12-04 for #215 using Codex (GPT-6). They are released under CC0-1.0. The dispatch-priority cases test whether a later claim supplies the earlier premise. The worked-operation cases hold the task constant across two prefixes and specify the reader's prior knowledge. The target and vocabulary are for evaluation; withhold the task target from an extractor being scored for concept selection.

The dispatch folder contains CLI inputs and supplied replay fixtures for the six blind cases. Each first sentence requires the supplied relation. All second sentences introduce the same broad dispatch-priority concept and are supplied a prerequisite repeating their own explicit assertion. Only the source relation and its participants differ. These controls test interpretation of a supplied observation. They do not estimate how often a live extractor emits it.

```sh
d=qa/samples/independent-comprehension/dispatch
BRAINLINT_OFFLINE=1 brainlint check "$d/K1.txt" --lang en --backend replay --fixtures "$d/K1.json" --reader-summary --explain
```

Use English for K1, K3 and K6, and Russian for K2, K4 and K5.
