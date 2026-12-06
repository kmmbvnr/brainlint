# brainlint

Find the sentence where a reader may lose the thread of your draft. Brainlint reads one sentence at a time and points to explanations your audience may need earlier.

## Check your draft

From this checkout, use Python 3.12 or later and [uv](https://docs.astral.sh/uv/). Set `OPENAI_API_KEY` in your shell, then run:

```sh
uv run brainlint check article.md
```

No configuration is required. The default profile represents a general reader. Brainlint reads the draft strictly in order using its iterative `Decisions API + gpt-6-luna` decider (`decider: luna`, D28) with bounded lookahead for immediate definitions, returning grounded quotes and minimal edits (pass `--decider code` for the legacy deterministic rule decider). Your API account pays for new requests. Repeating an unchanged check reuses cached responses on disk.

Check Markdown, plain text or reStructuredText. For Russian, add `--lang ru`. To describe what your own audience already knows, run `uv run brainlint init`. If you keep your key in a local `.env` file, use `uv run --env-file .env brainlint check article.md`.

## See what an edit changes

An astronomy passage starts with the conclusion that the Moon always shows Earth the same face. A reader needs one fact first. The Moon spins once in the time it takes to orbit Earth once.

Try the passage without an API key. These commands use recorded OpenAI extractions from two versions of an OpenStax paragraph. The current rules compute the findings on each run. [Source and recording details](qa/samples/published-bridges/README.md)

```sh
sample=qa/samples/published-bridges/en
uv run brainlint check "$sample/deleted.md" --backend replay --fixtures "$sample/deleted.json"
```

The first finding points to the conclusion:

```text
qa/samples/published-bridges/en/deleted.md:3:1: LOD002 [warning] For target readers, check whether the conclusion at “Moon” relies on “The Moon rotates once for each revolution around Earth, keeping the same side oriented toward Earth”. Explain the link or qualify the conclusion.
```

Restore the sentence about spin and orbit just before that conclusion. The edited passage clears the missing-step warning and exits 0:

```sh
uv run brainlint check "$sample/intact.md" --backend replay --fixtures "$sample/intact.json"
```

## Rules

By default, Brainlint enables the rules with measured recall and clean control silence under `decider: luna` (`LOD002`, `LOD003`, `MIS001`, `REF001`, `RED001`). Experimental rules default to `enabled: false` and can be turned on in config with `rules: {ID: {enabled: true}}`.

| Id | Name | Default | What it flags |
|---|---|---|---|
| LOD002 | missing-bridge | enabled | A step that needs an unstated prerequisite or inference |
| LOD003 | undefined-term | enabled | Uses a term the persona does not know as if it were known |
| MIS001 | misconception-clash | enabled | Contradicts the persona's misconception without addressing it |
| REF001 | dangling-reference | enabled | Refers to something the text never introduced: "these things", "the earlier renames" |
| RED001 | redundant | enabled (`info`) | Adds nothing for this persona: empty filler or pure repetition (Stage 3 split from RED002 in #398; default severity lowered to `info` in #403 per #382/#398 decision matrix because narrow-goal controls still retain residual deletion risk — see #403) |
| LOD001 | overload | experimental | Too many new or not-yet-integrated elements in one step |
| MEM001 | cold-reference | experimental | A concept reused after it went cold, without a reminder |
| RED002 | off-goal | experimental | Content irrelevant to the persona's reading goal |
| QUD001 | unmotivated | experimental | Answers a question the reader does not have yet |
| QUD002 | unanswered-question | experimental | Raises a question the text never answers by the end of the section |
| QUD003 | open-question-overload | experimental | More open questions pending than the reader can hold; the reader loses the goal |

Use `--explain` to see suggested edits in reading order. Use `--reader-summary` to see what the simulated reader takes away and which questions remain open. You decide which findings fit your readers.

[CLI, settings and Python API](docs/reference.md) · [How the reader model works](docs/CONCEPT.md)
