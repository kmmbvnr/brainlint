# Golden reference cases

Short original passages that define what brainlint must flag and must leave alone, for which
reader. All texts were written for this repository by QA (issues #4 and #8) and are original; no
third-party text is included.

Each case is a pair:

- `<id>.md` — the passage, as an author would feed it to `brainlint check`;
- `<id>.yaml` — personas, the case's key concepts, and the expected verdict for every sentence and
  every persona, with a one-line reason.

`<id>` is `<lang>-<NN>-<phenomenon>`, for example `en-03-cold-reference`.

Check the files after editing (structure only; it does not run brainlint):

```sh
uv run --with pyyaml python tests/golden/check_cases.py
```

## Cases

| Case | Rule | Kind | What it tests |
|---|---|---|---|
| `en-01-overload` | LOD001 | target | five async concepts in one sentence |
| `en-02-missing-bridge` | LOD002 | target | "therefore" over an unstated step (Git history is local) |
| `en-03-cold-reference` | MEM001 | target | "the same key" eight sentences after the only mention |
| `en-04-filler` | RED001 | target + control | throat-clearing, an immediate weaker paraphrase; the example must not fire |
| `en-05-reverse-cohesion` | RED001 | target + control | novice-friendly bridges that bore a DBA; the analogy must not fire for the novice |
| `en-06-misconception` | MIS001 | target | `const` object mutated without a word about it |
| `en-07-example-after-dense` | LOD001 | control | dense definition followed by a worked example |
| `ru-01-overload` | LOD001 | target | TLS handshake in one sentence |
| `ru-02-missing-bridge` | LOD002 | target | Dockerfile order without the layer-cache step |
| `ru-03-filler` | RED001 | target | «вода»: opening clichés and a pseudo-recap that says nothing |
| `ru-04-unmotivated` | QUD001 | target + control | CORS mechanism before the question; the late question must not fire |
| `ru-05-misconception` | MIS001 | target | READ COMMITTED vs "a transaction is a snapshot", only the middle persona clashes; one soft LOD003 |
| `ru-06-recap` | RED001 | control | recap after a long section, under a heading |
| `ru-07-question-first` | QUD001 | control | the same CORS content as `ru-04`, reordered question-first |
| `en-08-unmotivated` | QUD001 | target | write-ahead-log mechanism three sentences before the question |
| `en-09-question-first` | QUD001 | control | the same WAL facts as `en-08`, question-first |
| `en-10-question-heading` | QUD001 | control | the heading is the question; the mechanism must not fire (D18) |
| `ru-08-cold-reference` | MEM001 | target | «этой таблицей» eight sentences after `schema_migrations` |
| `ru-09-reverse-cohesion` | RED001 | target + control | DNS for beginners: window RED001 for the expert only, never on the analogy |
| `ru-10-code-block` | MIS001 | target | the surprise lives in a code block; MIS001 anchors on the next prose sentence (D18) |

Issue #8 adds ten original cases about recovering a file. English and Russian cases 11 test
an unidentified badge and a card introduced two sentences earlier (REF001). Cases 12 compare
a branding detour with a useful preview aside (RED002). Cases 13 test unfamiliar recovery
terms (LOD003). Cases 14 leave the destination question open at section end (QUD002).
Cases 15 compare four simultaneously open questions with four opened and closed in turn
(QUD003). For these short passages the informativeness floor is zero to isolate the target
rule. The open-question limit of three is the D21 assumption.

`ru-04` and `ru-07` are a pair: same personas, same facts, different order. The tool must flag the
first and not the second.

## YAML format

```yaml
id: en-01-overload
language: en                 # en | ru
text: en-01-overload.md      # the passage, relative to this file
phenomenon: LOD001           # rule id of the main phenomenon under test
kind: target                 # target: something must fire | control: something must not fire
summary: >
  One paragraph: what the case is about and what a correct tool does.

concepts:                    # key concepts of the case (D11)
  event_loop: {label: "event loop"}
  await: {label: "await keyword", aliases: ["`await`"]}   # aliases are optional

personas:                    # same fields as the persona file (#3)
  - id: novice               # novice | target | expert in every case
    stereotype: "One line of background."
    goal: "What the reader is reading for (D9)."
    overlay:                 # concept id -> level before reading
      event_loop: 0          # 0 unknown, 1 heard of, 2 operational, 3 automated chunk
    misconceptions:          # what the reader wrongly believes at the start (D11)
      - {id: locals_die_on_return, text: "..."}
    load_ceiling: 2          # assumption, see below
    informativeness_floor: 1 # assumption, see below
  - id: target
    audience: primary        # exactly one persona, always target here (D17)
    # ... same fields
  - id: expert
    # ... same fields

sentences:
  - n: 1                     # 1-based, reading order, headings excluded
    text: "Exact sentence text as in the .md, inline code included."
    role: motivation         # expected rhetorical role (see Roles)
    expect:                  # one entry per persona id
      novice: {verdict: ok, strict: hard, why: "One-line reason."}
      target: {verdict: LOD001, strict: hard, why: "...", alternatives: [LOD002]}
      expert: {verdict: RED001, strict: soft, window: [1, 5], why: "..."}
```

### Verdicts

The verdict is what the **author should see after window aggregation**, not the raw per-sentence
signal. A dense sentence followed by an example may produce a raw "complex" signal, but the expected
verdict is `ok` because no warning should reach the author.

A verdict is `ok` or a rule id (D8; the names in brackets are the D7 names):

| Verdict | Meaning for this persona at this sentence |
|---|---|
| `ok` | no finding |
| `LOD001` (overload) | the concepts introduced or used in this step exceed the persona's load ceiling |
| `LOD002` (missing-bridge) | the sentence depends on a step the text did not give and this reader cannot supply |
| `LOD003` (undefined-term) | one concept at level 0–1 is used as known without being introduced (D14) |
| `MEM001` (cold-reference) | refers to a concept the text taught long ago, by a bare or unnamed reference |
| `RED001` (redundant) | filler, an empty paraphrase, or (window-level only) below the persona's informativeness floor (D16) |
| `MIS001` (misconception-clash) | contradicts something this reader wrongly believes, and the text does not address it |
| `QUD001` (unmotivated) | answers a question the reader does not have yet |
| `REF001` | definite reference without an identifiable antecedent |
| `RED002` | material outside this reader’s goal |
| `QUD002` | question still unanswered at the end of an eligible section |
| `QUD003` | first sentence pushing the open-question count over the limit |

### Matching brainlint output

brainlint reports one diagnostic per rule and span, with the affected personas in
`metrics.personas` (D8). An expectation for persona P on sentence N is met by a diagnostic whose
`rule_id` is the verdict (or one of `alternatives`), whose `metrics.personas` contains P, and whose
span overlaps sentence N (or, with `window`, any sentence of the window). Severity is not part of the
expectation: findings for the `audience: primary` persona are warnings and the others are `info`
(D17).

Headings and fenced code blocks are read text but never sentences or anchors (D18). A diagnostic
whose span lies inside a heading or a code block is always a failure. A finding caused by a code
block is expected on the first prose sentence after it (`ru-10-code-block`), and one motivated by a
question-heading must not appear at all (`en-10-question-heading`).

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
the divergence view. `target` is always `audience: primary`. The stereotypes, goals and overlays are
per case because the topic changes. An overlay level must agree with the stereotype: a concept the
reader uses every day is at least 2, even if they misunderstand it (the misunderstanding goes into
`misconceptions`). `load_ceiling` and `informativeness_floor` follow the persona fields in #3. Their values are
**assumptions** (D6) and the expected verdicts do not depend on them: the verdicts come from reading
the passage as the persona. When the tool's thresholds and the cases disagree, the cases win unless
QA and research agree to change the case.

### Roles

`role` is the rhetorical role QA expects extraction to return: the concept's roles
(`definition`, `mechanism`, `example`, `analogy`, `recap`, `transition`, `open_question`, `filler`)
plus the four added by D12: `instruction` (a step the reader performs), `claim` (a consequence or
assertion, often after "therefore"), `paraphrase` (restates the previous sentence) and `motivation`
(sets up why the topic matters with concrete content). Treat `role` as a soft expectation for
extraction tests.

### Concepts, aliases and misconceptions

`concepts` is the vocabulary extraction maps references to (D11): the id, a `label` and optional
`aliases` (other names, inflected forms, header names). An alias makes a reference `named: true`.
Some names are deliberately **not** aliases: in `en-03` a bare "key" is not an alias of
`idempotency_key`, because MEM001 there depends on the reference being unnamed.

Misconception ids are shared across personas: the same id in two personas must have the same text.
The union of all personas' misconceptions is the watch list given to extraction (D11).

### Sentence text

`text` repeats each sentence exactly as in the `.md` so the expectations survive splitter changes.
Headings and fenced code blocks are not sentences, and `text` never comes from them;
`check_cases.py` skips both when it looks for the sentence text. Splitter traps the cases contain on
purpose: inline code with dots and semicolons (`settings.timeout = 5000;`), an IP address in inline
code (`203.0.113.10`), the dash in "Диффи — Хеллмана", a heading (`## Итог`) right before a recap,
a heading phrased as a question with inline code, and a fenced Python block between two prose
sentences.

From the repository root, run `uv run python -m tests.quality_gate` to score the 30 golden cases and replay the 12 D9 CLI recordings offline. CI fails if any golden rule loses hard hits or gains false positives, or if D9 loses exact rule-and-line matches or evidence overlaps. The warning count gives context. To accept a changed baseline, run the same command with `--write-baseline`, review the diff and explain it in the PR body on a line beginning with `Quality baseline reason:`. A gain on the familiar D9 documents alone cannot establish that a rule generalizes.
