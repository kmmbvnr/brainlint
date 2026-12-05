# Public D9 full-document stage of #265

Across all 12 complete AI-written documents (1,056 sentence positions, 34 frozen marks, 32 labeled marks), the shipped deterministic baseline (Arm A) matched **1/32** exact rule-and-line marks (0/19 `LOD003`) while emitting 359 warnings. Adding inferred term familiarity (Arm B) or exact proposition familiarity (Arm C) kept exact hits at **1/32** and narrow source overlaps at **14/34**. Replacing the shared deterministic decider with a per-reader model decision using the reader's profile, goal, and visible prefix (Arm D) jumped exact rule-and-line matches to **13/32** (**13/19 `LOD003`**, 8 English and 5 Russian) and narrow overlaps to **18/34**, while cutting total warnings by **54.6%** (359 → 163). Requiring typed warrant/source JSON fields under the frozen validator (Arms E and F) collapsed to **0/32** because the validator rejected **873/1,056** (E) and **874/1,056** (F) positions for `unanchored relation`, reproducing the sentence-ID transport defect seen on the goldens.

**Conclusion for #265.** No arm is ready to change shipped defaults without fixing the typed-state transport contract and running blinded human/QA adjudication on fresh held-out passages. Among the six ablations, **per-reader model decision (Arm D)** is the only component that produced a large measurable gain on the full-document D9 author task (+12 exact `LOD003` hits across both languages at less than half the warning volume), whereas profile-prior inference alone on deterministic rules (B/C) produced negligible change because 558/605 term encounters and 51/51 proposition encounters remained unavailable or unresolved. This completes the public golden + D9 evaluation of #265 and unblocks downstream studies #271 and #314. [Frozen protocol](protocol.md) · [Public goldens](public-goldens.md) · [Baseline](baseline.md) · [Scores JSON](public-d9-scores.json) · [Archived replies](public-d9-replies.json.gz)

## Full-document D9 results (12 documents, 1,056 positions)

All six arms were evaluated over the exact 1,056 sentence positions pinned in [public-d9-inventory.json](public-d9-inventory.json) (source revision `4bc5ee7`, frozen policy files byte-identical to `325bf47`). Arms A–C ran on the aligned `#261` baseline (`efb0d31` + `#268` adapter `056edc2..0399bd5`) with the ten historical enabled rules; Arm A reproduced all **359/359** `#261` warnings. Arms D–F ran `gpt-6-luna` (`reasoning.effort: none`, `store: false`) with all failed, rejected, and unavailable positions retained in the denominator.

| Arm | Positions | Warnings | Exact rule+line (/32) | Narrow overlap (/34) | Quiet docs | D9 spend (USD) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · shipped CLI (`efb0d31`) | 1,056 | 359 | 1/32 | 14/34 | 0/12 | $0.0000 |
| B · inferred term familiarity | 1,056 | 349 | 1/32 | 14/34 | 0/12 | $0.0639 (shared priors) |
| C · inferred proposition familiarity | 1,056 | 355 | 1/32 | 14/34 | 0/12 | (shared priors) |
| D · per-reader model decision | 1,056 | 163 | **13/32** (8 EN, 5 RU) | **18/34** | 0/12 | $2.4098 |
| E · typed warrant and source | 1,056 | 21 | 0/32 | 0/34 | 7/12 | $2.3344 |
| F · E + two disjoint examples | 1,056 | 9 | 0/32 | 0/34 | 7/12 | $2.0702 |

### Per-document breakdown

| Document | Marks | A warn | B warn | C warn | D warn (exact / overlap) | E warn | F warn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `airlint-reviewer-en-astra` | 3 | 44 | 44 | 44 | 20 (3 / 2) | 0 | 2 |
| `airlint-reviewer-en-luna` | 5 | 43 | 43 | 44 | 22 (2 / 3) | 3 | 0 |
| `airlint-reviewer-en-terra` | 3 | 43 | 40 | 40 | 15 (1 / 1) | 0 | 1 |
| `airlint-reviewer-ru-luna` | 5 | 39 | 36 | 36 | 14 (2 / 3) | 0 | 0 |
| `brainlint-reviewer-en-terra` | 2 | 30 | 30 | 30 | 20 (1 / 2) | 8 | 0 |
| `brainlint-reviewer-ru-astra` | 1 | 37 | 36 | 36 | 5 (1 / 1) | 2 | 1 |
| `brainlint-reviewer-ru-luna` | 5 | 44 | 41 | 41 | 29 (1 / 1) | 0 | 3 |
| `brainlint-reviewer-ru-terra` | 3 | 36 | 36 | 36 | 17 (1 / 2) | 7 | 2 |
| `tutorial-db-index-en-luna` | 2 | 13 | 13 | 17 | 2 (0 / 0) | 1 | 0 |
| `tutorial-event-loop-en-terra` | 1 | 11 | 11 | 11 | 7 (1 / 1) | 0 | 0 |
| `tutorial-git-rebase-ru-astra` | 1 | 5 | 5 | 6 | 2 (0 / 1) | 0 | 0 |
| `tutorial-tls-handshake-ru-luna` | 3 | 14 | 14 | 14 | 10 (0 / 1) | 0 | 0 |

## Failure modes and transport limits

- **Priors (Arms B and C)**: Across 605 term encounters in B and C, the prior classifier returned `known` on 15, `recognized` on 5, `unfamiliar` on 27, `unresolved` on 272, and `unavailable` on 286. Across 51 proposition encounters in C, all 51 were `unresolved` (30) or `unavailable` (21). As a result, B and C barely moved the deterministic baseline (349 and 355 warnings vs 359; exact hits unchanged at 1/32).
- **Per-reader decisions (Arm D)**: Emitted 163 usable warnings and 802 usable silences across 1,056 positions, with 40 `unavailable`, 6 `unanchored advice`, 2 provider `request rejected`, and 43 downstream `dependent on rejected request` positions. All 13 exact rule-and-line matches were `LOD003` (13/19 missing-definition marks recovered, compared to 0/19 in A/B/C). Arm D also proposed 857 state updates, which were rejected by the frozen validator for the same sentence-ID schema mismatch observed on the goldens.
- **Typed warrants and examples (Arms E and F)**: Replicated the golden transport failure at full scale: **873/1,056** positions in E and **874/1,056** in F failed validation with `unanchored relation` (the model copied literal sentence text instead of sentence ID `sN`). E yielded only 21 usable warnings and 30 usable silences; F yielded 9 usable warnings and 11 usable silences. Two `BadRequestError` rejections occurred in each of D, E, and F (causing 43, 75, and 132 dependent blocked positions respectively).

## Spend, calls, and latency

The owner authorized expanding the D9 stage ceiling to USD 8.50 (aggregate USD 10.00) in [#265](https://github.com/kmmbvnr/brainlint/issues/265#issuecomment-7433179921). Actual cumulative ledger spend across **both** the public golden stage (including `#335` companion) and the full 12-document public D9 stage was **USD 7.196275** (D9 stage alone: **USD 6.878271**).

| Stage / Component | Status | Calls | Usage USD | Total call seconds |
| --- | --- | ---: | ---: | ---: |
| `d9` / `d9-priors` | complete | 963 | $0.063929 | 901.1 s |
| `d9` / `d9-D` | complete / error | 1,011 / 2 | $2.382834 / $0.026953 | 1,649.9 s / 4.2 s |
| `d9` / `d9-E` | complete / error | 979 / 2 | $2.324668 / $0.009727 | 2,172.1 s / 7.6 s |
| `d9` / `d9-F` | complete / error | 922 / 2 | $2.046878 / $0.023281 | 2,145.6 s / 6.2 s |
| `golden` (incl. `#335`) | complete / error | 1,545 / 4 | $0.312757 / $0.005247 | 2,720.2 s / 12.3 s |
| **Total** | | **5,430** | **$7.196275** | |

## Offline verification

Reproduce [public-d9-scores.json](public-d9-scores.json) offline from the repository root (excluding the live `usage` array from `requests.db`):

```sh
study=$(mktemp -d)
git archive efb0d31 src | tar -x -C "$study"
git diff 056edc2 0399bd5 -- src | patch -s -d "$study" -p1
PYTHONPATH="$study/src" .venv/bin/python docs/research/reader-ablation/public_d9_score.py --output "$study/scores.json"
jq -S 'del(.usage)' docs/research/reader-ablation/public-d9-scores.json > "$study/expected.json"
jq -S . "$study/scores.json" | diff "$study/expected.json" -
```
