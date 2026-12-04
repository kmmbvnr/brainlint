# Examples

| Language | Article | Personas | Replay fixture |
|---|---|---|---|
| en | [event-loop.md](en/event-loop.md) | [personas.yaml](en/personas.yaml) (novice, target, expert) | [event-loop.replay.json](en/event-loop.replay.json) |
| ru | [hash-table.md](ru/hash-table.md) | [personas.yaml](ru/personas.yaml) (novice, expert) | [hash-table.replay.json](ru/hash-table.replay.json) |

The replay fixtures are **hand-written** (`"recorded_with": {"model": "hand-written"}`). They show
the fixture format and drive the CLI and tests. They are not model output and not calibration data.

## Persona file

A YAML mapping with a `personas` list. Optional top-level keys: `language`, `description`.

```yaml
language: en                      # optional, informational
description: Readers of ...       # optional
personas:
  - id: novice                    # lowercase letters, digits, "_" or "-"; unique in the file
    stereotype: >-                # one line of background
      Learns programming, never thought about concurrency.
    overlay:                      # concept_id -> mastery level, for the article's key concepts
      callback: 0                 # 0 unknown, 1 heard of, 2 operational, 3 automated chunk
      function: 2
    misconceptions:               # optional: statements the reader wrongly believes at the start
      - setTimeout with 0 ms runs the callback immediately.
    load_ceiling: 2               # integer >= 1: max new + cold + bridged elements per step
    informativeness_floor: 0.1    # number >= 0: min information per step
```

- Concept ids are ASCII `snake_case` (`event_loop`, `hash_function`) in every language, so the
  same id can be used for the English and Russian versions of a concept.
- Concepts missing from the overlay start unknown to that persona.
- Unknown keys are errors, so a typo does not silently drop a setting.
- The `load_ceiling` and `informativeness_floor` values in these examples are placeholders
  (`assumption`), not calibrated thresholds (decision D6).

## Replay fixture

```json
{
  "format": "brainlint-replay/1",
  "source": "examples/en/event-loop.md",
  "recorded_with": {"model": "hand-written", "date": "2026-12-04"},
  "extractions": [
    {"text": "The answer is the event loop.",
     "extraction": {"introduced": [{"id": "event_loop", "surface": "the event loop"}],
                    "referenced": [], "missing_bridges": [], "role": "transition",
                    "questions_opened": [], "questions_closed": []}}
  ],
  "decisions": [
    {"text": "In short, the loop runs one task, then all microtasks, then renders.",
     "persona_id": "expert", "decision": {"verdict": "redundant", "note": ""}}
  ]
}
```

- Responses are matched by sentence text (whitespace collapsed), so editing one sentence does
  not invalidate the others. Repeated identical sentences take the recorded responses in order.
- A sentence with no recorded extraction is an error: replay never falls back to a model.
- Decisions are sparse: a sentence with no recorded decision for a persona counts as `ok`.
