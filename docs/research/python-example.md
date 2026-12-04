# What the Python tutorial replay loses

Offline replay at `0081294` reproduced all three disputed warnings across seven prose sentences in Python 3.13 tutorial §4.1. Appending the dangling reference produced the same three plus REF001 across eight sentences. The same recording supplies the shared prefix, so this is one observed example. Spend was $0. The original audit documents the PSF-licensed source, selection, hashes and extraction settings. [Audit](../../qa/reports/public-passages.md)

| Signal | Surviving evidence | Regression expectation |
| --- | --- | --- |
| RED001, 3:65 | The prose cue survives. Its extraction says filler, with no introduction or new claim. The fenced transcript contributes zero sentence records. | Keep the cue when it introduces the adjacent example. Preserve the warning for a genuine restatement. |
| QUD001, 21:1 | The next record introduces the optional branches as a mechanism. The previous role is filler, no question closes and the heading supplies no matching question. The demonstrated branches never entered reader state. | Allow an explanation tied to the demonstrated branches. Merely placing unrelated code before a mechanism should give no exemption. |
| LOD001, 21:70 | Three introduced IDs represent the keyword, its expansion and indentation. A fourth ID from the preceding sentence represents the branch and uses the keyword's surface. Load is 4 against ceiling 3. The rendered evidence has only three distinct surfaces. | Count explicit local equivalence and repeated reference to the same keyword once here. Keep separate concepts when the reader must learn independent meanings. |

Masking preserves source positions, the heading and surrounding prose. A structural fence marker can identify where to look. Recognizing which operation the transcript demonstrates requires additional evidence. Inspect that link before suppressing QUD001. Resolve local identity before counting load. [Splitter](../../src/brainlint/splitter.py) · [Rule predicates](../../src/brainlint/rules/decider.py) · [Loaded references](../../src/brainlint/terms.py) · [Developer proposal #102](https://github.com/kmmbvnr/brainlint/issues/102)

## Reproduction

With the original QA inputs and recordings, run the following in their directory for both `python` and `python-broken`. The added reference produces REF001 at 25:1 only in the second input.

```sh
sample=python
BRAINLINT_OFFLINE=1 brainlint check "$sample.md" --backend replay --fixtures "$sample-record.json" --explain
```

From the repository root, replay the two independent rule controls. Both matched expectation across three sentences: RED001 at line 2 for repeating the same claim and LOD001 at line 3 for four distinct concepts. Exit status 1 means findings.

```sh
f=docs/research/python-example-controls.json
jq -r '.extractions[].text' "$f" | BRAINLINT_OFFLINE=1 brainlint check - --backend replay --fixtures "$f" --explain
```

Control provenance: original English text and manual-style extraction labels generated together by Codex (GPT-6), 2026-12-04, under the repository MIT license. Prompt: write a genuine filler and an overloaded definition as offline controls for #92. These labels test the rule path. Extractor accuracy on unseen text remains unmeasured.
