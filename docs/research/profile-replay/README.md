# When can two reader profiles share an extraction?

The informed Python reader in #334 had level 3 for `thread`. The recorded sentence used `new:thread`, for which that reader had level 0. We recovered the original request: its registered vocabulary was empty. Adding the informed overlay changed the first extraction request. Replaying the old fixture anyway bypassed the cache check and kept its old IDs.

**Use one shared extraction vocabulary when testing a change in mastery.** Ten independent English and Russian mock observations reached the expected ID and incoming level under matching requests. A separate same-request experiment found a genuine ambiguity in binding a new local meaning to an existing alias. The tested alternative fixed two wrong merges and lost two legitimate alias recoveries. Keep the current runtime behavior and qualify the historical profile comparison. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/338#issuecomment-7431632518)

## Reconstructing the two original requests

At runtime `3c58ae0` the normal backend, in offline mode, found all 26 Python and 52 TLS responses in the original D9 cache using the original source, language, configs and model options. All 78 raw response bodies exactly matched the public recordings. The audit captured the keys as production computed them and the vocabulary and watch-list blocks associated with each lookup. At the target, both documents hit an archived v3 repair request. The changed-profile requests missed from sentence 1. Thus no ordinary extraction or first suggestion is available for those changed full-document requests.

| Source | First successful historical request | Successful target request | Recorded binding and incoming level |
| --- | --- | --- | --- |
| Python event loop, s22, line 62 | `24095f90…`, no registered vocabulary | `7344265a…`, no registered vocabulary | `new:task` 0, `new:event_loop` 1, `new:thread` 0 |
| TLS certificate checklist, s23, line 45 | `b22992b3…`, no registered vocabulary | `90ce15d2…`, no registered vocabulary | `new:certificate` 2, `new:certificate_authority` 1 |

The target requests already knew local names from preceding text through the separate new-concepts section. The registered vocabulary, initialized from configuration, was empty. Full hashes and request evidence are in [the historical trace](historical.json).

We tried five configurations per document under both the ordinary backend and explicit replay.

| Configuration | What the test isolates | Observed result |
| --- | --- | --- |
| Original D9 config | Historical request and canonical fixture | Complete cache hits. Ordinary and fixture runs agreed on first advice, target IDs and levels. |
| Original config plus only the informed YAML overlay | Whether adding numbers alone keeps an empty vocabulary | Overlay IDs become vocabulary entries with default labels. The first request changes and misses. |
| Shared informed dictionary, all its IDs at level 0 | New registration with original watch list | Different first key from stock. No matching response. |
| Same shared dictionary and watch list, levels raised to 3 | Only mastery values differ from the preceding row | Identical first request keys in both languages. Neither historical article had responses under these new requests. |
| Published informed config | Reproduce #334, including its changed dictionary and removed misconceptions | The ordinary lookup misses. Explicit replay accepts the old canonical fixture, leaving the new configured priors disconnected from its IDs. |

**Python.** At line 62 the forced informed replay has `thread=3` and `new:thread=0` simultaneously. Both raw prerequisites were marked stated. QUD001 was the sole candidate. Both historical and forced runs first warn at line 5 and first warn within the passage at line 62, asking for motivation before the explanation of blocking. Matching advice cannot establish that the informed reader's thread knowledge was considered.

**TLS.** At line 45 the old observation calls the chain of signatures `new:certificate`. Its level 2 and the authority's level 1 came from earlier text. The informed config's separate bare IDs stayed at 3. The raw response included an unstated prerequisite about signatures leading to a trusted authority. No prerequisite survived into the decider at that sentence. Neither config declared an independent chain-validation prior. There were zero target candidates. Both readings first displayed LOD001 on line 3 and QUD001 on line 48 within the selected passage. For exact cache lookup we used the recorded Russian extraction language. The #334 fixture command defaults to English diagnostic prose for that source. The rule IDs, locations and identity limitation agree.

The two stock readings remain observations under matching extraction inputs. The informed rows establish what a **forced transfer** displayed. They cannot establish informed-reader accuracy or successful use of the proposed prerequisites. This correction is recorded with the original report. [#334 report](../../../qa/reports/334-paired-advice/README.md)

## Independent cache and identity controls

QA froze ten CC0 cases before receiving outputs. Every response body in this panel was supplied. For a new request, the harness first observed an actual offline cache miss, then stored that case's supplied raw observation under the exact computed key and reran the normal CLI. Repeated keys had to use the existing entry. This exercises production request construction, response lookup, canonicalization and reader state without estimating live model accuracy.

- In both languages, level 0 and level 3 readers sharing a registered dictionary sent identical requests for the same sentence. The second reader hit the cache. Incoming mastery changed from 0 to 3 and the line 1 definition request disappeared.
- The same text under the original empty dictionary generated a different key in both languages. Forcing those old observations into the known-term profile gave `new:bank` or `new:key` level 0. Both reports were quiet anyway. Inspection of the incoming level exposed the mismatch.
- In two unrelated-new-term cases and two same-surface cases with a **separately registered** meaning, the known prior leaked into zero of four bindings. The distinct registered ID took precedence even when both meanings could be called “bank” or «ключ». All four reports were quiet at level 0. Rendering silence is an unreliable identity test.

## A different failure on matching requests

The additional engineering probes used a musical scale versus a weighing scale, and a sheet of paper versus a leaf, both called «лист». The registered meaning was known at level 3. We supplied raw observations at the matching request keys in separate caches so conflicting mock responses could never replace an existing entry.

| Raw observation and intended sense | Shipped canonicalizer | Preserve every explicitly local nonregistered ID |
| --- | --- | --- |
| Correct exact registered ID for a genuine known use | 2/2 known bindings preserved | 2/2 preserved |
| Observer gives a new ID for a genuine use of the registered alias | 2/2 known bindings recovered | 0/2 recovered |
| Observer gives a distinct new ID for a genuinely local homonym | 2/2 wrongly inherit level 3 through the surface alias | 0/2 inherit it |

The two erroneous merges reach the ordinary decision path even with a matching request. They involve *unregistered* local meanings with a shared alias, unlike QA's independently registered homonyms. The alternative is a single-reference ablation. Treating every explicit new ID as authoritative loses both real alias recoveries when the observation itself misidentifies a known use. Neither arm resolves the ambiguity from surface words alone. These six supplied cases have no independent editorial score.

A future experiment could have the observer choose an exact registered ID, a distinct local sense, or an unresolved binding and attach the source phrase that distinguishes the sense. Freeze judgments on genuine aliases, inflections, ambiguous phrases and local homonyms. Score wrong merges into known concepts, lost valid aliases, abstentions and subsequent first-edit correctness separately. Require improvements on both error types across unfamiliar texts before proposing a default.

## How to obtain a comparable reader run

1. Declare one shared dictionary with stable IDs and meanings, including the concept whose mastery will vary. Freeze the source, language, watch list and extraction settings. Removing a reader's sole watched misconception changes the shared observer input too.
2. Change only the mastery value for that registered ID. Record with the shared vocabulary or reuse responses with matching complete request keys at every sentence. If the vocabulary or watch list changes, obtain observations for that context before scoring the second reader.
3. At the target, inspect the accepted concept ID, the incoming level and the first displayed advice. If no observation exists for the changed request, mark that reading unavailable. A fixture keyed by sentence text replays its already-canonical IDs. Do not infer a new binding from its spelling.

This study concerned a number explicitly supplied in a reader overlay. The inferred-prior experiments ask whether a profile supports recognition or an operational proposition and use separate profile evidence. They do not validate a canonical fixture extracted under a different vocabulary. [#265 inferred-prior study](https://github.com/kmmbvnr/brainlint/issues/265) · [#268 opt-in prototype](https://github.com/kmmbvnr/brainlint/issues/268)

## Reproduction

Use the project environment at `3c58ae0`. The historical runner can rebuild an isolated cache from the public D9 raw observations and verified original keys. The QA input SHA-256 was `2abcb4a0f5bcd9f2f652217e212db55cbaf72f8e45fd880462b590db21fd97ab`; the released key commitment was `b1604f6a0b68b6f2d2a555dd61f2789ee4b0adfa449652aa06c41d6af13e15c9`. Predictions delivered before QA scoring had SHA-256 `bff548c2c2af7a1dcf6e0d9df280b003f6daaa4d8b9144a60640c646283e1aca`.

```sh
export PYTHONPATH="$PWD/src" BRAINLINT_OFFLINE=1
study=docs/research/profile-replay
scratch=$(mktemp -d)
mkdir "$scratch/d9"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/d9"
.venv/bin/python "$study/historical.py" "$scratch/d9" "$scratch/history.json" --restore "$scratch/cache"
cmp "$study/historical.json" "$scratch/history.json"
.venv/bin/python "$study/contract.py" "$study/inputs.json" "$scratch/qa.json"
cmp "$study/predictions.json" "$scratch/qa.json"
.venv/bin/python "$study/collision.py" "$scratch/collision.json"
```
