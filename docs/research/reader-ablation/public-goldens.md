# Public golden stage of #265

The shipped replay found 26 of 71 hard reader–rule judgments. Inferring term familiarity removed two false positives without losing a hit. Inferring proposition familiarity added 28 false LOD002 warnings relative to the term-only arm. These fixtures give no basis for a default change.

| Arm | Hard hits / emitted | Hard hits / expected | Inclusive hits / emitted | Inclusive hits / expected |
| --- | ---: | ---: | ---: | ---: |
| A · shipped replay | 26/121 | 26/71 | 28/135 | 28/114 |
| B · inferred term familiarity | 26/119 | 26/71 | 28/133 | 28/114 |
| C · inferred proposition familiarity too | 26/147 | 26/71 | 29/166 | 29/114 |
| D · reader-specific model decision | 13/89 | 13/71 | 17/108 | 17/114 |
| E · require explicit warrant and evidence | 0/3 | 0/71 | 0/4 | 0/114 |
| F · add two disjoint examples | 0/15 | 0/71 | 1/21 | 1/114 |

The pinned public set contains 30 English and Russian documents, 144 sentences and three configured readers per document. All 432 reader positions aligned, including 373 in the hard subset. A hit requires the same rule, reader and position. Missing output stays in the denominator. The score file gives each rule's hits, false alarms, misses, precision and recall, including undefined precision when an arm emitted nothing. These are familiar regression fixtures with supplied extraction. The labels assess location and rule selection. They do not establish that a suggested edit would help a real reader. [Scores by rule](public-golden-scores.json) · [Public source hashes](public-golden-inventory.json) · [Frozen protocol](protocol.md)

## Where the decisions failed

The decision arms proposed 950 state updates. The validator accepted zero. Every subsequent request therefore carried an empty accepted state. E rejected 408/432 positions for an unanchored relation and F rejected 376/432. In 403 and 364 of those positions respectively, the model returned visible sentence text and a matching literal quote where the validator expected a sentence ID. E produced only two usable silence decisions and four warnings. F produced two usable silences and 21 warnings. The comparison measures the frozen interface's failures and leaves the effect of functioning state feedback open.

An independent offline control attached the known current sentence ID in the host. The remaining checks admitted 641 facts, 122 questions and 69 resolutions, and populated state in 840/1,026 successor requests. These updates still require semantic evaluation, including whether an answer resolves the right question. None of the saved decisions observed this corrected state. [Independent transport replay](https://github.com/kmmbvnr/brainlint/issues/265#issuecomment-7431462815)

## Requests and cost

The first balanced English/Russian block covered 21 reader positions in 78 requests for $0.0157899. Across all blocks, 1,522 successful requests returned usage worth $0.3099676 at the frozen rates. Four rejected requests returned no usage. Keeping their full $0.0052472 reservation gives a conservative $0.3152148 against the $1 public-stage limit. All calls used the public inputs and profiles pinned in the inventory. [First block](https://github.com/kmmbvnr/brainlint/issues/265#issuecomment-7431372328)

| Component | Successful requests | Usage cost |
| --- | ---: | ---: |
| Shared priors | 213 | $0.0103953 |
| D | 441 | $0.0737603 |
| E | 441 | $0.1054196 |
| F | 427 | $0.1203924 |

Block 7 resumed after a provider rejection. During recovery the SDK failed to deserialize cached structured responses. All nine unavailable prior batches are in that block. Changed prior inputs created additional decision request hashes, so billed requests exceed scored positions for D and E. The table includes recovery costs. The final F records contain three rejected positions and ten unavailable dependent positions. Four rejected hashes appear in the full ledger. Each arm retains exactly 432 scored positions. [Archived public outputs](public-golden-replies.json.gz)

## Offline verification

From the study branch, reconstruct the audited baseline with the submitted #268 adapter and rescore the saved public outputs. The score object matches the published JSON after excluding usage, which comes from the live ledger.

```sh
study=$(mktemp -d)
git archive efb0d31 src | tar -x -C "$study"
git diff 056edc2 0399bd5 -- src | patch -s -d "$study" -p1
PYTHONPATH="$study/src" uv run python docs/research/reader-ablation/public_score.py "$study/no-live-directory" "$study/scores.json"
jq -S 'del(.usage)' docs/research/reader-ablation/public-golden-scores.json > "$study/expected.json"
jq -S . "$study/scores.json" | diff "$study/expected.json" -
```
