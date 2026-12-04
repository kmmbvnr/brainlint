# brainlint: reviewer guide

This guide describes the repository at commit `67cde343bd1da1a0199c5eb6bc4f2ababc0ea57d`. It distinguishes the **current replay-based implementation** from the broader design documented in `docs/CONCEPT.md`.

## What the project does

brainlint is a proposed linter for English and Russian explanatory writing. Its central idea is to read an article sentence by sentence while tracking several reader personas. A finding is relative to a reader: a novice might need a missing explanation, while an expert might find the same passage redundant.

The intended analysis separates:

1. **Extraction:** identify concepts, references, rhetorical roles and questions in each sentence.
2. **Decision:** compare that extraction with each persona’s knowledge and thresholds.
3. **State update:** maintain what each persona knows and remembers as reading proceeds.

This is not a general style checker or a factual-accuracy checker. The planned rules target comprehension issues such as overload, undefined terms, missing bridges and unanswered questions.

## Current status: replay scaffolding, not a working automatic linter

The README describes the project as being at kickoff. The CLI, configuration, document handling, pipeline interfaces, reports and replay path provide an end-to-end framework, but:

- **No built-in rule check is implemented.** The rule IDs are reserved and appear in the registry with `implemented` flags.
- The OpenAI backend is **not implemented**. Do not assume that running brainlint invokes a model or performs live extraction.
- The replay backend uses recorded extractions and rule signals. Those signals can become diagnostics even though the corresponding built-in rules are not implemented.
- The example fixtures are hand-written demonstrations, not model output.

This distinction matters when reviewing the concept document: its state decay, aggregation, post-passes, live calls and calibration requirements are design decisions or planned behavior, not evidence that those features already work.

## Try it

Python 3.12+ and [uv](https://docs.astral.sh/uv/) are required.

```sh
uv sync
uv run brainlint check examples/en/ --config examples/en/brainlint.yaml
uv run brainlint check examples/ru/ --config examples/ru/brainlint.yaml --format json
uv run brainlint check examples/en/event-loop.md \
  --config examples/en/brainlint.yaml --explain
```

The interface follows the sister project Airlint:

```text
brainlint check PATH... [--format text|json] [--config FILE] [--lang ru|en]
                        [--explain] [--stdin-format text|md]
                        [--backend openai|replay] [--fixtures PATH]
```

A path can be a `.txt` or `.md` file, a recursively searched directory, or `-` for stdin. A run uses **one language**: `ru` by default, or `en` via config or `--lang`. Mixed-language directories therefore require separate runs.

Exit codes are `0` for no findings, `1` for findings and `2` for an error. A replay sentence without a matching recording is an error; replay never calls a model.

## How a run is organized

The main execution path is conceptually:

```text
CLI or Python API
  → configuration and persona loading
  → source reading and Markdown masking
  → sections and sentence splitting
  → per-sentence extraction, shared across personas
  → per-persona decision signals and pipeline trace
  → enabled-rule diagnostics and report
```

The modules are divided along those boundaries:

| Area | Files | Reviewer focus |
|---|---|---|
| Entry points | `__main__.py`, `cli.py`, `__init__.py` | CLI behavior, exit codes and public Python API |
| Configuration | `config.py`, `defaults.yaml`, `personas.py` | Merge precedence, validation, persona and concept loading |
| Input | `sources.py`, `splitter.py`, `lang/` | Masking, sentence boundaries, language-specific abbreviations and offsets |
| Analysis | `models.py`, `backends.py`, `pipeline.py`, `linter.py` | Shared data models, backend interfaces, reading order and signal handling |
| Rules | `rules/registry.py` | Reserved rule metadata and whether a check is implemented |
| Output | `diagnostics.py`, `report.py` | Spans, severity, text/JSON reports and explain output |

### Source text and offsets

`SourceText` retains the original text alongside a same-length `lint_text` in which non-prose regions are blanked. Keeping lengths aligned lets diagnostics refer back to the original text.

Markdown handling masks code blocks, HTML comments, YAML front matter, link destinations, URLs and structural markers. Inline code is masked for splitting but retained inside the resulting sentence as read text. Headings start sections and are not sentences; a sentence cannot cross a Markdown block boundary. In plain text, blank lines end paragraphs.

Offsets count Unicode code points in the original decoded text after BOM removal. Lines and columns are 1-based. These details are important when reviewing span or splitter changes.

### Backends and replay

`backends.py` defines two layer interfaces: an **Extractor**, called once per sentence and shared by personas, and a **Decider**, which projects an extraction onto a persona and returns rule signals.

Replay fixtures contain sentence-keyed extractions and signals. Matching collapses whitespace; repeated identical sentences consume their recordings in order. Fixtures can be configured through `llm.fixtures` or `--fixtures`, and paths in config are relative to the config file. See `examples/en/fixtures/` and `examples/ru/fixtures/` for the format.

## Personas, configuration and findings

Packaged defaults live in `src/brainlint/defaults.yaml`. A user config is merged over those defaults, and CLI flags take precedence. Unknown keys and rule IDs are errors.

A persona includes an ID, background stereotype, reading goal, audience designation, concept overlay, misconceptions and pace thresholds. Overlay levels range from `0` (unknown) to `3` (automated chunk). When a shared `concepts` vocabulary is supplied, overlay IDs must belong to it. Exactly one persona is primary.

The reserved rules cover:

| Family | IDs | Intended concern |
|---|---|---|
| Load | `LOD001`–`LOD003` | Overload, missing bridges, undefined terms |
| Memory | `MEM001` | Cold references |
| Relevance | `RED001`, `RED002` | Redundancy and off-goal content |
| Misconceptions | `MIS001` | Unaddressed misconception clashes |
| Questions | `QUD001`–`QUD003` | Unmotivated answers, unanswered questions, too many open questions |
| References | `REF001` | Dangling references |

A diagnostic has the configured rule severity when the primary persona is affected; findings affecting only other personas are `info`. Text output uses `path:line:col: RULE message`. JSON output contains `version`, `diagnostics` and `texts`; affected persona IDs are in `metrics.personas`, while `texts[].summary.personas` holds the divergence matrix.

`--explain` adds a sentence-by-sentence load timeline. For example, `4/2! LOD003` denotes four concepts counted against that persona’s load ceiling of two, with `LOD003` raised; `*` marks the primary persona.

The Python API exposes `check_text`, `analyze_text` and `load_config`. `brainlint.rules.REGISTRY` exposes rule metadata, including implementation status.

## Tests and reference material

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

The test suite is intended to run offline; network access fails the test run. Unit tests cover the API, CLI, configuration, models, personas, pipeline and splitter. `tests/golden/` contains paired English and Russian Markdown cases and YAML expectations, with a README and `check_cases.py`. These cases are reference material for the intended findings; they should not be mistaken for proof that all reserved rules are implemented.

Other useful starting points:

- **`README.md`** — current usage, configuration and implementation status.
- **`docs/CONCEPT.md`** — architecture, rule rationale and decisions log. Use the linked issues and superseding decisions for current design intent.
- **`docs/WORKFLOW.md`** — team workflow and scope/decision process.
- **`docs/METHODOLOGY.md` and `docs/research/`** — research and parameter background. Some thresholds are explicitly assumptions awaiting calibration.
- **`qa/RUBRIC.md` and `qa/reports/concept-review.md`** — QA criteria and accepted concept-review findings.
- **`examples/`** — runnable configurations, sample articles and replay fixtures.
- **`.github/workflows/ci.yml` and `pyproject.toml`** — CI and project/tool configuration.

## Where to pay particular attention in review

1. **Do not conflate replay signals with implemented detection.** A diagnostic can be produced from a fixture for a reserved rule.
2. **Preserve reading order and persona separation.** The design calls for one extraction shared across personas, followed by persona-relative decisions.
3. **Check original-text spans.** Masking, inline code, headings, Unicode and Markdown boundaries can affect both sentences and diagnostic locations.
4. **Treat thresholds as provisional.** The concept calls for calibration against QA cases and real-reader annotations, rather than treating initial numbers as established science.
5. **Check decisions against their status and supersession.** The concept log contains later amendments—for example, the expert-boredom window was changed from three to five sentences.
