# Can a long article reuse its extraction after an early edit?

An English Airlint review and a Russian Brainlint review replayed from their original response cache in full: 138 and 160 hits respectively. Doubling a space at an early sentence preserved every hit and every displayed message. Rephrasing the same sentence without changing its meaning stopped the English run after two hits and the Russian run after three. Neither edited full-document run returned a first suggestion, even though a separate run on each unchanged prefix could still display one.

**Keep the production claim history for now.** Limiting the prompt to four earlier claims reduced its byte size, but both bounded policies lost required evidence on independent controls. They also create different request keys. The measured cache contained no downstream responses for those alternate prompts. The study gives no measured improvement in author advice or API latency from switching policies.

## Documents and actual offline runs

We used two intact public D9 articles at runtime `98557d8`, their original profiles, and the normal OpenAI backend with offline mode enforced. Every successful raw response matched the public #261 recording at the same sentence. Of the 12 recorded D9 articles only the 160-sentence Russian review fell in the requested 150–300 range. The 138-sentence English review provides a second language and a near-length comparison. The other documents ranged from 14 to 121 sentences. The longest tested article was 160 sentences. [Public recordings and evaluation](../../../qa/reports/d9-evaluation/README.md)

| Run on real Markdown | EN Airlint, 138 sentences | RU Brainlint, 160 sentences |
| --- | --- | --- |
| Original, then an identical copy at a new path | 138 hits in each run | 160 hits in each run |
| Add one ordinary space inside the edited phrase | 138 hits, complete report | 160 hits, complete report |
| Meaning-preserving wording change | 2 hits, miss at s3, no complete text | 3 hits, miss at s4, no complete text |
| Change the premise at the same position | 2 hits, miss at s3, no complete text | 3 hits, miss at s4, no complete text |
| Run only the unchanged prefix before the edit | 2 hits, line 5 QUD001 visible | 3 hits, line 5 MIS001 visible |

Both edits occur on line 7. The English edits replace “by default” with “as its default” or “only in tests”. The Russian edits replace “Проект поддерживает” with “Проект позволяет использовать” or “Проект больше не поддерживает”. The changed-premise variants are test mutations. The splitter collapses the extra space. The paraphrases change the current sentence in the model request. For both wording variants we verified every resolved key before the edit against the original and found the projected first changed key among the keys the real backend actually tried.

The 138 EN hits required 762 filesystem lookups and the 160 RU hits required 1,027, including unsuccessful version and question-history alternatives. All successful entries were v3 or v3 repair. The English run used 93 ordinary and 45 repair entries. The Russian run used 24 and 136. A local response-cache hit supplies the whole response. The historical provider's cached-input-token count is a different quantity.

**First useful advice.** The original and whitespace runs reproduced the same ordered rules, lines and messages. The English first suggestion (QUD001 at line 5) asks for a purpose already given. The historical first helpful suggestion about CMUdict pronunciation and optional Kokoro timing still appears at line 64, now twelfth in the report, anchored at s31. Its evidence includes the current directory entry. The Russian first suggestion (MIS001 at line 5) asks the author to distinguish extraction from reader-specific judgment. It is anchored at s3 and the misconception is in the reader's watch list. Both bounded projections retain the current sentence and watch list. Having those fields available is insufficient to claim either alternate model response or edit would be preserved. For the two wording edits the ordinary full-document reports contain zero complete texts. The separate prefix run recovers the Russian first helpful suggestion and the English unnecessary one. [Existing editorial judgments](../../../qa/reports/d9-replay/first-and-keeps.csv)

## Which keys could match downstream?

The table counts **positions strictly after the edited sentence** where a projected request key equaled the unedited key under the *same* policy. Denominators are 135 English and 156 Russian positions. These are conditional comparisons beyond the actual first miss.

| Frozen context policy | EN paraphrase | RU paraphrase | EN changed premise | RU changed premise |
| --- | ---: | ---: | ---: | ---: |
| All earlier claims, production | 132 | 153 | 0 | 0 |
| Latest claim from each of up to four recent sections | 132 | 153 | 132 | 153 |
| Up to four claims ranked by shared words | 132 | 153 | 122 | 138 |

For the paraphrase projection we preserved the historical canonical observations, changing the current sentence and its three subsequent appearances in recent text. Production keys then match again at s7 EN and s8 RU. We probed the actual cache for each projected key and found responses at all 132 and 153 matching downstream positions. The real edited CLI never reached them. For the changed premise we replaced the corresponding canonical claim and kept every other historical observation fixed. That claim persists in every later production prompt, giving zero downstream disk matches. A real re-extraction could also change concept IDs, open questions, repair premises or later claims. Those changes and diagnostic drift remain unmeasured.

The two bounded policies include source sentence IDs in the altered claim block. The study index resolves each ID to its original half-open Unicode character span. These IDs are local to the document version. A changed premise can drop out of selection and then reappear. In the word-ranked projection the last changed key was s91 EN and s134 RU. Although many variant keys equal their *own* unedited counterpart, zero projected downstream variant keys were available on disk in either document. Changing the prompt policy itself would initially require new responses. Every policy preserved all its own keys before the edited position.

## Tokens and time

The original provider counted 497,105 input tokens for EN (150,612 cached by the provider) and 705,431 for RU (217,216 cached). Median input per sentence was 3,706 and 4,478 respectively. We measured the exact UTF-8 byte length of the system and user message contents for each successful request. Schema and transport overhead are excluded from the byte column. We estimated alternate provider input tokens by fitting a separate linear model per document on alternating original requests. Mean absolute error on the other original requests was 32 tokens EN and 22 RU. That check does not validate the estimate on an unseen prompt policy.

| Document and unedited policy | Exact message bytes across document | Estimated input tokens |
| --- | ---: | ---: |
| EN, all claims | 2,047,191 | 497,121 |
| EN, section representatives | 1,316,519 | 337,409 |
| EN, word-ranked | 1,313,359 | 336,718 |
| RU, all claims | 3,977,006 | 705,607 |
| RU, section representatives | 2,253,196 | 411,151 |
| RU, word-ranked | 2,229,618 | 407,123 |

One host-side instrumented full CLI replay took 99 ms EN and 130 ms RU. Warm copies took 100 and 136 ms. For one unedited pass, constructing projected messages, hashing them and probing disk took approximately 13/19 ms (EN/RU) for all claims, 26/36 ms for section selection and 25/35 ms for word ranking. The research harness computes both bounded selections together; these figures should not be used as isolated selector benchmarks. The original response entries record usage and creation time. The recording ledger has no request start/end timing. Historical per-request API latency is unavailable, and no new API latency was measured.

## Source retention on the independent controls

QA froze ten short EN/RU readings covering distant evidence, wrong owner or occasion, topic change, an alias needing two supporting lines and an opaque ID permutation. The section policy retained the last claim from each of the four most recently represented sections. The retrieval policy ranked prior claims by the Jaccard overlap of case-folded Unicode word types with the current query, breaking ties by recency. It selected up to four positive-overlap claims. Both policies were fixed before scoring. Selected IDs and ranks were returned with exact spans. [Independent verdict](https://github.com/kmmbvnr/brainlint/issues/279#issuecomment-7431468319)

| Policy | All evidence present on answerable readings | Individual required spans present |
| --- | ---: | ---: |
| All earlier claims | 6/6 | 8/8 |
| Section representatives | 0/6 | 2/8 |
| Word-ranked | 4/6 | 6/8 |

The alias questions needed lines 1 and 9 together. Word ranking kept line 1 and lost the alias on line 9. Section selection kept line 9 and lost the original fact. In the Russian direct queries the highest-ranked claim described the wrong season; the correct claim ranked second. Permuting opaque IDs preserved selected line ranks. Every policy returned some context for all four unsupported readings. No answer was generated from those passages, so a returned distractor is evidence of exposure only. The short controls test source retention, while the long articles measure real cache behavior.

## Reproduce offline

The results file contains document fingerprints, per-sentence cache keys, versions, source spans, provider usage, measured timings, first edits, ordered messages and projected key digests. The restore script builds an isolated cache from the public recording and the verified key index. The portable run must reproduce every result except elapsed times. QA approved publication of its CC0 inputs, judgments and frozen selections. The SHA-256 of the selections returned before scoring is `c35d752b79429c395cb3f499dec3055fe65d73a978dac5d44a5e0f36d8120da5`.

```sh
export PYTHONPATH="$PWD/src" BRAINLINT_OFFLINE=1
study=docs/research/long-document-cache
scratch=$(mktemp -d)
mkdir "$scratch/bundle"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/bundle"
.venv/bin/python "$study/restore.py" "$scratch/bundle" "$scratch/cache"
BRAINLINT_CACHE="$scratch/cache" .venv/bin/python "$study/audit.py" "$scratch/bundle" "$scratch/results.json"
.venv/bin/python "$study/select_claims.py" "$study/qa-inputs.json" "$scratch/selections.json"
cmp "$study/selections.json" "$scratch/selections.json"
```
