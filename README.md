# brainlint

A linter for tutorial and explanatory articles that simulates readers. It reads the text one
sentence at a time, keeps a knowledge state for 2–3 reader personas, and warns where a step is
too large (overload, missing bridge, forgotten concept) or too small (redundant, boring for an
expert). English and Russian.

Status: kickoff. See [the concept](docs/CONCEPT.md) and [the team workflow](docs/WORKFLOW.md).

## Usage

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run brainlint check examples/en/event-loop.md --personas examples/en/personas.yaml
uv run brainlint check examples/ru/hash-table.md --personas examples/ru/personas.yaml --format json
```

`check` splits a `.md` or `.txt` file into sentences (code blocks are skipped, headings start
sections) and runs each sentence through the reader pipeline. Spans are character offsets into
the file. Options:

- `--format text|json`: text prints sentence by sentence with `line:column`; JSON prints sections,
  sentences with spans and extractions, and findings.
- `--lang auto|en|ru`: text language (default: detect from the script).
- `--replay FIXTURE.json`: replay recorded layer responses instead of calling a model, e.g.
  `--replay examples/en/event-loop.replay.json`. Without it, extraction is empty and no
  persona raises a finding: the model and decision backends are not implemented yet.

Exit codes: 0 no findings, 1 findings, 2 error. Persona and fixture formats:
[examples/README.md](examples/README.md).

## Development

```sh
uv run pytest          # offline; network access fails the test run
uv run ruff check . && uv run ruff format --check .
```
