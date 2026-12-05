# Does a source-anchored state update improve the next edit?

The prospective test covered eight two-sentence readings in two language families. Each reader already saw the first sentence in the prefix. The intervention made the acquired state separately available at the target. The original #265 decision scores remain in their own report. [Frozen protocol](protocol.md)

**Keep the current default.** Independent QA locked all 16 masked readings before receiving the arm assignments. Acquired state improved one target edit (P6) and introduced one harmful cut (N7). Correct first advice across the entire reading fell from 3/8 to 2/8.

| Frozen QA measure | Empty state | Acquired state |
| --- | ---: | ---: |
| Correct target action or justified silence | 3/8 | 3/8 |
| Useful edit where the target required one | 1/6 | 2/6 |
| Justified silence where expected | 2/2 | 1/2 |
| Correct first decision over the entire reading | 3/8 | 2/8 |
| Harmful history edits | 1/8 | 1/8 |
| Harmful target edits | 0/8 | 1/8 |

Only 1/6 supported-to-changed contrasts was correct at both targets in each arm. Requiring correct first advice across both complete readings gave 1/6 with empty state and 0/6 with acquired state. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/331#issuecomment-7431541421)

Six of eight readings had the same substantive target outcome across arms. In both languages, the empty arm stayed silent on the supported history and on two of the three histories requiring an edit. The acquired arm stayed silent in the same four required-edit cases. In English it also asked to cut the correct instruction. A warning on both sides of a contrast does not establish correct discrimination. Literal quotes located the interventions, but the reason still needed independent checking. QA noted that the English imperative could itself supply a local rule on F9 and R2, making the strict missing-evidence judgment debatable. The Russian target explicitly signals a conclusion. This is a small matched panel with one model draw per distinct request.

The first step proposed seven facts, all accepted with a verbatim quote. The next request contained the accepted fact in 7/8 readings. The model proposed no update on F9 (staff packet versus visitor packet), so both target arms shared the same request and missed the scope problem. There were no proposed resolutions or rejected quotes at acquisition. The eight history decisions included one warning, on P6. Its suggested change transferred the morning rule to the evening report without evidence.

On A6 both arms advised the author to put the blue sheet on top, matching the preceding visitor-packet convention. On D4 neither arm flagged the Russian target's reversal of an explicitly stated order. On N7, where the task already agreed with the instruction, only the state arm asked the author to omit the sentence. On P6 both arms located the unsupported inference at the target; the empty arm asserted an evening rule and reversed the stated morning order in its explanation. The state arm identified the owner mismatch and proposed deleting the inference marker. Both still gave the earlier wrong edit.

The public-stage ledger records 23 successful requests, 14,270 input tokens, 2,726 output tokens, $0.002790 and 33.73 cumulative request seconds. The prospective cap was $0.04. The conservative ledger for #265 public work, including earlier reservations, now totals $0.3180048. No calls used the private #265 panel. [Actual state, advice and request hashes](traces.json) · [Raw public responses](replies.json)

## Offline replay

Use the exact source and request builder revisions below. The runner reconstructs both request hashes, validates source quotes and renders the two ordered decisions for every reading. Restoring original JSON field order from the ledger is necessary because the frozen builder serializes update objects inside a prompt string. The final archive preserves that order. Replay matched the live trace byte for byte (SHA256 b214170884996a73ca3079cc3bc7973f39d348a59112c0ba7720766750e30540).

```sh
study=$(mktemp -d)
git archive 409c484 docs/research/reader-ablation | tar -x -C "$study"
git show 412fa96:docs/research/reader-state-public-pilot/inputs.json > "$study/inputs.json"
PYTHONPATH="$study/docs/research/reader-ablation" uv run python docs/research/public-state-feedback/study.py "$study/inputs.json" "$study/replay.json"
shasum -a 256 "$study/replay.json"
```
