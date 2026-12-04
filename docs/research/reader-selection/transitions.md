# Can the reader use the missing premise at the next sentence?

**Keep an incremental history for each reader. Evaluate a contextual Decisions check only at an ambiguous connection, repair or revision.** The renderer can compact recorded events after reading. It cannot use later evidence to declare that an earlier inference was supported. Preserve the deterministic updater as the fallback on unavailable service, refusal or inconclusive evidence; leave the gap unresolved. This is a recommendation for the next implementation experiment. Candidate extraction and source localization still need end-to-end validation before choosing a production architecture. [Owner decision](https://github.com/kmmbvnr/brainlint/issues/111#issuecomment-7415005033) · [Earlier summary-selection comparison](README.md)

## Changes in state on fixed candidate inputs

Six short EN/RU documents, two simulated readers, 42 sentence/reader transitions. Each case fixes source text, topic, candidate facts, required premise and reader priors. The research **exact-ID comparator** records facts, resolves matching IDs, links an inference to the evidence it used, and keeps an unmatched dependency open. The isolated semantic gate also evaluates ambiguous same-topic evidence pairs. The contextual variant supplies up to three earlier sentences to resolve references. All run before the next sentence, with the same .5 threshold. Each affirmative repair becomes usable evidence for a later inference. A qualification records a link back to the earlier observation. The trials measure neither learned human skills nor extractor accuracy. [Frozen cases](transitions.json) · [Protocol](transition-protocol.md) · [Context retest decision](context-retest.md)

| Document | Exact IDs | Isolated gate | Contextual gate |
| --- | ---: | ---: | ---: |
| Gate, delayed premise | 6/8 | 6/8 | 8/8 |
| Same prefix, unrelated switch detail | 8/8 | 8/8 | 8/8 |
| Gate, premise supplied first | 6/6 | 6/6 | 6/6 |
| High/low shoreline map | 6/6 | 6/6 | 6/6 |
| RU clamp, qualified result and future plan | 4/6 | 6/6 | 6/6 |
| RU shutter, later explanation of indicator | 6/8 | 8/8 | 8/8 |
| **Correct transitions** | **36/42** | **40/42** | **42/42** |
| Expected source items with correct interpretation available at end | 20/24 | 23/24 | 24/24 |
| Expected source items actually shown by two-citation renderer | 13/24 | 18/24 | 19/24 |

The four reserved cases gave 26/28 exact and 28/28 isolated-gate transitions. The contextual retest also gave 28/28 there **after inspection**. Its apparent improvement over the isolated gate came entirely from the development gate case. Across the 42 positions, all policies located the four expected gaps, including both dependent uses in the unresolved distractor case. Each located the first affected sentence in all three novice gap episodes. Among the 38 expected non-gap positions, exact IDs raised two false alarms at still-disconnected later uses, the isolated gate one and the contextual gate zero. The contextual reader preserved the qualified RU clamp observation and treated the paint proposal as a separate fact. These cases test candidate relations furnished by the researcher. The earlier final-selector score of 24/28 measured a different outcome.

**Worked matched prefix.** At s1 a gate loses power. At s2 the text treats its bolt as down. Both novice variants record a gap at s2; the expert connects s2 to an explicit design prior. At s3 the late-repair variant explains the spring mechanism. With the gate context present the semantic check scores the relation 1.00, records a repair linked to s2, and makes s3 available for the novice's s4 inference. The original s2 event still says gap. Isolated evidence scored .42, so that variant missed the repair and flagged s4 again. With the switch-color distractor at s3, the contextual novice still has a gap at s4. With the premise supplied before the inference, both readers connect at once. All 90 proper-prefix replays (30 for each policy) agreed with the corresponding slice of the completed history.

**Memory versus display.** Both readers retained both map layers through s2. At s3 the high-water instruction could link directly back to s1. Forcing early eviction of s1 produced a gap at s3 under every policy, despite the low-water layer still being available. In the earlier incremental salience trial a two-slot display decision had discarded that first layer. Storing both facts costs no extra API call in this sequential case. Even with 24/24 correctly interpreted central items in history, the simple renderer showed only 19/24: its preference for the latest link or repair missed five expected citations. Those are display omissions.

**Cost.** The isolated gate needed eight distinct live predicates (including the eviction control), 1,713 input tokens, 5.420 s total, median 551 ms, estimated $0.0001713. The contextual retest needed ten more, 2,648 tokens, 5.164 s total, median 511 ms, $0.0002648. Repeated identical requests across readers and prefix checks reused recordings. Exact matches bypassed Decisions. With 97 earlier selection calls the complete issue used **115 actual calls, 68,278 input tokens, estimated $0.0068278 of $0.50**. Each distinct sequential predicate was recorded once. [Requests, responses and timings](transition-responses.jsonl)

## What the shipped pipeline actually localized

Separately, we ran the production linter at `0081294` on all 30 golden documents using their actual extraction recordings, existing personas and all enabled rules. The audit reads each emitted diagnostic's sentence ID and affected readers. Of 432 labeled sentence/reader positions, 373 have hard judgments. Five hard rows expect LOD002: four matched exactly and one missed. The four Russian matches are two readers at both s2 and s3 of the same allowed window. Counting just the first affected location per reader-window gives **2/3 hits**, both at Russian s2 (line 4), and **1/3 misses**, English s3 (line 5). The two repeated warnings at Russian s3 add no first-location hits.

There were **33 LOD002 reports at 368 other hard locations**: 29/302 explicitly labeled OK and four expecting another rule. At the remaining 335 locations the report agreed that LOD002 was unnecessary. Among 59 soft judgments there was one optional LOD002 at English s3 for the target reader; it was absent. Seven other soft positions displayed LOD002. These are existing project fixtures used in development, with one primary expected verdict per row. They do not give an unseen-prose false-alarm rate.

The missed English novice location had the correct local-history premise in the extraction (tagged as checkout). The rule created a LOD002 candidate, ranked behind MIS001 and LOD003; the emitted warning was MIS001. This is a reporting/priority loss. The softer target expectation concerned which files must be rewritten: the recorded prerequisites do not articulate that specific premise. In the Russian case the report actually identifies layer invalidation at the first affected instruction. These checks separate where a warning lands from what it says. [Audit script](../../../scripts/reader_gap_locations.py) · [English labels](../../../tests/golden/en-02-missing-bridge.yaml) · [Russian labels](../../../tests/golden/ru-02-missing-bridge.yaml)

## Three known owner-article failures

We also replayed the actual default-reader cache on updated proposal heads `836cb88` (#112) and `cdaca6b` (#113). Each head reused 34, 47 and 85 local responses across the three articles. Both retained the original takeaway IDs on the seven main public documents. The positions below are independent QA editorial judgments, known before this check. No private text went to Decisions. [QA evidence](https://github.com/kmmbvnr/brainlint/issues/111#issuecomment-7415175966)

| First affected position | Location and explanation | Where the trace fails |
| --- | --- | --- |
| AI discussion, 33:232 (s17) | No warning at the joint conclusion. The two described studies measure different outcomes; neither establishes the joint inference as presented. | Extraction says both prerequisites were stated; #112's history records **two supported connections**. The reader update accepts those labels. Reporting has no gap to show. |
| Project generator, 48:155 (s30) | A warning lands on the readiness conclusion. Its load advice does not supply a feature-level success criterion. | Extracted prerequisites cover output variation and correction cycles. #112 stores a gap about correction; the primary warning is LOD001. The needed boot-to-readiness link is missing from the candidates. |
| Skill writing, 55:30 (s69) | A warning lands on the saved-request instruction. Defining an evaluation set does not explain how to judge an output. | The unstated candidate is a vocabulary gloss. History and reporting repeat that gloss; neither contains the needed expected behavior. |

Thus **2/3 exact locations, 0/3 adequate explanations** on these selected owner anchors. They demonstrate failures of extraction, state and reporting; they give no measured Decisions advantage on owner material. QA independently found that clean prefixes retain the procedure by line 15 and add purpose at 17, and that a novice routing gap at 3 can gain a linked repair at 5 while an informed reader connects at 3.

## Replay and next decision

```sh
BRAINLINT_OFFLINE=1 uv run python -m scripts.reader_transitions
BRAINLINT_OFFLINE=1 uv run python -m scripts.reader_gap_locations
```

The first command prints each reader's prefix history, exact source links, unresolved gaps, qualifications, final displayed citations, request keys and forced-eviction result. The second emits all 432 labeled locations with extracted premise IDs, ranked candidates and reported signals. [Sequential replay](../../../scripts/reader_transitions.py)

Advance the contextual gate to a blinded end-to-end comparison only where deterministic evidence leaves a concrete candidate relation unresolved. Keep source IDs, prior links and gap history independent of display limits. Test candidate generation for unsupported inferences alongside verification of allegedly supported premises: a policy that calls Decisions only on already-flagged gaps would miss the AI article's false connections. Require exact first affected locations, adequate source-backed explanations, reader-prior controls and false alarms on new passages before changing production. The evidence here supports an incremental research direction; it does not establish that a live semantic gate improves the shipped reader.
