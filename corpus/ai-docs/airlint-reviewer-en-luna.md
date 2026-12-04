# Airlint: Repository Guide for Reviewers

## 1. What this project does

Airlint is a Python linter for prose that may be difficult to read aloud. It analyzes a draft and reports possible trouble spots: breath groups that run too long, awkward sound sequences, or repetitive timing and intonation.

It supports **US English** by default and **Russian** with `--lang ru`. It is an editorial aid, not a proofreader: a warning is a prompt to read a passage aloud, not a claim that the passage is objectively wrong.

The main entry points are:

- CLI: `airlint check ...`
- Python API: `airlint.check_text(...)` and `airlint.analyze_text(...)`
- Rules registry: `airlint.rules.REGISTRY`

For a quick product overview, start with [`README.md`](README.md). For user-facing behavior and setup details, see [`docs/guide.md`](docs/guide.md).

## 2. How to read the repository

The code and documentation fall into four broad areas:

1. **Runtime package** — `src/airlint/` implements input handling, language processing, timing, rules, and reports.
2. **Tests** — `tests/` checks APIs, CLI behavior, language pipelines, individual rules, and representative expected results.
3. **Evaluation and research** — `qa/` and `docs/research/` contain datasets, human ratings, recorded-pause comparisons, calibration scripts, and research notes.
4. **Project and contributor guidance** — `README.md`, `docs/`, `AGENTS.md`, `pyproject.toml`, and `.github/workflows/`.

A helpful reading order for a new reviewer is:

1. `README.md`
2. `docs/CONCEPT.md` and `docs/METHODOLOGY.md`
3. `docs/WORKFLOW.md` and `AGENTS.md`
4. `docs/guide.md`
5. The relevant pipeline and rule modules under `src/airlint/`
6. Matching tests, golden cases, and QA reports

The repository contains many research artifacts and QA records. They are part of the project’s evidence and development history, but they are not all runtime dependencies or part of the regular user workflow.

## 3. The analysis pipeline

At a high level, Airlint transforms a source document into a reading model and runs rules over that model:

```text
source file
  → readable-text extraction and document structure
  → language-specific segmentation and normalization
  → pronunciation, stress, and phonetic representation
  → optional syntax annotations
  → timing, pauses, and simulated breath groups
  → editorial rules
  → diagnostics and reports
```

The important design constraint is that diagnostics refer to the **original source text**. Offsets are Unicode code-point indices into the decoded text; line and column numbers are 1-based.

### Input and structure

- `sources.py` preserves original text while blanking non-prose regions for analysis. Markdown code, front matter, comments, and structural markers can be excluded without shifting offsets.
- `structure.py` converts document boundaries—such as Markdown paragraphs, list items, and table cells—into reading pauses.
- `rst.py` extracts readable reStructuredText without executing directives or resolving references.

### Language backends

Language-specific processing is behind a backend interface so rules can operate on shared reading data.

- `lang/en/` handles US English segmentation, CMUdict pronunciations, syntax, rule-based editorial checks, and optional Kokoro predictions.
- `lang/ru/` handles Russian segmentation, normalization, stress, grapheme-to-phoneme conversion, parsing, and optional Silero predictions.
- `lang/base.py` defines the shared backend interface; `lang/__init__.py` provides backend lookup.

The common data model is in `phonetics.py`. It represents text as paragraphs and sentences containing tokens and pauses; tokens contain syllables and phonemes. Items carry source offsets. Expanded forms—such as a number spoken as several words—can share the offsets of the original written form.

### Timing and breath groups

`engine.py` implements the rule-based “leaky air tank” model. Phoneme duration and air cost depend on configured values such as phoneme class, stress, and phrase position. Pauses consume time and may refill the simulated tank. The resulting breath groups and timeline feed several rules.

Optional speech-model backends can provide predicted timing and, in supported cases, pitch. They are opt-in or selected through backend configuration; they are not needed for the basic rules-based analysis.

### Rules and output

Rules are registered in `rules/registry.py`. The registry also allows reserved rules to be listed before they are implemented. Implemented rules live mainly in:

- `rules/air.py` — breath-related checks
- `rules/rhy.py` — rhythm checks
- `rules/art.py` — articulation and stress-pattern checks
- `rules/pro.py` — pitch-contour monotony

`linter.py` runs enabled rules against a text. `diagnostics.py` defines findings and source-position mapping; `report.py` and `breath_map.py` produce output formats and visual timelines.

## 4. Rule families

The rule identifiers describe different kinds of possible reading friction:

| Prefix | Focus | Examples |
|---|---|---|
| `AIR` | Breath demand and phrasing | A breath group may exceed the configured limit; a long subject-to-verb insertion may be hard to hold in memory. |
| `RHY` | Rhythm and pauses | A passage may be unusually choppy, pause-heavy, cadence-heavy, or mechanically even. |
| `ART` | Articulation | A word junction may create a dense consonant sequence, repeated onset, or difficult stress pattern. |
| `PRO` | Pitch and intonation | A sequence of sentences may have overly similar predicted pitch contours; this requires an active pitch-capable backend. |

Rule thresholds and other numerical defaults are configuration, not scattered constants. The defaults are in `src/airlint/defaults.yaml` and the English-specific defaults are in `src/airlint/lang/en/defaults.yaml`.

The documentation distinguishes measured evidence from editorial choices. For example, research findings inform breath-duration defaults, but the chosen warning threshold remains a configurable heuristic. See `docs/research/parameters.yaml` for the parameter inventory and supporting notes.

## 5. CLI and public API

The guide documents the full CLI. Typical commands are:

```sh
airlint check draft.md
airlint check draft.md --explain
airlint check draft.md --format json
airlint check --lang ru draft.txt
```

The CLI can report text, JSON, HTML, or SVG output. Its documented exit codes are `0` for no findings, `1` when findings are present, and `2` for an error.

The Python API is intended for embedding the same analysis in other tools:

```python
import airlint

diagnostics = airlint.check_text("The gate is open.")
reading = airlint.analyze_text("She entered the room. Rain fell outside.")
```

`check_text` returns diagnostics. `analyze_text` exposes the reading model, including breath groups and summary data. See `docs/guide.md` for configuration and API details.

## 6. Optional models and external components

The base installation is designed to work with rules-based timing. Optional components add model-backed behavior or parsing:

- English neural timing and pitch use Kokoro.
- Russian neural timing and pitch use Silero.
- Russian stress placement can use RUAccent or Silero stress.
- Syntax analysis can use spaCy; Stanza is also documented for Russian.
- Some English pronunciation and segmentation resources are bundled or installed as dependencies.

Model setup and offline behavior are documented in the guide. In particular, model downloads use an explicit cache and are not intended to happen silently during ordinary checks. Review dependency and model changes carefully for size, licensing, download behavior, and reproducibility.

## 7. Tests, QA, and research

### Tests

`tests/` includes:

- unit and integration coverage for rules, configuration, CLI, APIs, and source handling;
- language-pipeline tests for English and Russian;
- golden cases under `tests/golden/`, which pair representative inputs with expected outcomes.

When changing a rule, inspect both its implementation and its focused tests or golden cases. When changing offsets, parsing, document extraction, or normalization, also consider tests for source positions and line/column mapping.

### QA and evaluation

`qa/` contains material for evaluating behavior beyond ordinary unit tests:

- acceptance rubrics and smoke-test guidance;
- control texts and human-rated material;
- evaluation and scoring scripts;
- stored baselines and measurements;
- reports on specific rule families, languages, and calibration runs.

These assets are especially relevant when a change alters thresholds, model behavior, or the balance between missed warnings and false positives. Read the protocol or report associated with a dataset before interpreting its scores.

### Research

`docs/research/` documents the evidence, assumptions, and experiments behind timing, phrasing, articulation, and rhythm. The `spikes/` subdirectory contains exploratory scripts, sample inputs, model comparisons, and recorded outputs. Treat these as research artifacts unless a document or code path explicitly connects them to runtime behavior.

The `docs/marketing/` directory contains draft outreach and promotional materials; it is not part of the implementation or evaluation pipeline.

## 8. Development and CI

The project requires Python 3.12 or newer. The repository uses `uv` for local environment management and includes `uv.lock` for dependency resolution.

The guide lists the standard checks:

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

CI configuration is in `.github/workflows/ci.yml`; the demo workflow is in `.github/workflows/demo.yml`. Check the workflow files for the exact commands and triggers used at this commit.

Before making changes, read `AGENTS.md` and `docs/WORKFLOW.md` for repository-specific working conventions. `docs/CONCEPT.md` and `docs/METHODOLOGY.md` explain the intended product and analytical approach; use them to distinguish a deliberate design choice from an implementation defect.

## 9. Reviewer checklist

When reviewing a change, consider the following:

- **Scope:** Is this a runtime change, a rule change, a documentation update, or an experiment?
- **Source fidelity:** Do diagnostics still point to the correct original text after normalization, expansion, or document filtering?
- **Language boundaries:** Does a shared change preserve both English and Russian behavior? Is language-specific logic kept in its backend where appropriate?
- **Configuration:** Are defaults and thresholds configured consistently? Are invalid or unknown settings rejected as documented?
- **Model behavior:** Does the change preserve offline operation and make model requirements clear?
- **Evidence:** Is a threshold or claimed improvement supported by relevant tests, controls, or evaluation reports?
- **False positives:** Could the rule flag acceptable prose, dialogue, lists, or literary forms? Are abstention cases handled appropriately?
- **Output compatibility:** Are CLI exit codes, diagnostic fields, and report formats still consistent?
- **Tests:** Do focused tests and golden cases cover the changed behavior, including relevant edge cases?

## 10. Repository map

| Path | Purpose |
|---|---|
| `src/airlint/` | Runtime package |
| `src/airlint/lang/` | Shared language interface and English/Russian implementations |
| `src/airlint/rules/` | Built-in checks and registry |
| `tests/` | Automated tests and golden cases |
| `qa/` | Acceptance data, scoring tools, ratings, and reports |
| `docs/research/` | Methodology, evidence, calibration, and exploratory experiments |
| `docs/marketing/` | Draft communications and promotional content |
| `examples/` | Demonstrations and before/after samples |
| `.github/workflows/` | CI and demo automation |
| `pyproject.toml`, `uv.lock` | Project metadata and locked dependencies |
