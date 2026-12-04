# Airlint: repository guide for reviewers

This guide describes Airlint at commit `0e82956fe4bcc44a1b639ad668623e3794c0007b`. It is based on the supplied file tree, README, user guide, and module docstrings; consult the implementation and tests when reviewing exact behavior.

## What Airlint does

Airlint is a Python prose linter for text intended to be read aloud. It estimates where a reader might run short of breath, stumble over articulation, or encounter repetitive rhythm. Its findings are **editorial prompts**, not proof that a passage is difficult for every speaker.

US English is the default; Russian is selected with `--lang ru`. Inputs include plain text, Markdown, and reStructuredText. The command-line interface emits text, JSON, HTML, or SVG; a Python API exposes diagnostics and the simulated reading.

The design combines language-specific pronunciation and syntax with a language-independent speech and breath model. Optional synthetic-voice predictors provide timing and pitch; they do not establish how a human will actually read a passage.

## Start here

| Path | Why read it |
|---|---|
| [`README.md`](README.md) | Product overview, example, and scientific motivation |
| [`docs/guide.md`](docs/guide.md) | Installation, CLI and API, rules, configuration, and language-specific behavior |
| [`docs/CONCEPT.md`](docs/CONCEPT.md) | Project design |
| [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) | Methodology |
| [`src/airlint/`](src/airlint/) | Implementation |
| [`tests/`](tests/) | Unit, integration, packaging, CLI, and golden tests |
| [`qa/`](qa/) | Evaluation corpus, controls, ratings, and reports |
| [`docs/research/`](docs/research/) | Evidence, parameter assumptions, calibration, and experiments |
| [`examples/`](examples/) | Before-and-after samples and visualizations |

`docs/marketing/` contains outreach and marketing drafts, rather than the runtime implementation. The many cached word files under `docs/research/spikes/.wikt_cache/` and LLM result files under `qa/llm-baseline/runs/` are research artifacts, not separate application modules.

## Try it

Python 3.12 or newer is required. From a source checkout:

```sh
uv sync
echo "The sixth strict test is over." | uv run airlint check -
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

The example produces an `ART001` warning for the consonant junction “sixth strict.” Findings cause exit code `1`; no findings return `0`, and errors return `2`.

Some useful review commands:

```sh
uv run airlint check draft.md --backend rules --explain
uv run airlint check draft.md --format json
uv run airlint check --lang ru draft.txt
uv run airlint check docs/ --format html > report.html
```

Use `--backend rules` for a run that does not depend on a speech model. See the guide before running Russian analysis or optional neural backends: models may need to be installed or downloaded.

## Runtime architecture

A useful mental model is:

```text
input file / stdin
  → readable source and document boundaries
  → language-specific segmentation and pronunciation
  → optional syntax and synthetic timing/pitch
  → air-tank simulation and breath groups
  → enabled diagnostic rules
  → text, JSON, HTML, SVG, or Python results
```

### 1. Source handling

[`sources.py`](src/airlint/sources.py) retains the original text alongside a same-length linting representation. Non-prose regions are blanked rather than removed, preserving offsets. [`rst.py`](src/airlint/rst.py) extracts readable reStructuredText without executing directives or following includes.

[`structure.py`](src/airlint/structure.py) turns document boundaries into pauses. For example, Markdown headings and paragraphs end with a full breath reset, while list items and table cells act like sentence endings. Code and other non-readable regions are skipped.

**Review invariant:** diagnostic offsets refer to the original decoded text, not normalized speech. Offsets count Unicode code points after removal of a UTF-8 BOM; line and column numbers are 1-based. Editors using UTF-16 columns can differ after emoji.

### 2. Language front ends

[`lang/base.py`](src/airlint/lang/base.py) defines the language backend interface. Shared phonetic data structures live in [`phonetics.py`](src/airlint/phonetics.py):

```text
Text → Paragraph → Sentence → Token or Pause
Token → Syllable → Phoneme
```

Written forms that expand into multiple spoken words can produce multiple tokens sharing the same source span.

- **English** ([`lang/en/`](src/airlint/lang/en/)) uses pySBD segmentation, numeral expansion, and a bundled CMU pronunciation dictionary. Pronunciation variants and unknown words are handled conservatively: articulation checks abstain on guessed or unknown readings and require support across dictionary variants. An explicitly installed spaCy model can add dependency-based syntax.
- **Russian** ([`lang/ru/`](src/airlint/lang/ru/)) uses razdel segmentation, normalization, stress placement, and rule-based grapheme-to-phoneme conversion. spaCy is the default parser; Stanza is optional. Its G2P output is an approximation for timing and articulation, not a dictionary transcription.

### 3. Timing, syntax, and breath simulation

[`engine.py`](src/airlint/engine.py) implements the “leaky air tank.” Phoneme durations and airflow costs consume a configurable tank; pauses can refill it. A breath group is speech between refills. If the tank runs dry, the simulator records an overflow and refills at that point.

The defaults use an eight-second neutral-speech tank and an eight-second warning threshold. A passage can exhaust the tank earlier because phonemes have different air costs or because the group starts with a partial refill. [`syntax.py`](src/airlint/syntax.py) can add eligible breath opportunities at clause or subject boundaries; `--no-syntax` disables syntax-aware behavior.

Timing backends are selected with `--backend auto|rules|tts`:

- **`rules`** uses pronunciation-based estimates.
- **`auto`** uses the matching cached neural model when available and otherwise warns and falls back to rules.
- **`tts`** requires a working model and errors if it is unavailable.

English TTS uses Kokoro; Russian TTS uses Silero. These provide synthetic timing and pitch predictions. `PRO001` needs an active TTS backend; it has no pitch evidence under rules timing. Model setup, caching, offline behavior, and download commands are documented in [`docs/guide.md`](docs/guide.md).

### 4. Rules and reporting

[`linter.py`](src/airlint/linter.py) runs enabled rules. [`rules/registry.py`](src/airlint/rules/registry.py) holds rule metadata and checks; reserved rules can appear in the registry without producing findings. [`diagnostics.py`](src/airlint/diagnostics.py) defines diagnostics and position mapping, while [`report.py`](src/airlint/report.py) and [`breath_map.py`](src/airlint/breath_map.py) support output and visualization.

| Family | Rules | Purpose |
|---|---|---|
| **AIR** | `AIR001`, `AIR002` | Breath overflow and long subject-to-predicate insertion |
| **RHY** | `RHY001`–`RHY004` | Telegraphic rhythm, excessive pauses, repeated falls, and near-equal breath groups |
| **ART** | `ART001`–`ART003` | Difficult consonant junctions, repetition, and stress rhythm |
| **PRO** | `PRO001` | Similar pitch melody across sentences, with TTS |

Thresholds and behavior differ by language and sometimes by mode. Dialogue and list modes relax rhythm checks. The rule table and detailed defaults are in [`docs/guide.md`](docs/guide.md); packaged configuration begins at [`defaults.yaml`](src/airlint/defaults.yaml), with English-specific defaults under [`lang/en/`](src/airlint/lang/en/).

## Interfaces and configuration

The CLI entry point is [`cli.py`](src/airlint/cli.py); `python -m airlint` is supported by [`__main__.py`](src/airlint/__main__.py). `airlint check` accepts files, recursively searched directories, or `-` for stdin. `--explain` prints a breath timeline.

The public Python interface is described in [`__init__.py`](src/airlint/__init__.py):

```python
import airlint

diagnostics = airlint.check_text("The gate is open.")
reading = airlint.analyze_text("She entered the room. Rain fell outside.")

for group in reading.breath_groups:
    print(group.duration, group.air_used)
```

[`config.py`](src/airlint/config.py) merges packaged YAML defaults with an optional user file. CLI flags override file settings; unknown configuration keys and rule IDs are errors. Rule-specific configuration can change severity, parameters, or whether a rule is enabled.

## Tests, evaluation, and evidence

The repository distinguishes implementation tests from editorial evaluation:

- **`tests/test_*.py`** cover individual components and integrations, including APIs, CLI, configuration, source handling, language pipelines, TTS, packaging, and rules.
- **`tests/golden/`** contains named YAML cases for expected findings and non-findings. These are especially useful when changing rule behavior.
- **`qa/user-texts/` and `qa/controls/`** provide broader texts and controls. `qa/gold/` contains annotated material; `qa/ratings/` and `qa/reports/` record evaluations.
- **`qa/controls/english/`** includes an English evaluation protocol, human texts, scoring scripts, and acceptance data. See [`qa/reports/224-english-acceptance.md`](qa/reports/224-english-acceptance.md).
- **`docs/research/`** contains literature, parameter tables, calibration notes, and spikes. [`parameters.yaml`](docs/research/parameters.yaml) records assumptions; [`literature.md`](docs/research/literature.md) documents supporting evidence.
- **`.github/workflows/`** contains CI and demo workflows. Inspect [`ci.yml`](.github/workflows/ci.yml) for the authoritative automated checks.

The README notes that English evaluation found warnings in deliberately difficult passages that cleared after revision, but usefulness across ordinary drafts remains an open question. Treat thresholds as model and editorial choices, not universal measurements of readability.

## Review checklist

When reviewing a change, consider:

1. **Source fidelity:** Do findings still point to the correct original spans after markup removal, normalization, or expansion?
2. **Language separation:** Is language-specific behavior in the appropriate backend, and does a shared change affect both English and Russian?
3. **Backend behavior:** Are rules, auto fallback, and required-TTS behavior distinct and observable? Does a pitch-dependent rule abstain without pitch?
4. **Breath semantics:** Are pause duration, refill, optional syntax breaths, and overflow behavior preserved?
5. **False positives and abstention:** Are control cases and ambiguous or unknown pronunciations handled conservatively?
6. **Compatibility:** Are CLI exit codes, JSON fields, public API behavior, and configuration validation preserved?
7. **Evidence:** Does a threshold change include suitable tests and, where relevant, a QA or research rationale?

For contributor procedures and project-specific instructions, read [`AGENTS.md`](AGENTS.md) and [`docs/WORKFLOW.md`](docs/WORKFLOW.md) before making changes.
