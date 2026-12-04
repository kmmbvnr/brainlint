# Golden reference cases

Short original passages that define what brainlint must flag and must leave alone, for which
reader. All texts were written for this repository by QA (issue #4) and are original; no
third-party text is included.

Each case is a pair:

- `<id>.md` — the passage, as an author would feed it to `brainlint check`;
- `<id>.yaml` — personas, the case's key concepts, and the expected verdict for every sentence and
  every persona, with a one-line reason.

`<id>` is `<lang>-<NN>-<phenomenon>`, for example `en-03-cold-reference`.

## Cases

| Case | Kind | What it tests |
|---|---|---|
| `en-01-overload` | target | five async concepts in one sentence |
| `en-02-missing-bridge` | target | "therefore" over an unstated step (Git history is local) |
| `en-03-cold-reference` | target | "the same key" eight sentences after the only mention |
| `en-04-filler` | target + control | throat-clearing, an immediate weaker paraphrase; the example must not fire |
| `en-05-reverse-cohesion` | target + control | novice-friendly bridges that bore a DBA; the analogy must not fire for the novice |
| `en-06-misconception` | target | `const` object mutated without a word about it |
| `en-07-example-after-dense` | control | dense definition followed by a worked example |
| `ru-01-overload` | target | TLS handshake in one sentence |
| `ru-02-missing-bridge` | target | Dockerfile order without the layer-cache step |
| `ru-03-filler` | target | «вода»: opening clichés and a pseudo-recap that says nothing |
| `ru-04-unmotivated` | target + control | CORS mechanism before the question; the late question must not fire |
| `ru-05-misconception` | target | READ COMMITTED vs "a transaction is a snapshot", only the middle persona clashes |
| `ru-06-recap` | control | recap after a long section, under a heading |
| `ru-07-question-first` | control | the same CORS content as `ru-04`, reordered question-first |

`ru-04` and `ru-07` are a pair: same personas, same facts, different order. The tool must flag the
first and not the second.

## YAML format

```yaml
id: en-01-overload
language: en                 # en | ru
text: en-01-overload.md      # the passage, relative to this file
phenomenon: overload         # main phenomenon under test
kind: target                 # target: something must fire | control: something must not fire
summary: >
  One paragraph: what the case is about and what a correct tool does.

concepts:                    # key concepts of the case: id -> human label
  event_loop: event loop

personas:                    # same fields as the persona file (#3)
  - id: novice               # novice | target | expert in every case
    stereotype: "One line of background."
    overlay:                 # concept id -> level before reading
      event_loop: 0          # 0 unknown, 1 heard of, 2 operational, 3 automated chunk
    misconceptions:          # statements the reader wrongly believes at the start
      - "..."
    load_ceiling: 2          # assumption, see below
    informativeness_floor: 1 # assumption, see below

sentences:
  - n: 1                     # 1-based, reading order, headings excluded
    text: "Exact sentence text as in the .md, inline code included."
    role: motivation         # expected rhetorical role (see Roles)
    expect:                  # one entry per persona id
      novice: {verdict: ok, strict: hard, why: "One-line reason."}
      target: {verdict: overload, strict: hard, why: "...", alternatives: [missing_bridge]}
      expert: {verdict: redundant, strict: soft, window: [1, 5], why: "..."}
```

### Verdicts

The verdict is what the **author should see after window aggregation**, not the raw per-sentence
signal. A dense sentence followed by an example may produce a raw "complex" signal, but the expected
verdict is `ok` because no warning should reach the author.

| Verdict | Meaning for this persona at this sentence |
|---|---|
| `ok` | no finding |
| `overload` | too many new or not-yet-connected elements at once |
| `missing_bridge` | the sentence depends on a step the text did not give and this reader cannot supply |
| `cold_reference` | refers to a concept introduced long ago that this reader has likely lost |
| `redundant` | the reader learns nothing and the sentence does not help them keep their bearings (filler, empty paraphrase, or below this persona's informativeness floor) |
| `misconception_clash` | contradicts something this reader wrongly believes, and the text does not address it |
| `unmotivated` | answers a question the reader does not have yet |

The concept groups "too complex / missing bridge" as one decision; the cases keep them apart because
the fixes differ (see `qa/reports/concept-review.md`, finding 1).

### Strictness

- `hard`: a regression test should fail on mismatch. For `ok`, no finding of any code for this
  persona on this sentence. For any other verdict, a finding with this code (or one of
  `alternatives`) for this persona on this sentence or inside `window`.
- `soft`: debatable (see `qa/RUBRIC.md`). Report a mismatch for QA review but do not fail the test.
  The `why` gives the reading behind the expected verdict.

### Windows

`window: [a, b]` marks a finding that may land on any sentence `a..b`. Every sentence inside the
window repeats the same verdict and window, and the checker treats them as **one** expectation:
satisfied if at least one finding with that code for that persona lands in `a..b`; further findings
with the same code inside the window are not failures. Use it for window-level findings (an expert
bored by a whole section) and for warnings the aggregator may anchor on the cause or on the effect.

### Personas

Every case has three personas with the ids `novice`, `target` and `expert`, so results line up with
the divergence view. The stereotypes and overlays are per case because the topic changes.
`load_ceiling` and `informativeness_floor` follow the persona fields in #3. Their values are
**assumptions** (D6) and the expected verdicts do not depend on them: the verdicts come from reading
the passage as the persona. When the tool's thresholds and the cases disagree, the cases win unless
QA and research agree to change the case.

### Roles

`role` is the rhetorical role QA expects extraction to return. It uses the concept's roles
(`definition`, `mechanism`, `example`, `analogy`, `recap`, `transition`, `open_question`, `filler`)
plus four roles the cases needed and the concept lacks (proposed in the concept review, finding 9):
`instruction` (a step the reader performs), `claim` (a consequence or assertion, often after
"therefore"), `paraphrase` (restates the previous sentence) and `motivation` (sets up why the topic
matters with concrete content). Treat `role` as a soft expectation for extraction tests.

### Sentence text

`text` repeats each sentence exactly as in the `.md` so the expectations survive splitter changes.
Headings are not sentences; they start sections. Splitter traps the cases contain on purpose:
inline code with dots and semicolons (`settings.timeout = 5000;`), the dash in "Диффи — Хеллмана",
and a heading (`## Итог`) right before a recap.
