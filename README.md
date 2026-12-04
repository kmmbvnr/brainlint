# brainlint

Brainlint helps you find the sentence where a reader may lose the thread of a tutorial. It reads English or Russian one sentence at a time and tracks what the text has explained so far.

Consider a JavaScript tutorial that sets a timer with a delay of zero, then prints a message. The next sentence says:

> This prints "now" first.

A reader who expects the timer to run immediately can see the result and still wonder why it happened.

## Try the example without an API key

From a checkout of this repository, use Python 3.12 or later and uv. The first command installs the dependencies. The check itself runs offline using the example's recorded responses.

```sh
uv sync
uv run brainlint check examples/en/event-loop.md --config examples/en/brainlint.yaml \
  --fixtures examples/en/fixtures/event-loop.json
```

One line of the output refers to the sentence above:

```text
examples/en/event-loop.md:17:1: LOD002 [warning] For target and expert readers, “This” depends on an unstated step: The callback passed to setTimeout runs after the current synchronous code, even when the delay is 0 ms. Supply the missing inference.
```

Open line 17, column 1. The next sentence already explains that the timer waits in the queue. You could keep the original order, or bring the reason forward:

> A delay of zero schedules the timer. JavaScript finishes the current script before it runs the timer callback, so "now" prints first.

You may decide your readers already know this. Each warning is a suggestion to check against your audience. In particular, the word “expert” here names one configured profile. A warning for that profile tells you little about what an actual expert would find difficult.

## Check your own article

Save your draft as `article.md`. Brainlint reads your OpenAI key from a shell environment variable named `OPENAI_API_KEY`. Once you have set it, run:

```sh
uv run brainlint check article.md
```

The default backend sends the article to OpenAI a sentence at a time and bills new requests to your API account. To load the key from a local file, use `uv run --env-file .env brainlint check article.md`. Keep `.env` out of version control.

You can start without a config. Brainlint uses a general reader unless the current directory contains `brainlint.yaml`. To describe your audience, run `uv run brainlint init`. Enter the reader's goal and the concepts they already know. For example, a JavaScript programmer may know what a callback is but still need an explanation of the task queue. You can compare several readers in one check. [English example profile](examples/en/brainlint.yaml) · [Russian example profile](examples/ru/brainlint.yaml)

## Read the report

- Use `--explain` to see the findings in reading order and the suggested edits for each audience.
- Use `--reader-summary` to see what readers may take away and which questions remain open. Add `--explain` for every recorded gap, repair and source quotation. Both views use the same extraction.
- Use `--format json` for diagnostics with paths, lines and columns. The command exits with 0 for a clean run, 1 for findings and 2 for an error.

Brainlint can miss a missing premise or flag a passage that readers understand. The evaluation shows examples of both. [Tutorial evaluation](qa/reports/integrated-extraction-cli.md)

## Inputs, recordings and settings

Pass a Markdown, plain text or reStructuredText file, or a directory to search recursively. For piped input, use `-` and select its format with `--stdin-format md` or `--stdin-format rst`. Brainlint checks one language per run. Add `--lang ru` for Russian.

For a repeatable review, add `--record review.json` when checking an article. To review that version offline, run:

```sh
uv run brainlint check article.md --backend replay --fixtures review.json
```

The recording must cover the sentences you check. After an edit, use the OpenAI backend to extract the new text. It caches responses by model, prompt version and reader context in `~/.cache/brainlint`. Set `BRAINLINT_CACHE` to choose another directory.

Use `BRAINLINT_OFFLINE=1` for a cache-only run. Recovery requires a complete recording of the article. If you have one in the older format, you can select it when a partial newer recording causes a miss:

```sh
BRAINLINT_OFFLINE=1 BRAINLINT_OFFLINE_VERSION=extract-v2 uv run brainlint check article.md
```

Use `extract-v3` to select that version instead. Without a selector, Brainlint looks for the current version first and falls back to the older one on a miss. Each hit must match the full request context.

The reference explains each rule, the Python API and the recording format. Optional checks can add model requests. [Configuration and rule reference](docs/reference.md) · [Default settings](src/brainlint/defaults.yaml) · [Decision-layer comparison](docs/research/decider-comparison.md) · [Decision on optional rules](https://github.com/kmmbvnr/brainlint/issues/24#issuecomment-7410897357)

For the reader model and its assumptions, see the concept and methodology. Contributors can find the test and review process in the team workflow. [Concept](docs/CONCEPT.md) · [Methodology](docs/METHODOLOGY.md) · [Team workflow](docs/WORKFLOW.md) · [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data)
