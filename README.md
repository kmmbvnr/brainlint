# brainlint

A linter for tutorial and explanatory articles that simulates readers. It reads the text one
sentence at a time, keeps a knowledge state for 2–3 reader personas, and warns where a step is
too large (overload, missing bridge, forgotten concept) or too small (redundant, boring for an
expert). English and Russian.

Status: kickoff. See [the concept](docs/CONCEPT.md) and [the team workflow](docs/WORKFLOW.md).

## Usage

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/). The interface mirrors
[Airlint](https://github.com/kmmbvnr/airlint): the same `check` command, config merge, output formats and
exit codes; only the analysis and the rules differ.

```sh
uv sync
uv run brainlint check examples/en/ --config examples/en/brainlint.yaml
uv run brainlint check examples/ru/ --config examples/ru/brainlint.yaml --format json
uv run brainlint check examples/en/event-loop.md --config examples/en/brainlint.yaml --explain
```

One language per run (D19, as Airlint): `lang` comes from the config or `--lang` (default `en`),
so a directory with English and Russian texts needs two runs.

```text
brainlint check PATH... [--format text|json] [--config FILE] [--lang ru|en] [--explain]
                        [--stdin-format text|md] [--backend openai|replay] [--fixtures PATH]
```

- `PATH` is a `.txt` or `.md` file, a directory (searched recursively; dot-directories,
  `node_modules`, `__pycache__`, `venv`, `_build` and `_sources` are skipped) or `-` for stdin.
- Markdown: code blocks, inline code, HTML comments, YAML front matter, link destinations and
  URLs are masked as in Airlint. Headings start sections and are not sentences. Inline code stays
  in the sentence. Offsets are code points into the original file (BOM removed); lines and
  columns are 1-based.
- Text output: `path:line:col: RULE message`. JSON: `{version, diagnostics, texts}`, where each
  diagnostic has `rule_id, severity, message, path, start, end, line, column, end_line,
  end_column, metrics`. The affected personas are in `metrics.personas` and named in the
  message. `texts[].summary.personas` holds the divergence matrix: rule ids per persona for each
  sentence with a finding.
- `--explain` prints a load timeline before the findings: one line per sentence, one column per
  persona. A cell such as `4/2! LOD003` means 4 concepts in the step that this persona knows at
  level 0-1, against a load ceiling of 2, and rule LOD003 raised. `*` marks the primary persona.
- Exit codes: 0 no findings, 1 findings, 2 error.
- `--backend openai` is not implemented yet (#5). `--backend replay` replays recorded responses
  from `llm.fixtures` or `--fixtures`. A sentence without a recording is an error; replay never
  calls a model.

Python API: `brainlint.check_text(text, lang=..., config=...)` returns a list of `Diagnostic`.
`brainlint.analyze_text(...)` returns the per-sentence, per-persona trace.
`brainlint.load_config(path, overrides=...)` loads a config, and `brainlint.rules.REGISTRY` lists
the rules with their `implemented` flag.

## Rules

All rule ids are reserved; no built-in check is implemented yet. Signals recorded in replay
fixtures become diagnostics, so the output format can be exercised end to end.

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
- Severity (D17): a diagnostic has the rule's severity when the primary persona is affected,
  and `info` otherwise.
- The same loader reads QA's golden cases (`tests/golden/*.yaml`): their `concepts`
  (`id: label`) and `personas` (plain-string misconceptions).

### Replay fixtures

```json
{
  "format": "brainlint-replay/1",
  "source": "examples/en/event-loop.md",
  "recorded_with": {"model": "hand-written", "date": "2026-12-04"},
  "extractions": [
    {"text": "The answer is the event loop.",
     "extraction": {"introduced": [{"id": "event_loop", "surface": "the event loop"}],
                    "role": "transition"}}
  ],
  "signals": [
    {"text": "In short, the loop runs one task, then all microtasks, then renders.",
     "persona_id": "expert", "rule_id": "RED001", "note": ""}
  ]
}
```

Responses are matched by sentence text with whitespace collapsed, so editing one sentence leaves
the other recordings valid. Repeated identical sentences take their recordings in order. The
fixtures in `examples/*/fixtures/` are hand-written to show the format; they are not model output.

## Development

```sh
uv run pytest          # offline; any network connection fails the test run
uv run ruff check . && uv run ruff format --check .
```
