# When a missing premise changes what follows

In the recorded seven-sentence Feynman I §4-1 introduction, the second sentence announces why the author chose the conservation law as an example. Removing the proposed gloss of the field leaves both that purpose and the later statement of the invariant intelligible. In the gate control below, loss of power alone leaves two plausible bolt positions. A design rule for this gate resolves which follows. [Original selection, source locator and recording provenance](../../qa/reports/public-passages.md)

| Default reader, offline at `0081294` | Sentences | LOD002 observed | Expected |
| --- | ---: | ---: | ---: |
| Recorded introduction | 7 | 1 at 3:142 | 0 |
| Same introduction, drop only the field-gloss prerequisite | 7 | 0 | 0 |
| Gate loses power, conclusion gives bolt position | 2 | 1 at line 2 | 1 |
| Gate loses power, conclusion supplies its fallback mechanism | 2 | 0 | 0 |

The introduction's first record uses the field name. The second is a transition with no introductions. Its extraction marks the field gloss unstated and the law's classification stated. Mere earlier mention leaves the field below the rule's knowledge threshold. LOD002 accepts the first unstated prerequisite because its concept is unfamiliar and absent from the introduced set. Removing that single entry silences the warning while retaining the stated entry and the same text. [Rule predicate](../../src/brainlint/rules/decider.py)

For each proposed prerequisite, identify the target claim, the given facts, and the inference that fails without the premise. If the reader could accept the given facts while the target outcome plausibly differs, ask whether the proposed premise resolves that uncertainty. A label for the field supplies no such link here. Apply this criterion inside transitions too, since an author can draw a conclusion while changing topic. [Developer proposal #104](https://github.com/kmmbvnr/brainlint/issues/104)

## Offline reproduction

For the recorded rows, point `d` at the local #87 artifacts. Keep the restricted text and recordings local. Exit 1 indicates findings.

```sh
BRAINLINT_OFFLINE=1 brainlint check "$d/energy.md" --backend replay --fixtures "$d/energy-record.json" --explain
f=$(mktemp)
jq 'del(.extractions[1].extraction.prerequisites[0])' "$d/energy-record.json" > "$f"
BRAINLINT_OFFLINE=1 brainlint check "$d/energy.md" --backend replay --fixtures "$f" --explain
```

For the gate controls, start each variant with a fresh reader.

```sh
f=docs/research/gate-premise.json
for i in 1 2; do
  jq -r --argjson i "$i" '.extractions[0,$i].text' "$f" |
    BRAINLINT_OFFLINE=1 brainlint check - --backend replay --fixtures "$f" --explain
done
```

The gate text and synthetic annotations are original, generated together by Codex (GPT-6) on 2026-12-04, repository MIT license. Prompt: create a missing-inference control and a variant that supplies the missing premise. These two runs verify the rule under specified inputs. Only the unmodified introduction replays actual extractor output. One reader, zero new model calls, $0 spend.
