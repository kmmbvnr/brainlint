# Airlint: a reviewer’s guide

[Repository snapshot: `0e82956fe4bcc44a1b639ad668623e3794c0007b`](https://github.com/kmmbvnr/airlint/tree/0e82956fe4bcc44a1b639ad668623e3794c0007b)

Airlint is a Python linter for prose meant to be read aloud. It marks passages where a reader might stumble over a word junction, run short of breath, or settle into a repetitive cadence. It checks US English by default and Russian with `--lang ru`. A finding is an invitation to **read the marked passage aloud**, not a grammatical error or a prediction about a particular speaker.

## Start with one finding

From a checkout of the pinned commit, use Python 3.12 or newer and `uv`:

```sh
uv sync
echo "The sixth strict test is over." | uv run airlint check --backend rules -
```

The expected finding starts at column 5 and names both words: `ART001 Hard junction: at least 6 consecutive consonants in “sixth strict”`. The difficulty is at the transition between words, not in the spelling of *sixth* alone. Try “We finished the sixth of the strict tests.” Separating the words clears the warning.

This example exercises pronunciation lookup, a rule decision, and source-location reporting without requiring a speech model. To inspect a longer passage, run `uv run airlint check draft.md --backend rules --explain`. The timeline shows each predicted breath group’s duration and air use. Exit status `1` means the check **completed with findings**; `0` means no findings and `2` means an error.

## How a draft becomes a diagnostic

| Stage | Where to look | What matters in review |
|---|---|---|
| Select readable text | `src/airlint/sources.py`, `rst.py`, `structure.py` | TXT, Markdown, and reStructuredText are inputs, but not everything on the page is spoken. Markdown code is blanked rather than deleted so later offsets do not shift. Headings and list items introduce reading boundaries even without punctuation. The RST reader does not execute directives or follow includes. |
| Build a spoken representation | `src/airlint/lang/`, `phonetics.py` | Both language backends produce paragraphs, sentences, tokens, pauses, syllables, and phonemes. Multiple spoken tokens can share one written span: expanding a time such as `9:05` must not move a warning later in the line. |
| Estimate a reading | `src/airlint/engine.py`, `syntax.py`, language-specific `syntax.py` or `parse.py` and `tts.py` | Speech sounds take time and spend simulated air. Punctuation supplies pauses; syntax can permit a breath where punctuation alone would not. Optional model predictions change the timing evidence and add pitch. |
| Decide what to flag | `src/airlint/linter.py`, `rules/registry.py`, `rules/`, `lang/en/rules.py` | The linter runs enabled checks. A rule ID identifies an editorial concern across languages; the evidence needed to trigger it can be language-specific. |
| Report against the original | `src/airlint/diagnostics.py`, `report.py`, `breath_map.py`, `cli.py` | Text and JSON identify source spans; HTML shows findings in context and SVG shows the breath timeline. Offsets count Unicode code points in the decoded original, with any UTF-8 BOM removed. Lines and columns start at 1. |

The Python API exposes two useful views of the same draft. `airlint.check_text(text)` returns diagnostics; `airlint.analyze_text(text)` exposes breath groups and a reading summary. If a rhythm finding looks wrong, inspect the groups first: an unexpected boundary upstream can change the result even when the rhythm detector is working as designed.

## What the rules measure

| Family | Question | Checks |
|---|---|---|
| **AIR** | Can the phrase be carried comfortably? | `AIR001` flags excessive breath demand; `AIR002` flags a long insertion between a subject and its predicate. |
| **ART** | Which sounds make this passage hard to articulate? | `ART001` checks consonant junctions, `ART002` recurring consonant patterns, and `ART003` stress clashes or long unstressed runs. |
| **RHY** | What repeats across the reading? | `RHY001` looks for a run of short, chopped groups; `RHY002` for excessive pause time; `RHY003` for repeated falling cadences; `RHY004` for groups of nearly equal duration. Dialogue and list modes relax rhythm checks so intentional short lines are not treated like continuous prose. |
| **PRO** | Do successive sentences have unusually similar melodies? | `PRO001` compares predicted pitch contour, pitch range, and sentence duration. Without an active speech model it produces no finding. |

A **breath group** is speech between two simulated refills, not necessarily a sentence or the text between commas. The default tank holds eight seconds of neutral speech. Sounds spend air at different rates, a full stop resets the tank, and some boundaries offer only a partial refill. A group can therefore exhaust its air in less than eight seconds. This distinction matters when reviewing a threshold change: changing tank capacity is not the same as changing the maximum permitted group duration.

## Language, backend, and configuration

**US English** uses pySBD sentence spans, spoken expansions for numerals, and a bundled CMU pronunciation dictionary. A word with unknown pronunciation still contributes estimated time to the breath budget, but that estimate is not evidence of a consonant clash. English articulation checks abstain on guessed or unknown readings; for dictionary variants, a finding must hold across the readings. The base syntax checks recognize delimited modifiers; an explicitly installed spaCy model adds dependency-based checks.

**Russian** uses razdel segmentation, normalization of written forms, contextual stress placement and `ё` restoration, then rule-based grapheme-to-phoneme conversion. Pronunciation at a word boundary matters: a vowelless preposition can belong to the following phonological word. The default dependency parser is spaCy, with Stanza available as an alternative. Russian stress and parser resources may require first-use downloads; consult the [setup guide](docs/guide.md) before an offline review.

Timing is a separate choice from language or parser:

- `--backend rules` forces rule-based durations. Use it to compare changes without the result depending on a locally cached timing model.
- `--backend auto` uses Kokoro for English or Silero for Russian when available, otherwise warns and falls back to rules.
- `--backend tts` requires the matching runtime and model. Use it when testing pitch or model-specific timing: a silent fallback would test the wrong behavior.

For a reproducible report, record the language, mode, configuration, and **effective** backend. JSON exposes `summary.duration_backend`; English also reports `syntax_backend`. Packaged settings live in `src/airlint/defaults.yaml` and `src/airlint/lang/en/defaults.yaml`. A user YAML file can override individual settings, and explicit CLI flags take precedence. Unknown keys and rule IDs are errors.

## Reviewing a change: behavior versus evidence

Start with the [golden cases](tests/golden/cases/) for an observable contract. For example, compare `air001-bureaucratic-no-punctuation.yaml` with `air001-bureaucratic-split.yaml`, then inspect the clause-comma and tight-comma cases. Together they ask a better question than “does a long passage warn?”: **does an edit that gives the reader a plausible breath change the result, without treating every comma as an inhale?** Focused tests under `tests/` cover the engine, language pipelines, CLI, source positions, configuration, and packaging.

Run the development checks from the repository root:

```sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Passing tests establish implemented behavior, not editorial usefulness. For a rule or calibration change, follow the evidence beyond `tests/`:

- [Examples](examples/README.md) pair before-and-after drafts with saved output so a reviewer can read the edit and inspect what changed.
- [QA](qa/README.md) contains the rubric, smoke checks, control passages, gold texts, ratings, and acceptance reports. `qa/llm-baseline/` is a comparison dataset and scoring workflow, not the runtime linter.
- [Research parameters](docs/research/parameters.yaml) and the [literature review](docs/research/literature.md) distinguish published observations from Airlint’s editorial thresholds. `docs/research/spikes/` holds experiments and their outputs; use `src/airlint/` to determine what actually ships.

In particular, do not assume synthetic timing is closer to human timing merely because it comes from a speech model. On 120 independent English recordings, Kokoro found 31 of 45 qualifying punctuation gaps but predicted 31 others readers did not take; mean absolute word-duration error was 89 ms with Kokoro versus 71 ms with rules. The [English acceptance report](qa/reports/224-english-acceptance.md) and [recorded-timing notes](docs/research/english-recorded-timing.md) are useful companions to the tests. A warning that clears on a deliberately difficult example demonstrates a working distinction; how often it helps an editor with an ordinary draft remains a separate question.
