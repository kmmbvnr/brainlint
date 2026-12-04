# brainlint

A linter for tutorial and explanatory articles that simulates readers. It reads the text one
sentence at a time, keeps a knowledge state for one or more reader personas, and warns where a step is
too large (overload, missing bridge, forgotten concept) or too small (redundant, boring for an
expert). English and Russian.

The CLI can compute findings from live or recorded extractions. Its rules still miss some
reader difficulties and flag passages that readers understand. The [tutorial evaluation](qa/reports/integrated-extraction-cli.md)
shows both kinds of error. See also [the concept](docs/CONCEPT.md) and [the team workflow](docs/WORKFLOW.md).

## Usage

With Python 3.12+ and uv installed, check an article from the project directory. If your
OpenAI key is in a local `.env`, run:

```sh
uv sync
uv run --env-file .env brainlint check article.md
```

To see what a simulated reader might take away from the article, run:

```sh
uv run --env-file .env brainlint check article.md --reader-summary
# Show all evidence, open questions and gaps with their sources.
uv run --env-file .env brainlint check article.md --reader-summary --explain
```

When the extraction identifies a sequence of instructions, the view shows the steps in source
order and a stated purpose when supported. As each reader proceeds, the model records
instructions, links to earlier evidence, unstated premises, and later explicit repairs in
`reader_outcomes[].history`. A repaired gap retains its original sentence and span. These
are simulated links; a missing link can also reflect incomplete extraction. The JSON outcome includes their text and locators
in `instructions` and `purpose`. The standalone view shows up to two takeaways drawn from extracted explanations, with
source lines. It compares each reader’s starting knowledge with their final modeled
knowledge, distinguishes introductions from worked examples, and lists questions still
open after the final sentence. It also shows previously familiar concepts used in the
article, beliefs the text addresses and concepts recalled after a gap when available.
Learning bullets show short concept names and line numbers. The JSON learning records
include the full teaching sentence in `source`, including for items omitted from the terminal.
For an explicit evaluation with recorded method and outcome evidence, the report shows
what was tested, how, the observations, and their limits. These source-linked items appear in
`reader_outcomes[].experiment`. Explicit outstanding questions appear first for experiments.
Matching reader sections appear once. Each section shows up to three items per group
and counts the rest. These are simulated outcomes. Generating the summary uses the
existing extraction and makes no additional model requests.

Use `--format json` for the full lists in `texts[].summary.reader_outcomes`, or
`brainlint.analyze_text(...).reader_outcomes` in Python. The report changes the view
only: exit codes are still 0 for clean, 1 for findings and 2 for errors.

The built-in primary reader aims to understand the article's main ideas. Use `--lang ru`
for a Russian article. To describe your own reader, run the optional setup:

```sh
uv run brainlint init
```

Choose English or Russian, describe the reader and their goal, and enter familiar concepts
as a comma-separated list. Enter accepts the displayed defaults. Setup creates
`brainlint.yaml` in the current directory and gives familiar concepts operational mastery.
It works offline and preserves an existing file. Subsequent checks automatically read that
directory’s config, including when the article is passed on stdin. `--config FILE`
selects another file, and CLI flags override the selected settings. The Python API uses
the built-in reader unless you pass a config.

To try the general reader offline from a checkout without a local config:

```sh
uv run brainlint check examples/en/event-loop.md --backend replay \
  --fixtures examples/en/fixtures/event-loop.json
```

The example configs load hand-written findings to demonstrate how to read the report.
To see what the rules detect in the same article, select its extraction recording directly.
Both commands below work offline and return exit code 1 when they report findings.

```sh
uv run brainlint check examples/en/event-loop.md --config examples/en/brainlint.yaml
uv run brainlint check examples/en/event-loop.md --config examples/en/brainlint.yaml \
  --fixtures examples/en/fixtures/event-loop.json
```

One language per run (D19, as Airlint): `lang` comes from the config or `--lang` (default `en`),
so a directory with English and Russian texts needs two runs.

```text
brainlint check PATH... [--format text|json] [--config FILE] [--lang ru|en] [--explain] [--reader-summary]
                        [--stdin-format text|md] [--backend openai|replay] [--fixtures PATH]
                        [--record FILE]
```

- `PATH` is a `.txt` or `.md` file, a directory (searched recursively; dot-directories,
  `node_modules`, `__pycache__`, `venv`, `_build` and `_sources` are skipped) or `-` for stdin.
- Markdown: code blocks, inline code, HTML comments, YAML front matter, link destinations and
  URLs are masked as in Airlint. Headings start sections and are not sentences. Inline code stays
  in the sentence. Offsets are code points into the original file (BOM removed); lines and
  columns are 1-based.
- reStructuredText (`.rst`, or `--stdin-format rst`) supports Sphinx prose, lists, inline
  labels and literal examples. Includes and autodoc directives are never evaluated.
- Text output: `path:line:col: RULE [severity] message`. JSON: `{version, diagnostics, texts}`, where each
  diagnostic has `rule_id, severity, message, path, start, end, line, column, end_line,
  end_column, metrics`. The affected personas are in `metrics.personas` and named in the
  message. `texts[].summary.personas` holds the divergence matrix: rule ids per persona for each
  sentence with a final finding. Each matrix row includes localized `advice` on how to edit
  that step for the affected readers. Readers share an edit when their final findings identify
  the same action and object, such as the same term or missing premise. When the evidence is
  incomplete, the advice asks the author to check it before editing. The same advice appears after the `--explain` timeline.
- `--explain` shows the load timeline followed by each finding’s location, severity, affected
  readers and editing advice. Wide terminals show reader columns. On narrow terminals the
  sentence wraps first, with reader scores beneath it. A cell such as `4/2! LOD003` means 4 concepts in the step that this persona knows at
  level 0–1 or needs to reactivate, against a load ceiling of 2, and rule LOD003 raised. `*` marks the primary persona.
- Exit codes: 0 no findings, 1 findings, 2 error.
- `--backend replay` replays recorded responses from `llm.fixtures` or `--fixtures`. A sentence
  without a recording is an error; replay never calls a model.
- `--record FILE` saves this run's extractions as a replay fixture, with model, prompt version
  and date.

### The OpenAI backend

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

  Use `extract-v3` to select only the current recording. With either selector every lookup
  requires an exact match for that version and reader context. Without a selector, offline
  lookup tries v3 then v2 for each input.
- The JSON summary has `llm: {model, prompt_version, calls, cache_hits, input_tokens,
  cached_input_tokens, output_tokens, estimated_cost_usd}`, priced from `llm.pricing`.
- Default model (D24): `gpt-6-luna` with `reasoning_effort: none`.

Python API: `brainlint.check_text(text, lang=..., config=...)` returns a list of `Diagnostic`.
`brainlint.analyze_text(...)` returns the per-sentence, per-persona trace.
`brainlint.load_config(path, overrides=...)` loads a config, and `brainlint.rules.REGISTRY` lists
the rules with their `implemented` flag.

## Rules

The per-sentence decider implements LOD001–003, MEM001, MIS001, QUD001 and RED001.
It reports the highest-priority enabled finding for each reader. Lower-priority matches
appear in JSON under `metrics.also`, keyed by persona. Definitions and examples update
mastery after the sentence is scored. Once the article is complete, the post-pass checks
late explanations, dangling references (REF001), example coverage, sustained familiar
passages (RED001), unanswered section questions (QUD002) and open-question overload
(QUD003). The `windows` settings control lookahead and minimum run lengths. The analysis
trace records withdrawn rules with their evidence sentence IDs. The `memory` settings control reading speed and decay.

Live and extraction-only replay runs use the same decider. Fixtures containing explicit
signals replay those decisions. Run `uv run python -m tests.golden_runner` for the offline
comparison with the annotated English and Russian cases.

| Id | Name | What it flags |
|---|---|---|
| LOD001 | overload | Too many new or not-yet-integrated elements in one step |
| LOD002 | missing-bridge | A step that needs an unstated prerequisite or inference |
| LOD003 | undefined-term | Uses a term the persona does not know as if it were known |
| MEM001 | cold-reference | A concept reused after it went cold, without a reminder |
| RED001 | redundant | Adds nothing for this persona |
| RED002 | off-goal | Content irrelevant to the persona's reading goal |
| MIS001 | misconception-clash | Contradicts the persona's misconception without addressing it |
| QUD001 | unmotivated | Answers a question the reader does not have yet |
| QUD002 | unanswered-question | Raises a question the section never answers |
| QUD003 | open-question-overload | More open questions pending than the reader can hold |
| REF001 | dangling-reference | Refers to something the text never introduced |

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
See [examples/en/brainlint.yaml](examples/en/brainlint.yaml) and
[examples/ru/brainlint.yaml](examples/ru/brainlint.yaml).

```yaml
lang: en                          # en | ru (default en)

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
The [decision-layer comparison](docs/research/decider-comparison.md) measures accuracy by rule.
The [PM decision](https://github.com/kmmbvnr/brainlint/issues/24#issuecomment-7410897357)
records which methods to use or evaluate next.

## Development

```sh
uv run pytest          # offline; any network connection fails the test run
uv run ruff check . && uv run ruff format --check .
```
