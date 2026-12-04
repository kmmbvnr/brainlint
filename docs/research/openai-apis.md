# OpenAI Decisions API and the extraction model for the per-sentence loop

Issue: [#2](https://github.com/kmmbvnr/brainlint/issues/2). Checked on 2026-12-04 against OpenAI's
own pages (listed under Sources). Every fact below links to an official OpenAI page. Claims found
only in secondary sources are marked **unverified**. Numbers derived here are marked
**estimate**, and their inputs are stated.

## Summary

- The **Decisions API is generally available** (since 2026-10-22) at `POST /v1/decisions`, and
  `gpt-6-luna` is its only model. It answers bounded questions of three types (`predicate`,
  `choice`, `score`) and returns probabilities. Input costs $0.10 per 1M tokens, and **output is
  not charged**.
- **Extraction:** use the Responses API with strict `json_schema` output on `gpt-6-luna` with
  `reasoning.effort: "none"`. Estimated cost is about **$0.23 per 1,000 sentences** with prompt
  caching, about $0.45 without it.
- **Decision layer:** after D11, extraction already returns roles, `questions_closed`,
  per-misconception `contradicts`/`addresses`, prerequisites with `stated_in_text`, and claims. The
  per-persona projection (load, cold, undefined term, expert redundancy) is arithmetic over that
  state, so it should be **deterministic code** (the existing `Decider` protocol). Decisions fits
  only a few **persona-independent semantic predicates** where a calibrated probability helps.
  Those predicates are MIS001 contradiction, question closing (QUD001/QUD002), paraphrase (RED001)
  and goal relevance (RED002). They fit in one request per sentence for all personas together.
- **Cost of a 200-sentence article with 3 personas** (estimate): **$0.05** with extraction only,
  and **$0.06** with the optional Decisions request per sentence. The cost doesn't grow with the
  number of personas, except for a few predicate questions.
- **Live probe** (2026-12-04, two runs of 15 calls, about $0.0013 each): both APIs work in
  English and Russian. Median client-side latency: Luna extraction **1.8 s** (1.46–2.19 s),
  Decisions **0.51 s** (0.40–0.63 s). Measured cost: about **$0.0001 per sentence** for
  extraction with the probe's minimal prompt. Per-sentence extraction, not Decisions, limits
  wall-clock time: the **first run of a 200-sentence article takes about 6 minutes** sequentially
  (D24). See §5.

## 1. Decisions API: facts

| Fact | Value | Source |
|---|---|---|
| Status | Generally available, after a public beta | [Decisions guide](https://developers.openai.com/api/docs/guides/decisions); [changelog, 2026-10-22](https://developers.openai.com/api/docs/changelog); [announcement, 2026-10-22](https://openai.com/index/decisions-api/) |
| Beta release | 2026-10-06 ("released in beta with gpt-6-luna") | [changelog](https://developers.openai.com/api/docs/changelog) |
| Announcement at DevDay 2026-09-29, limited preview at first | **unverified** (secondary sources only, e.g. [Vercel](https://vercel.com/i/openai-devday-2026), [community thread](https://community.openai.com/t/devday-2026-announcements-and-developer-resources/1402006)) | — |
| Endpoint and model | `POST /v1/decisions`, `gpt-6-luna` only | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Request | `model`, `input` (a string, or an ordered array of messages, tool calls and tool outputs), `questions` | [guide](https://developers.openai.com/api/docs/guides/decisions); [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/) |
| Input content | User messages: text, images, JSON (`input_json`). Developer/system messages: text only. Files, audio and item references are not supported. | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Question types | `predicate` → `probability` that the condition is true. `choice` → one supplied value, plus a `probabilities` array over all options and a `confidence`. `score` → probability-weighted mean of level indices, with per-level `probabilities` and `confidence`. | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Questions per request | 1–400, each with its own type; answers come back in order, echoed by `name` | [guide](https://developers.openai.com/api/docs/guides/decisions); [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/) |
| Options per `choice` | 2–255, unique | [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/) |
| Levels per `score` | 2–10, ordered low to high | [guide](https://developers.openai.com/api/docs/guides/decisions); [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/) |
| `name` | ≤ 64 characters, `[A-Za-z0-9_-]` | [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/) |
| Instruction text per question | string ≤ 1,048,576 characters | [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/) |
| Input size | String parts ≤ 10,485,760 characters each. The effective limit is the model context: `gpt-6-luna` has a 1,050,000-token window, and prompts over 272K tokens cost 2× input. | [reference](https://developers.openai.com/api/reference/resources/decisions/methods/create/); [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| Dependent questions | Not supported in one request. Questions that depend on an earlier answer need separate requests. | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Refusals | An answer can be `type: "refusal"` | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Thresholds | OpenAI advises setting thresholds from labelled examples, weighing the cost of false positives against false negatives | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Price | $0.10 per 1M uncached input tokens. **Output not charged.** Cache reads $0.01 per 1M, cache writes charged at the model's caching rates. Regional and long-context multipliers apply. | [guide](https://developers.openai.com/api/docs/guides/decisions); [announcement](https://openai.com/index/decisions-api/); [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| Prompt caching | Implicit breakpoint at the end of shared `input`. The prefix must be ≥ 1,024 tokens, and question content does not count toward it or get cached. | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Latency | The official claim is relative only: about 10× faster than the Responses API (guide), or up to 10× faster than GPT‑6 Luna through Responses (announcement). Customer anecdotes in the announcement: "under 280 ms p95", "from 1.4 s to 0.13 s". | [guide](https://developers.openai.com/api/docs/guides/decisions); [announcement](https://openai.com/index/decisions-api/) |
| "≈150 ms per decision" (issue pointer) | **unverified**: no official page gives an absolute latency | — |
| Rate limits | The `gpt-6-luna` page lists per-tier limits: Build 5,000 RPM / 2M TPM, Launch 10,000 RPM / 10M TPM, Grow 30,000 RPM / 180M TPM; the Free tier is not supported. No page says whether `/v1/decisions` has limits of its own. **unverified** whether these apply to Decisions. | [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| Languages | No Decisions-specific statement. The models page says all latest models are multilingual. **Russian quality is unverified** until the probe runs. | [models](https://developers.openai.com/api/docs/models) |
| Data controls | ZDR and HIPAA for eligible customers; regional processing in the US and EU | [guide](https://developers.openai.com/api/docs/guides/decisions) |
| Usage reporting | `GET /v1/organization/usage/decisions` (admin key). `num_model_requests` counts requests, not questions. | [guide](https://developers.openai.com/api/docs/guides/decisions) |

**What Decisions cannot do for brainlint**

- It cannot generate structure: no concept IDs, no canonicalisation, no spans, no claims, no
  question text. Those need Structured Outputs. The guide itself points to Structured Outputs for
  "extracted fields".
- It holds no state between requests. Decay, mastery and open-question stacks stay in code.
- It cannot chain dependent questions in one request.
- It gives no absolute latency guarantee, and Russian quality is undocumented.
- Its probabilities are model estimates, not calibrated to brainlint's labels. OpenAI's own advice
  is to set thresholds from labelled data, which is decision D6.

## 2. Extraction call: model and API

**API:** Responses API with `text.format = {type: "json_schema", strict: true, schema: …}`
([Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs)).
Strict mode guarantees that required fields and enum values follow the schema. The application
must still handle refusals and incomplete responses. The schema rules that matter for the D11
schema:

- every object needs `additionalProperties: false`;
- at most 5,000 object properties and 10 levels of nesting;
- at most 1,000 enum values in total;
- `$defs` and recursion are allowed.

The first request with a new schema has extra latency while the schema is processed; later
requests with the same schema don't.

**Model candidates** (Standard tier, per 1M tokens, prompts ≤ 272K tokens):

| Model | Input | Cached input | Output | Context | Source |
|---|---|---|---|---|---|
| `gpt-6-luna` | $0.10 | $0.01 | $0.50 | 1,050,000 | [model page](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| `gpt-6.1-terra` | $1.00 | $0.05 | $5.00 | 1,050,000 | [model page](https://developers.openai.com/api/docs/models/gpt-6.1-terra) |
| `gpt-6.2-astra` | $8.00 | $0.40 | $40.00 | 1,050,000 (922K input) | [model page](https://developers.openai.com/api/docs/models/gpt-6.2-astra) |

The Structured Outputs guide suggests `gpt-6.2-astra` for new projects. That is a general default,
not a per-sentence-loop recommendation, and it costs about 80× Luna. `gpt-6-luna` supports
`reasoning.effort` values `none` (lowest) through `max`, and the default is `medium`
([model page](https://developers.openai.com/api/docs/models/gpt-6-luna)). Reasoning tokens are
billed as output, so the extraction call should set `effort: "none"` explicitly. The prompt cache
discount for Luna is 90% of input (cached input $0.01).

**Estimated cost per 1,000 sentences.** Prompt size **assumption**: a static prefix (instructions,
schema, few-shot examples, the D11 concept vocabulary of 15–25 concepts with labels and aliases,
the misconception watch list) of 2,500 tokens, the same for every sentence of an article and
cacheable. A dynamic state (concepts active now, open questions, previous sentence, current
sentence) of 500 tokens. Output (D11 JSON with claims) of 300 tokens, with no reasoning tokens at
`effort: "none"`. The probe's own request bodies are about 3,000 characters (≈ 750 tokens at
4 characters per token, an assumption), so 3,000 tokens leaves room for few-shot examples.

| Model | With prefix cached | No cache | Per 200-sentence article (cached) |
|---|---|---|---|
| `gpt-6-luna` | 2,500×0.01 + 500×0.10 + 300×0.50 = **$0.23** | 3,000×0.10 + 300×0.50 = $0.45 | **$0.045** |
| `gpt-6.1-terra` | 2,500×0.05 + 500×1.00 + 300×5.00 = $2.13 | $4.50 | $0.43 |
| `gpt-6.2-astra` | 2,500×0.40 + 500×8 + 300×40 = $17.00 | $36.00 | $3.40 |

(Token counts × price per 1M ÷ 1,000 = dollars per 1,000 sentences.) Cache writes, at $0.125 per
1M for Luna, add about $0.0003 per 30-minute cache window. The ≥ 1,024-token cache threshold is
documented for Decisions. That the same threshold applies to Responses is an **assumption**
(the prompt-caching guide was not checked).

**Measured** (live probe, §5): with the probe's minimal prompt (no few-shot examples, no concept
vocabulary) a call used about 548 input and 118 output tokens, i.e. 548×0.10 + 118×0.50 =
**$0.11 per 1,000 sentences** ($0.023 per 200-sentence article), with nothing cached. The table
above stays as the planning figure for a production prompt that carries the vocabulary and
examples.

**Recommendation:** `gpt-6-luna` with effort `none`. Move to `gpt-6.1-terra` only if QA finds
extraction quality, especially concept canonicalisation (concept trap 5), insufficient on the
golden cases. Terra costs about 10× more, which is still about $0.43 per article.

## 3. Decision-layer questions: Decisions API or rules?

D1 forbids asking a model whether a sentence is hard for a persona. So every
persona-specific judgement is code over the extraction and the reader state (D2, D13, D22). A
Decisions question qualifies only if it asks about the **text**, has a bounded answer, and gains
from a probability that QA can threshold.

| Rule (concept name) | What decides it | Decisions? | Why |
|---|---|---|---|
| LOD001 overload | Count of concepts at level 0–1 or cold vs `load_ceiling` (D13, D14) | **No, rule** | Pure arithmetic over extraction + state. Asking a model is the curse of knowledge (D1). |
| LOD002 missing bridge | `prerequisites` with `stated_in_text: false` vs the persona's overlay (D11) | **No, rule** | Extraction lists prerequisites. Whether the persona has them is overlay lookup. |
| LOD003 undefined term | `used_as_known` concept at level 0–1, not introduced (D14) | **No, rule** | Overlay lookup. |
| MEM001 cold reference | Word-clock activation below `activation_threshold`, bare reference (D13, D22) | **No, rule** | State and decay live in code. |
| REF001 dangling reference | Reference with no antecedent in the read text (D9, D11) | **No** (extraction) | It needs spans and IDs: generation, not a bounded answer. |
| MIS001 misconception clash | Sentence contradicts watch-list item *m* and does not address it (D11) | **Optional**: `predicate` per *m* ("contradicts *m*?") | A semantic text question, independent of persona. A probability lets QA tune the threshold. Extraction already returns `contradicts`/`addresses`, so this is a second opinion. |
| QUD001 unmotivated answer | Answer given before its question is open | **Rule** over `questions_opened`/`questions_closed` | The question stack is state. |
| QUD002 unanswered question | Still open at section end (D22) | **Optional**: `predicate` per open question ("does this sentence answer *q*?") | Extraction already returns `questions_closed`. A probability helps tune the closing. Up to 400 questions per request is ample. |
| QUD003 open-question overload | Open questions > N (D21) | **No, rule** | A count. |
| RED001 redundant (filler/paraphrase) | Role `filler`/`paraphrase`, or no new claim (D16, D20) | **Optional**: `predicate` "only restates previous sentences?" | A semantic text question. The persona-specific expert-floor RED001 stays a rule. |
| RED002 off-goal | Sentence irrelevant to the persona's reading goal | **Yes**: `predicate` per persona goal | A relevance question against a goal string. It is not a difficulty judgement, and `predicate` was designed for this ("passage relevance" is the guide's own example). |
| Role (input to D16, D18) | 12 roles (D12) | **Optional**: `choice` over the 12 roles | The extraction schema returns `role`. `choice` adds per-role probabilities, useful when `example` vs `paraphrase` decides an exemption. |

**Request shape when used:** one request per sentence, shared by all personas. `input` holds the
previous sentence(s) and the current sentence. `questions` holds one role `choice`, one
`restates_previous` predicate, one `answers_<q>` predicate per open question, one
`contradicts_<m>` predicate per misconception in the watch list, and one `off_goal_<persona>`
predicate per persona goal. That is about 10–20 questions and about 500–800 input tokens. With
fewer than 1,024 shared tokens it won't be cached (**estimate**: $0.05–0.08 per 1,000 sentences).
It needs the open questions from the state, so it runs after the extraction of the same sentence.
It can overlap with the extraction of the next sentence.

## 4. Recommendation

1. **MVP:** extraction with `gpt-6-luna` (Responses API, strict schema, effort `none`), and a
   **rule-based `Decider`** for every rule. The rules use the extraction fields D11 already
   requires. This satisfies D1 and D2 and needs no Decisions access.
2. **After the MVP, optionally:** add one Decisions request per sentence for RED002 (goal
   relevance) and, as calibrated second opinions, MIS001 `contradicts`, QUD closing, paraphrase
   and role. Keep it behind a config switch (for example `llm.decisions: true`), cached on disk
   like extraction (D10). Adopt each predicate only if QA's labelled golden and real-text cases
   show it beats the extraction field at a tuned threshold.
3. **Fallback if Decisions is unavailable** (no access, an outage, or `OPENAI_BASE_URL` pointing at
   a provider without `/v1/decisions`): use the extraction fields alone, which is the MVP path. A
   Responses call with a boolean/enum schema could emulate the predicates, but it returns labels
   without probabilities, so it adds little over extraction.
4. **D4 wording:** the concept calls Decisions "the candidate for the decision layer". This
   evaluation suggests narrowing D4: the decision layer is code, and Decisions is an optional
   semantic-predicate backend. That is a PM decision.

**Cost of linting a 200-sentence article with 3 personas** (estimates, Standard tier, prices of
2026-12-04):

| Setup | Calls | Cost |
|---|---|---|
| Luna extraction (prefix cached) + rule decider | 200 | **$0.045** |
| + one shared Decisions request per sentence (~650 tokens) | 400 | **$0.058** |
| + Decisions per persona instead of shared (3 per sentence) | 800 | $0.084 |
| Same, extraction on `gpt-6.1-terra` (shared Decisions) | 400 | $0.44 |
| Worst case: Luna, no cache hits, shared Decisions | 400 | $0.10 |
| **Measured** (probe prompt sizes): Luna extraction ~548/118 tokens + shared Decisions ~472 tokens | 400 | **$0.032** |

The on-disk cache (D10) makes a re-run cost only the changed sentences. Extraction is sequential
because each sentence reads the state left by the previous one, so wall-clock time is about 200 ×
the per-call latency: at the probe's median of 1.8 s, about 6 minutes per 200 sentences
(measured; no official absolute figure exists).

## 5. Live probe

`scripts/probe_openai.py`. Dry run by default; `--live` needs `OPENAI_API_KEY`.

- **Inputs:** three texts from this repository (the project's own content, no third-party licence
  question): `examples/en/event-loop.md`, `examples/ru/hash-table.md`,
  `tests/golden/ru-05-misconception.md`. First three sentences of each.
- **Calls:** per text, three extraction calls (Responses, `gpt-6-luna`, effort `none`, strict
  D11-style schema with 12 roles) and two Decisions calls (sentences 2–3: role `choice`,
  `restates_previous`, `answers_<q>`, `contradicts_<m>`). 15 calls in total. The guard stops at 20
  calls or an estimated $1.00, and the expected total is well under $0.01.
- **Records:** `docs/research/probes/<date>/probe.json` holds the request body, response, HTTP
  status, latency, usage and estimated cost per call. Headers and the key are never recorded, and
  the script refuses to write if a key-like string appears.
- **What it answers:** real token counts (replacing the prompt-size assumption in §2), Luna and
  Decisions latency, whether Russian `choice`/`predicate` answers are sensible, and whether
  `contradicts_transaction_is_snapshot` gets a high probability on sentence 3 of
  `ru-05-misconception` (the expected MIS001 case).
- **Status:** run twice on 2026-12-04 with the owner's key, under Python ≥ 3.11
  (`uv run python scripts/probe_openai.py --live`). The PM's run is
  [probe-pm.json](probes/2026-12-04/probe-pm.json) and the researcher's is
  [probe.json](probes/2026-12-04/probe.json). Each run made 15 calls, all HTTP 200, about $0.0013,
  so $0.0026 in total. Neither record contains headers or a key.
- **`store`.** Both runs sent no `store` field, so the API default `store: true` applied and
  OpenAI kept the responses (they report `store: true`). D24 sets **`store: false`** for
  production calls, so users' texts are not stored. The script now sends `store: false` on the
  extraction call. The Decisions reference documents no `store` parameter, and its responses carry
  no `store` field, so its retention is not documented on the pages read. Only ZDR eligibility is
  stated (§1). Confirming this is a follow-up before Decisions handles users' texts.

**Probe results** (two runs of the same 15 requests; no calibration):

| Measure | Extraction (Responses, Luna, effort `none`), 18 calls | Decisions (Luna), 12 calls |
|---|---|---|
| Latency, client-side, min / median / max | 1,460 / 1,804 / 2,188 ms | 403 / 512 / 629 ms |
| Input tokens per call, min / mean / max | 513 / 548 / 594 | 355 / 472 / 550 |
| Output tokens per call, min / mean / max | 83 / 118 / 170 (0 reasoning) | 0 (not charged) |
| Cached tokens | 0 (prompt below the 1,024-token threshold) | 0 |
| Cost per call (mean) | about $0.00011 | about $0.00005 |

- **Token counts.** The probe's minimal prompt has no few-shot examples and a small state, so it
  uses about 550 input and 120 output tokens, well under §2's assumption of 3,000 / 300. The §2
  estimate stays as the planning figure, because a production prompt with a concept vocabulary
  and examples will be larger. With the probe's sizes, a 200-sentence article with one shared
  Decisions request per sentence costs about $0.032 (§4).
- **Wall clock.** Extraction is sequential (each sentence reads the state left by the previous
  one), so a first run of a 200-sentence article takes 200 × 1.8 s ≈ **6 minutes**. Decisions
  calls could overlap with the next extraction. Re-runs pay only for changed sentences (D10).
  Batching or parallelism within D2/D11 is a dev question (D24).
- **Determinism.** The Decisions answers were identical in both runs, to two decimals. Extraction
  varied in wording and IDs: for example, the question ID was `how_hash_table_avoids_checking_every_key`
  in one run and `how_avoid_scanning_all_keys` in the other, and SELECT became `select_query` vs
  `select`. The on-disk cache (D10) hides this on re-runs, but a vocabulary in the prompt is needed
  for stable IDs.
- **Latency.** Decisions is about 3.5× faster than Luna extraction here. That is less than the
  official "about 10×" claim, which compares Decisions with Responses on comparable work. It is
  also far above the unverified "≈150 ms"; client-side figures include network time.
- **Russian extraction quality** (6 ru extraction calls per run). The hash-table text is handled
  well in both runs. Roles were `definition`, `open_question` and `claim`. The question opened on
  sentence 2 closed on sentence 3. Claims came out in Russian, IDs in ASCII (`hash_table`,
  `hash_function`), and the pronoun «ей» resolved to `hash_table`. The misconception text shows
  the weak point: what counts as *introduced* vs *used as known* is unstable. In the PM's run,
  sentence 2 lists `other_client`, `debit` and `COMMIT` as **introduced**, although the sentence
  defines none of them. Under D11, *introduced* means "defined here", so for a novice this would
  wrongly count `COMMIT` as taught (D13 mastery ≥ 1) and suppress LOD003. In the researcher's run
  the same sentence lists them as prerequisites not stated in the text, which is right. Both runs
  mark the misconception relation on sentence 2 as `none` and on sentence 3 as `contradicts`. That
  is correct: sentence 2 only sets the scene (another client commits), and only sentence 3 states
  the re-read result that clashes with "a transaction is a snapshot". The Decisions predicate gave
  0.44 on sentence 2 in both runs. My reading is that "state or imply" invites the model to
  anticipate where the scenario is heading. The extraction field is the better MIS001 signal here,
  and a Decisions second opinion would need a threshold above 0.5 and a wording such as "does this
  sentence by itself state…". The fix for *introduced* is in the prompt and schema: give a
  definition test with ru/en few-shot examples (#5). One ru text and one model is too little to
  rate Russian lower than English.
- **Questions.** Extraction opened the question on sentence 2 and closed it on sentence 3 in both
  the en and ru texts. Decisions `answers_<q>` agreed: 1.00 (en) and 0.85 (ru).
- **Misconception (MIS001).** See the Russian paragraph above: extraction was correct in both
  runs, and Decisions gave 1.00 on the clash sentence and 0.44 on the scene-setting one. A
  threshold above 0.5 separates them in this one case. OpenAI's advice to calibrate thresholds on
  labelled data applies.
- **Role.** The two APIs disagreed on 3 of 6 sentences, the same 3 in both runs: en sentence 3
  ("The answer is the event loop.", `claim` vs `mechanism` at confidence 0.41), ru hash-table
  sentence 3 (`claim` vs `mechanism`, 0.91) and ru misconception sentence 3 (`example` vs
  `claim`, 0.60). Role needs labelled golden
  cases before either API's role is trusted for exemptions (D16).
- **Canonicalisation.** Luna invented long descriptive IDs such as
  `javascript_single_thread_execution` and `sequential_statement_execution` when no vocabulary was
  supplied. This confirms that extraction needs the persona overlay vocabulary in the prompt
  (D11, concept trap 5).

## Sources

Official (all opened 2026-12-04):

- Decisions guide: <https://developers.openai.com/api/docs/guides/decisions> (Markdown:
  <https://developers.openai.com/api/docs/guides/decisions.md>)
- Create a decision (API reference): <https://developers.openai.com/api/reference/resources/decisions/methods/create/>
- Announcement, "Build more responsive apps with the Decisions API" (2026-10-22): <https://openai.com/index/decisions-api/>
- API changelog: <https://developers.openai.com/api/docs/changelog>
- `gpt-6-luna`: <https://developers.openai.com/api/docs/models/gpt-6-luna>
- `gpt-6.1-terra`: <https://developers.openai.com/api/docs/models/gpt-6.1-terra>
- `gpt-6.2-astra`: <https://developers.openai.com/api/docs/models/gpt-6.2-astra>
- Models overview: <https://developers.openai.com/api/docs/models>
- Pricing: <https://developers.openai.com/api/docs/pricing>
- Structured Outputs guide: <https://developers.openai.com/api/docs/guides/structured-outputs>

Secondary (used only for claims marked unverified):

- Vercel, "OpenAI DevDay 2026: What can you build now?": <https://vercel.com/i/openai-devday-2026>
- OpenAI Developer Community, DevDay 2026 announcements thread: <https://community.openai.com/t/devday-2026-announcements-and-developer-resources/1402006>
