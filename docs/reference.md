# Configuration and rule reference

For installation and a first check, see the [quick start](../README.md).

## The OpenAI backend

`--backend openai` (the default) sends one Responses API request per sentence, with a strict JSON
schema and `store: false` (D24). OpenAI's [data controls](https://developers.openai.com/api/docs/guides/your-data)
describe separate retention rules for abuse monitoring and prompt caching. The model
sees only the text read so far: the concept vocabulary, new concepts so far, open questions, the
misconception watch list, claims so far, the current heading, code shown just before and the last
three sentences. It returns structure, not judgements (D1, D11): concepts introduced and used,
prerequisites with `stated_in_text`, the role, questions opened and closed, misconception
relations and atomic claims. Concept ids are canonicalised again in code (ids, labels, aliases,
Russian word forms, a per-text registry of `new:<id>` concepts).

- The key comes only from `OPENAI_API_KEY`, or the variable named in `llm.api_key_env`, never
  from the config. `OPENAI_BASE_URL` is honoured. Without a key, `check` exits 2 and says how to
  set one.
- Responses are cached in `~/.cache/brainlint` (`BRAINLINT_CACHE` to move it) by model, prompt
  version and full input; re-running an unchanged file makes no calls. `BRAINLINT_OFFLINE=1`
  uses the cache only and never needs a key. If an incomplete newer recording changes the
  reader context mid-run, restart from the first sentence with the complete recording:

  ```sh
  BRAINLINT_OFFLINE=1 BRAINLINT_OFFLINE_VERSION=extract-v2 brainlint check article.md
  ```

  Use `extract-v5` for the current extractor or `extract-v4`, `extract-v3`, and `extract-v2` for
  earlier versions. A pinned version can use its own base and repair cache entries. Each lookup still requires that version's exact reader context.
  Automatic offline lookup can also use a matching repair observation before falling
  back to a base extraction. Old system prompts are reconstructed only for local cache keys.
  New requests use v5. Its question-closure records require scope/answer checks and a verbatim quote
  from the current sentence or preceding code block; its experiment summary requires a stage and a
  verbatim source quote. Earlier recordings without those fields use the legacy closure guard and
  produce no experiment section.
- The JSON summary has `llm: {model, prompt_version, calls, cache_hits, input_tokens,
  cached_input_tokens, output_tokens, estimated_cost_usd}`, priced from `llm.pricing`.
- For a completed extraction, `llm.response_versions` counts responses by the prompt version
  actually used. `llm.prompt_version` names that version or reports `mixed`. Each newly saved
  OpenAI fixture row records its version.
- Default model (D24): `gpt-6-luna` with `reasoning_effort: none`.

Python API: `brainlint.check_text(text, lang=..., config=...)` returns a list of `Diagnostic`.
`brainlint.analyze_text(...)` returns the per-sentence, per-persona trace.
`brainlint.load_config(path, overrides=...)` loads a config, and `brainlint.rules.REGISTRY` lists
the rules with their `implemented` flag.

## Rules

The per-sentence decider implements LOD001–003, MEM001, MIS001, QUD001 and RED001.
It reports the highest-priority enabled finding for each reader. Lower-priority matches
appear in JSON under `metrics.also`, keyed by persona. When identifying a term and justifying a
conclusion require separate edits for that reader, the ordinary and explained reports show both.
An additional edit in the same diagnostic appears in `metrics.additional_edits`, with the affected
readers and any later source span. A later use of the same term is a source to compare; a linked
causal repair can support moving a specific explanation. Definitions and examples update
mastery after the sentence is scored. Once the article is complete, the post-pass checks
late explanations, dangling references (REF001), example coverage, sustained familiar
passages (RED001), unanswered section questions (QUD002) and open-question overload
(QUD003). The `windows` settings control lookahead and minimum run lengths. The analysis
trace records withdrawn rules with their evidence sentence IDs. The `memory` settings control reading speed and decay. The existing `hot_window_clauses`
option counts splitter sentences. A value of 1 keeps a reference warm in the immediately
following sentence. The simulated clock timestamps exposure at sentence end.

When a reader starts at HEARD_OF, a named use with a matching source span refreshes recognition.
The JSON reading history records its source, line and elapsed seconds as `named_exposure`.
Recognition alone leaves mastery at level 1 and contributes the usual one element to the load.
Only a concept previously taught in the text can trigger a MEM001 reminder. Teaching starts
its own timing history. Explicit levels 0 and 2 retain their existing treatment.

Live runs default to `decider: luna` (D28): a three-stage iterative per-reader
decider that screens each sentence strictly prefix-blind with the OpenAI Decisions API
(`gpt-6-luna`, zero output tokens), diagnoses flagged candidates with `gpt-6-luna`
(`reasoning.effort: low`, `store: false`, host-bound sentence IDs, verbatim quote
verification and hard explicit-`overlay` guards), and gates surviving candidates with
a calibrated Decisions API precision and bounded cataphora lookahead check. Pass
`--decider code` or set `decider: code` in config to use the legacy deterministic rule
decider. Replay fixtures recorded with `decider: luna` replay both `goal_responses`
and `reader_decisions` offline; legacy extraction-only fixtures automatically use
legacy replay unless `--decider luna` is passed explicitly. Run
`uv run python -m tests.golden_runner` for the offline comparison with the annotated
English and Russian cases.

| Id | Name | Default | What it flags |
|---|---|---|---|
| LOD001 | overload | experimental (`enabled: false`) | Too many new or not-yet-integrated elements in one step |
| LOD002 | missing-bridge | enabled | A step that needs an unstated prerequisite or inference |
| LOD003 | undefined-term | enabled | Uses a term the persona does not know as if it were known |
| MEM001 | cold-reference | experimental (`enabled: false`) | A concept reused after it went cold, without a reminder |
| RED001 | redundant | enabled | Adds nothing for this persona: empty filler or pure repetition |
| RED002 | off-goal | experimental (`enabled: false`) | Content irrelevant to the persona's reading goal |
| MIS001 | misconception-clash | enabled | Contradicts the persona's misconception without addressing it |
| QUD001 | unmotivated | experimental (`enabled: false`) | Answers a question the reader does not have yet |
| QUD002 | unanswered-question | experimental (`enabled: false`) | Raises a question the section never answers |
| QUD003 | open-question-overload | experimental (`enabled: false`) | More open questions pending than the reader can hold |
| REF001 | dangling-reference | enabled | Refers to something the text never introduced |

By default `LOD002`, `LOD003`, `MIS001`, `REF001` and `RED001` are enabled (#312, #360). Experimental rules stay available via `rules: {ID: {enabled: true}}` in your config; promoting a rule to default requires passing the quality gate (#307) and independent evaluation (#263).

### Experimental per-rule Decisions

The default for these three rules is `method: code`. To use the layouts measured in
#24, enable the desired rules individually in your config:

```yaml
rules:
  LOD003: {params: {method: decisions, threshold: 0.9}}
  MIS001: {params: {method: decisions, threshold: 0.99}}
  RED001: {params: {method: decisions, threshold: 0.5}}
```

LOD003 asks one shared batch about all readers per sentence. MIS001 uses the shared
batch to confirm contradictions found by code. With only MIS001 selected, a sentence
without a candidate needs no call. Per-sentence RED001 asks one batch per reader.
The batches use the full eight-question research prompt. Only the configured answers
affect decisions. Refusals abstain. RED001 window checks, priority and late resolution
still run in code. `enabled: false` disables a rule; switching its method back to
`code` keeps the rule enabled without its model predicate.

Both LOD003 methods require a named term used as known and a matching quote from the
sentence. The term can match the configured vocabulary or have independent textual evidence,
such as code notation or a quoted protocol name. A high sentence-level score can confirm
a candidate. An ordinary word extracted as a new concept, an absent overlay entry or an
unattributed score is insufficient. Older recordings can miss genuine unmarked terminology
outside the configured vocabulary. Load counts introduced concepts and supported uses,
including references to configured or previously taught concepts. LOD001 lists the concepts
that contributed to that reader’s load.
Recording, offline replay and usage reporting work as described below.

On the 30-case comparison with three readers and all four optional rules enabled,
144 shared batches and 432 individual batches had a recorded estimated cost of
$0.140841. Reproduce the comparison offline with `python -m scripts.compare_joint`.

### Experimental goal relevance (RED002)

Enable `rules: {RED002: {enabled: true, params: {threshold: 0.5}}}` to ask OpenAI
Decisions whether a sentence serves each reader’s stated goal. This adds one request
per sentence and persona with a nonempty goal. Each request includes the sentence,
extraction, persona and preceding reader state. Decisions uses `gpt-6-luna` and omits
the unsupported `store` parameter. The default threshold of 0.5 is experimental.
A refusal produces no RED002 candidate. D15 priority can move a positive candidate
into `metrics.also`.

Decisions responses use a separate disk cache keyed by the full request. The JSON
summary includes Decisions usage in the totals and provides a breakdown under
`llm.decisions`. Use `--record FILE` during an opted-in run to save the predicate
responses alongside the extractions. Replay with the same goal, state and extraction
from that fixture. A missing recording reports an error. With the OpenAI backend,
`BRAINLINT_OFFLINE=1` permits cache hits only.

## Configuration

`src/brainlint/defaults.yaml` holds every setting. `--config FILE` is merged over it, and
command-line flags are merged over both. Unknown keys and rule ids are errors.
See [examples/en/brainlint.yaml](../examples/en/brainlint.yaml) and
[examples/ru/brainlint.yaml](../examples/ru/brainlint.yaml).

```yaml
lang: en                          # en | ru (default en)
decider: luna                     # luna (default, D28) | code (legacy deterministic rules)

concepts:                         # shared vocabulary: id -> label, or {label, aliases}
  callback: callback
  bucket: {label: bucket, aliases: [корзина]}

personas:
  - id: novice                    # lowercase letters, digits, "_" or "-"; unique
    stereotype: Learns programming, never thought about concurrency.
    goal: Run the example and explain it to a friend.   # what the reader reads for (RED002)
    audience: secondary           # primary | secondary; exactly one primary, default: `target`
    overlay:                      # concept id -> level before reading
      callback: 0                 # 0 unknown, 1 heard of, 2 operational, 3 automated chunk
    misconceptions:               # {id, text}; a plain string gets an id from its text
      - id: timeout_zero_immediate
        text: setTimeout with 0 ms runs the callback immediately.
    load_ceiling: 2               # max new or cold elements per step (assumption, D6)
    informativeness_floor: 0.1    # min information per step (assumption, D6)

llm:
  backend: replay                 # openai | replay
  fixtures: fixtures              # replay: file or directory, relative to this config file
  api_key_env: OPENAI_API_KEY     # the key itself never goes in the config (D10)

rules:
  RED001: {enabled: false}
  LOD001: {severity: error}
```

- When `concepts` is set, every overlay concept must be in it. Concept ids are ASCII snake_case
  in every language, so English and Russian texts share them.
- Set `rules.<ID>.severity` to change the severity of findings that include the primary
  persona. Findings affecting only other personas always have severity `info` (D17).
- The same loader reads QA's golden cases (`tests/golden/*.yaml`): their `concepts`
  (`id: label`) and `personas` (plain-string misconceptions).

### Replay fixtures

Save an article's extraction and run the same version again offline:

```sh
uv run brainlint check article.md --record review.json
uv run brainlint check article.md --backend replay --fixtures review.json
```

After editing the article, run the default backend again. A later sentence may need a new
extraction when the edit changes what the reader has already seen. The command exits with
0 for no findings, 1 for findings, and 2 for an error. Use `--format json` for machine-readable
output.

```json
{
  "format": "brainlint-replay/2",
  "source": "examples/en/event-loop.md",
  "recorded_with": {"model": "hand-written", "date": "2026-12-04"},
  "extractions": [
    {"text": "The answer is the event loop.",
     "extraction": {"role": "transition",
                    "introduced": [{"concept": "event_loop", "surface": "the event loop"}]},
     "raw": {"...": "the model output before canonicalisation, when recorded live"}}
  ],
  "signals": [
    {"text": "Promise callbacks go to a separate microtask queue, which is drained before the next task.",
     "persona_id": "target", "rule_id": "MIS001", "note": ""}
  ]
}
```

Responses are matched by sentence text with whitespace collapsed, so editing one sentence leaves
the other recordings valid. Repeated identical sentences take their recordings in order. The
extractions in `examples/*/fixtures/` and `tests/fixtures/golden/` were recorded live (see
`recorded_with`; `scripts/record_golden.py` re-records the golden cases). The separate
`signals.json` files supply the illustrated findings. Extraction-only replay computes findings
from the recorded evidence and the configured reader profiles.
The [tutorial evaluation](../qa/reports/integrated-extraction-cli.md) includes false warnings and missed connections.
The [decision-layer comparison](research/decider-comparison.md) measures accuracy by rule.
The [PM decision](https://github.com/kmmbvnr/brainlint/issues/24#issuecomment-7410897357)
records which methods to use or evaluate next.

## Development

```sh
uv run pytest          # offline; any network connection fails the test run
uv run ruff check . && uv run ruff format --check .
```

## Review passage placement

With RED002 enabled in your reader configuration, add `--passage-review` to check whether an aside interrupts a task that resumes later. The experimental view uses the signals from that run. It shows the reader's goal, the passage, the earlier task, the return and any later use it identifies. A service detail might belong in a note for an operator while a maintainer needs a shorter version in the instructions. The writer chooses the edit.

Use `--passage-review --format json` for exact spans under `texts[].summary.passage_review`. Check `passage_review_status` alongside the list. An evaluated review can find no actionable candidates. A disabled review gives instructions for enabling RED002. Supplied signals and incomplete decisions are reported separately. Analyzing placement makes no additional model calls. RED002 itself still requires its usual opt-in and recorded or live decisions. The review looks for explicit instructions and shared terms. It can miss a return expressed indirectly or a later dependency under different wording.
