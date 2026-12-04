# Writer's rubric for brainlint findings

QA rates brainlint output the way an author of a tutorial would use it. The unit of rating is
**one finding**: a sentence (or window), the persona it is reported for, its code and its message.
A sentence the tool left silent can also get a rating (`missed`).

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

### `useful`

The persona really loses the thread or gets bored here, and the message points to a fix that helps.

- *Novice, overload*: "Five concepts you have not met yet arrive in this sentence: coroutine, `await`,
  event loop, selector, future. Split it, or introduce the event loop first." — As the novice I stopped
  at "selector"; splitting fixes it.
- *Expert, redundant (window)*: "Sentences 1–5 explain full scans and indexes, which this persona
  knows. Consider a collapsible note or a one-line skip link for experienced readers." — True, and the
  fix keeps the text intact for the novice.

### `right-place-bad-message`

The sentence is a real problem for this persona, but the message misdiagnoses it or suggests a fix
that would hurt.

- *Novice, overload* on "Therefore, switching to a branch that is a year old takes about a second":
  the sentence has no new terms; the problem is a missing step (all history is local). "Split this
  sentence" would not help; "add the step that explains why" would.
- *Expert, redundant*: "This example adds no new concepts. Delete it." — The expert is bored, but the
  example is what the novice needs. The right message is "experienced readers can skip", not "delete".

### `false-positive`

Reading as this persona, the sentence is fine. Following the warning would make the text worse or
change nothing.

- *Target, redundant* on "For example, a weather app can keep this morning's forecast for ten minutes…"
  — the example right after a definition is what makes the definition land.
- *Novice, unmotivated* on "Почему браузер не отправляет запрос `PUT` на другой домен сразу?" — the
  sentence *is* the motivating question.

### `debatable`

Real readers with this profile could go either way, or the right fix depends on the author's intent
(audience, length budget). Write down both readings.

- *Target, overload* on the TLS handshake sentence: a web developer who has configured HTTPS knows
  "certificate" and has heard of the rest; some will follow the list, some will not.
- *Novice, redundant* on an "In other words…" paraphrase: some novices like the second phrasing;
  here it drops half of the original meaning, so it is weak, but not clearly filler for a beginner.

### `missed`

The persona loses the thread or gets bored here and brainlint said nothing for that persona at this
sentence or in its window.

- *Novice*: "Поэтому `COPY . .` нужно ставить после `RUN pip install`" — the step about layer caching is
  missing and no warning appeared.
- *Target with the misconception "a transaction sees a snapshot taken at BEGIN"*: the sentence where
  the second `SELECT` returns a different balance contradicts the misconception and nothing flags it.

## Report format

For an evaluation on real texts, put one table per text in `qa/reports/<date>-<feature>.md`:

| Sentence | Persona | Code | Label | Note (what I felt as the persona; what the fix should be) |
|---|---|---|---|---|

Then: counts per label, the top false positives and misses with exact text, and links to the bug
(`role:dev`) and tuning (`role:research`) issues filed from them. Quote the sentence exactly and give
the persona file and revision used.
