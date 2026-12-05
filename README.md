# brainlint

Find the sentence where a reader may lose the thread of your draft. Brainlint reads one sentence at a time and points to explanations your audience may need earlier.

## Check your draft

From this checkout, use Python 3.12 or later and [uv](https://docs.astral.sh/uv/). Set `OPENAI_API_KEY` in your shell, then run:

```sh
uv run brainlint check article.md
```

No configuration is required. The default profile represents a general reader. Brainlint sends the draft to OpenAI a sentence at a time. Your API account pays for new requests. Repeating an unchanged check can reuse cached responses.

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

By default, Brainlint runs the rules with measured helpful findings (`LOD002`, `LOD003`, `MIS001`). Experimental rules (`LOD001`, `MEM001`, `RED001`, `RED002`, `QUD001`, `QUD002`, `QUD003`, `REF001`) are off by default and can be opted into in your config with `rules: {ID: {enabled: true}}`.

Use `--explain` to see suggested edits in reading order. Use `--reader-summary` to see what the simulated reader takes away and which questions remain open. You decide which findings fit your readers.

[CLI, settings and Python API](docs/reference.md) · [How the reader model works](docs/CONCEPT.md)
