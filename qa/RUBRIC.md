# Writer's rubric for brainlint findings

QA rates brainlint output the way an author of a tutorial would use it. The unit of rating is
**one finding**: a sentence (or window), the persona it is reported for, its rule id and its message.
A sentence the tool left silent can also get a rating (`missed`).

## The author's first run

For changes to reader judgments or editorial advice, test whether a writer can use the
ordinary CLI to make a sound edit. Use the original failure and a fresh passage outside
the developer's examples. For input or display changes, test the affected author task,
such as opening a diagnostic at the correct source span or expanding all its evidence.

1. Read the fresh passage in order, as the intended reader, before opening the findings.
   Record the reading goal and relevant prior knowledge. Mark the first sentence where
   a needed connection is missing, or record that the passage is clear. Note what was
   available just before that sentence and where any later explanation arrives. Freeze
   these notes so silent misses can be counted. Disclose any prior exposure to the output.
2. Run the command a writer would use. From the terminal output alone, locate the passage,
   identify who might stall and why, and decide what to do. Record the wording the writer
   actually saw. Use JSON or internal state afterward to investigate a discrepancy.
3. Judge location, explanation and proposed edit separately. For a consequential warning,
   try the suggested edit on a local copy or an independently written equivalent. Read the
   revised passage with the same reader assumptions. Record whether it supplies the missing
   step, preserves the claim and helps the intended audience. Keeping a clear passage is
   a valid editorial decision. A lower warning count alone gives no evidence that an edit helped.
4. For changes to gap detection, compare an intact passage with the bridge removed and,
   where timing matters, restored later. Keep a valid example, caveat or deliberately delayed
   answer in the controls. Check readers with different priors when the distinction affects
   the advice. For summaries, verify the central action or result and its source separately
   from any claim that a reader lost the thread.

Lead the report with two verdicts: whether the feature behaves as specified, and which
editorial decisions a writer can trust on the tested material. Give counts of useful edits,
false alarms and silent misses with the sample size. Identify the most consequential
unresolved error, its source location and its issue. Distinguish a QA agent's editorial
judgment, an author's intention and observations from human readers.

For example, the Seedkit check at 48:155 found a real jump from successful startup to
functional readiness. Splitting the sentence would leave that jump in place. Narrowing the
claim to startup or giving a feature-level success check would address it. The location
passes and the advice fails. [Three-article QA report](reports/author-reading-chains.md)

## The test

Read the article from the top as the named persona and stop at the flagged sentence. Do not read
ahead: the persona has not read the rest yet. Then answer three questions.

1. **Did I lose the thread or get bored here**, reading with this persona's background, levels and
   misconceptions? (Losing the thread means I could not say what the sentence claims, or why it
   follows from what came before. Bored means I learnt nothing and the sentence did not help me
   keep my bearings.)
2. **Is this the sentence where it happens?** Accept the sentence where the reader fails, or the one
   sentence before it that causes the failure. A finding three sentences away from the problem is
   misplaced.
3. **Does the message tell me what to change**, and would the change make the article better for
   this persona without making it worse for the article's intended audience?

Form your own reaction to the sentence *before* you look at the finding's message. Reading the
message first anchors the judgement.

When a fix the tool suggests would make the article worse (for example, deleting an example that the
novice needs because the expert is bored), say so explicitly in the report. That is the most useful
thing QA can tell the developers and the researcher.

## Labels

| Label | Q1: real problem for this persona? | Q2: right place? | Q3: message leads to a good fix? |
|---|---|---|---|
| `useful` | yes | yes | yes |
| `right-place-bad-message` | yes | yes | no: wrong diagnosis, vague, or the fix would hurt |
| `false-positive` | no | — | — |
| `debatable` | readers with this profile could reasonably go either way | — | — |
| `missed` | yes, but brainlint said nothing for this persona near this sentence | — | — |

A finding on the wrong sentence (Q1 yes, Q2 no) is rated `right-place-bad-message` only if it is in
the 3–5 sentence window the aggregator works with and the message names the right sentence;
otherwise it is a `false-positive` here **and** a `missed` at the right place.

Rate the **divergence row** (novice / target / expert diagnosis) with the same labels when the report
shows one. A row can be `useful` even if one of its persona cells is debatable.

Examples below are findings as brainlint prints them (D8, Airlint's format:
`path:line:col: RULE message`, affected personas named in the message). They are invented
messages on the reference cases in `tests/golden/`; the sentence quoted under each one is the one at
that position.

### `useful`

The persona really loses the thread or gets bored here, and the message points to a fix that helps.

```text
tests/golden/en-01-overload.md:4:1: LOD001 Five new concepts at once for novice, target: coroutine, await, event loop, selector, future. Split the sentence or introduce the event loop first.
```

> With asyncio, each download is a coroutine that suspends at every `await`, handing control back to
> the event loop, which uses a selector to watch the sockets and resumes whichever coroutine's future
> has completed.

As the novice I stopped at "selector"; splitting fixes it. `useful` for both personas.

```text
tests/golden/en-05-reverse-cohesion.md:3:1: RED001 Sentences 1–5 explain full scans and indexes that expert already knows. Experienced readers can skip; consider a collapsible note.
```

True for the DBA, and the fix keeps the text intact for the novice. `useful`.

### `right-place-bad-message`

The sentence is a real problem for this persona, but the message misdiagnoses it or suggests a fix
that would hurt.

```text
tests/golden/en-02-missing-bridge.md:5:1: LOD001 Too many new concepts at once for novice. Split the sentence.
```

> Therefore, switching to a branch that is a year old takes about a second, even in a large
> repository.

The novice does lose the thread here, but the sentence has no new terms; the problem is a missing
step (all history is local). Splitting would not help; the right finding is LOD002, "add the step
that explains why".

```text
tests/golden/en-07-example-after-dense.md:4:1: RED001 Adds nothing for expert. Delete this example.
```

The expert is bored, but the example is what the novice needs (and per D16 an example never gets a
per-sentence RED001). The right message is "experienced readers can skip", never "delete".

### `false-positive`

Reading as this persona, the sentence is fine. Following the warning would make the text worse or
change nothing.

```text
tests/golden/en-04-filler.md:7:1: RED001 Adds no new concept for target.
```

> For example, a weather app can keep this morning's forecast for ten minutes instead of asking the
> weather service on every screen refresh.

The example right after a definition is what makes the definition land.

```text
tests/golden/ru-07-question-first.md:3:1: QUD001 Отвечает на вопрос, которого у novice ещё нет.
```

> Почему браузер не отправляет запрос `PUT` на другой домен сразу?

The sentence *is* the motivating question.

### `debatable`

Real readers with this profile could go either way, or the right fix depends on the author's intent
(audience, length budget). Write down both readings.

```text
tests/golden/ru-01-overload.md:4:1: LOD001 Пять новых понятий сразу для novice, target: набор шифров, Диффи — Хеллман, сертификат, цепочка доверия, корневой центр сертификации.
```

Right for the novice. For the target reader, a web developer who has configured HTTPS, debatable:
they know "certificate" and have heard of the rest; some will follow the list, some will not.

```text
tests/golden/en-04-filler.md:6:1: RED001 Repeats the previous sentence for novice, target, expert.
```

> In other words, a cache stores answers so that repeated requests are quick.

`useful` for target and expert. For the novice, debatable: some novices like a second phrasing;
this one drops half of the original meaning, so it is weak, but not clearly filler for a beginner.

### `missed`

The persona loses the thread or gets bored here and brainlint said nothing for that persona at this
sentence or in its window. Record it with the position where the finding should have been.

```text
tests/golden/ru-02-missing-bridge.md:4:1: (missed) LOD002 for novice, target
```

> Поэтому `COPY . .` нужно ставить после `RUN pip install -r requirements.txt`, а не перед ним.

The step about layer caching is missing and no warning appeared.

```text
tests/golden/ru-05-misconception.md:5:1: (missed) MIS001 for target
```

> Повторите тот же `SELECT` в первой транзакции: он вернёт уже уменьшенный баланс.

The target reader believes a transaction sees a snapshot taken at `BEGIN` (`transaction_is_snapshot`);
the sentence contradicts it and nothing flags it.

## Report format

For an evaluation on real texts, put one table per text in `qa/reports/<date>-<feature>.md`:

| Position | Rule | Persona | Label | Note (what I felt as the persona; what the fix should be) |
|---|---|---|---|---|

`Position` is `path:line:col` from brainlint's output. A diagnostic that names several personas
gets one row per persona, because the labels can differ (see the `debatable` examples).

Then: counts per label, the top false positives and misses with exact text, and links to the bug
(`role:dev`) and tuning (`role:research`) issues filed from them. Quote the sentence exactly and give
the persona file, the brainlint revision and the command used.
