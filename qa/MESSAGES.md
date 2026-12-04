# Diagnostic messages for tutorial authors

Proposed acceptance criteria for [#21](https://github.com/kmmbvnr/brainlint/issues/21).
A writer should be able to find the words, see who stumbled and make one edit.

## Text output and timeline

Keep the text prefix `path:line:col: RULE`. Immediately after the rule, print the
diagnostic's effective severity in brackets, then its localized message. For example:

```text
tests/golden/ru-05-misconception.md:6:1: LOD003 [справка] Для читателей novice «уровень изоляции» появляется без объяснения. Уточните, какие изменения видит запрос.
```

Use `[info]`, `[warning]`, `[error]` for English and `[справка]`, `[предупреждение]`,
`[ошибка]` for Russian. This keeps file links and rule filters working and makes an expert
aside distinguishable from a warning in a plain terminal. Print the localized badge only in
text output. JSON already carries the effective severity in its own field. Use the configured
rule severity for a group containing the primary reader (normally warning), and info for
other groups (D17/D25). Keep one diagnostic per rule and span. List exactly the affected
persona IDs in configuration order, including the primary if affected.

In each `--explain` cell, print `load/ceiling! RULE` exactly when a final diagnostic
at that sentence includes that persona, for info as well as warnings and errors.
Print all matching rule IDs in report order, once each. A window or section finding marks only
its anchor. Related sentences, suppressed candidates, and secondary codes in `metrics.also`
do not activate the marker. Thus `4/2` can stand alone after example suppression, while
`1/3! MIS001` links a low-load contradiction to its message. Keep the primary column's
asterisk. Use the final diagnostic list after aggregation, configuration and the post-pass.

## Rendering the templates

- Start with the audience, e.g. “For novice readers,” or “For novice and target readers,”;
  «Для читателей novice», «Для читателей novice и target». For three IDs use an English
  serial comma or a Russian list ending in «и». In the templates below P stands for the
  entire localized audience phrase, including its punctuation.
- S means the shortest verbatim, contiguous span that identifies the trouble. Quote it in
  “…” or «…». Preserve spelling, case and inline code as displayed in the source.
  For a section question quote the opener; keep the diagnostic position on prose even
  when a heading opened the question. For a window quote words at its anchor.
- C stands for the specific concepts, claim, referent or question at issue. Use a source
  expression or a localized description from the evidence, with natural inflection.
  Use IDs only for personas and code identifiers. Name the concepts that distinguish the
  problem; the JSON evidence can hold the full set.
- R is an optional related location, rendered “ (sentence 3)” / « (предложение 3)»,
  or a range/list for multiple relevant sentences. Insert it beside the claim it supports,
  then the full stop. Omit it when there is no related evidence. A heading can be named
  directly. Do not manufacture a previous mention for a dangling reference.
- F is one imperative edit in the run language. Use the rule-specific action below and
  fill it with the article's facts. Aim for at most 25 words before the edit. When readers
  stumble for different reasons at the same span, give the shortest edit that helps both.
  A non-primary reader's preference should preserve what the primary reader needs.

## Worked messages

Each pair below gives the source sentence and the proposed message body; text output adds
the severity badge as above. Links point to the original golden passage. A **variant**
retains the quoted sentence and changes only the stated context for this example.
The original YAML remains the oracle for an unchanged passage. Soft labels illustrate
the wording if the rule fires.

### LOD001 · Overload

EN: P S brings C together in one step R. F.

RU: P фрагмент S соединяет сразу несколько понятий (C) R. F.

Choose one relationship the reader can learn before tackling the rest. Keep an example that already explains all the relationships.

[en-01-overload, sentence 2](../tests/golden/en-01-overload.md)

> With asyncio, each download is a coroutine that suspends at every `await`, handing control back to the event loop, which uses a selector to watch the sockets and resumes whichever coroutine's future has completed.

For novice and target readers, “uses a selector” arrives alongside coroutines, await, the event loop and futures. Walk through one suspended download before introducing the selector.

[ru-01-overload, sentence 2](../tests/golden/ru-01-overload.md)

> В нём стороны согласуют набор шифров, вырабатывают общий ключ по протоколу Диффи — Хеллмана и проверяют сертификат сервера по цепочке доверия до корневого центра сертификации.

Для читателей novice и target в отрывке «по цепочке доверия» проверка сертификата накладывается на выбор шифра и обмен ключами. Вынесите проверку сертификата в отдельный шаг.

### LOD002 · Missing bridge

EN: P S depends on an unstated step about C R. F.

RU: P переход S требует пояснения про C R. F.

Supply the inference that makes the conclusion follow.

[en-02-missing-bridge, sentence 3](../tests/golden/en-02-missing-bridge.md)

> Therefore, switching to a branch that is a year old takes about a second, even in a large repository.

For novice and target readers, “Therefore” jumps from snapshots to fast switching (sentence 2). Explain that Git uses local snapshots to update just the files that differ.

[ru-02-missing-bridge, sentence 2](../tests/golden/ru-02-missing-bridge.md)

> Поэтому `COPY . .` нужно ставить после `RUN pip install -r requirements.txt`, а не перед ним.

Для читателей novice и target слово «Поэтому» пока не связывает слои с порядком инструкций (предложение 1). Объясните, почему изменение исходников заставит Docker заново выполнить следующие инструкции.

### LOD003 · Undefined term

EN: P S assumes familiarity with C R. F.

RU: P выражение S требует знания C R. F.

Define the needed operation at first use, or use plain words when the term has no later purpose. Pick one.

[en-07-example-after-dense, sentence 3](../tests/golden/en-07-example-after-dense.md) — **variant**. Start at sentence 2, omitting the definition in sentence 1. The original definition and example belong together.

> After `make_counter()` has returned, calling `increment()` three times gives 1, 2 and 3, because `count` is still alive inside the closure.

For novice readers, “the closure” assumes familiarity with how a function keeps its variables. Define closure when you introduce the counter.

[ru-05-misconception, sentence 4](../tests/golden/ru-05-misconception.md)

> Так работает уровень изоляции по умолчанию.

Для читателей novice «уровень изоляции» появляется без объяснения. Уточните, какие изменения видит запрос.

### MEM001 · Cold reference

EN: P S points back to C R. F.

RU: P за словами S нужно вспомнить C R. F.

Restore the specific name where the earlier concept returns.

[en-03-cold-reference, sentence 9](../tests/golden/en-03-cold-reference.md)

> When the retry goes out, the server sees the same key and returns the first result instead of charging the card twice.

For novice and target readers, “the same key” points back to the payment attempt before the discussion of retries (sentence 1). Name the idempotency key here.

[ru-08-cold-reference, sentence 9](../tests/golden/ru-08-cold-reference.md)

> При запуске инструмент сверяется с этой таблицей и применяет только те файлы, номеров которых в ней ещё нет.

Для читателей novice и target за словами «этой таблицей» нужно вспомнить таблицу миграций (предложение 1). Назовите здесь schema_migrations.

### RED001 · Redundancy

EN: P S repeats C R. F.

RU: P фрагмент S повторяет C R. F.

For filler, name what the sentence contributes (“only announces C” / «лишь объявляет тему C»). For a sustained familiar passage use “P the passage beginning S covers familiar C R. F.” / «P отрывок со слов S повторяет знакомое объяснение C R. F.» Offer a collapsible note for the window. Cutting a worked example would deprive a novice of the step that teaches the concept.

[en-04-filler, sentence 1](../tests/golden/en-04-filler.md)

> In this section, we will talk about caching.

For novice, target, and expert readers, “we will talk about caching” repeats the heading. Cut this opening sentence.

[ru-09-reverse-cohesion, sentence 1](../tests/golden/ru-09-reverse-cohesion.md)

> Компьютеры в сети находят друг друга не по именам, а по числовым адресам, например `203.0.113.10`.

Для читателей expert отрывок со слов «Компьютеры в сети» повторяет знакомое объяснение DNS (предложения 1–6). Оформите этот разбор как сворачиваемую справку.

### RED002 · Off-goal

EN: P S covers C outside the goal of G R. F.

RU: P фрагмент S уводит от цели G к теме C R. F.

G is the affected readers’ specific goal. Move the aside where readers who need it can still find it.

[en-03-cold-reference, sentence 8](../tests/golden/en-03-cold-reference.md) — **variant**. Change only the target goal to identifying a duplicate charge in a payment log. The original target designs retry policy and needs this detail.

> It also adds a little randomness to the wait, so that thousands of clients do not retry at the same moment.

For target readers, “a little randomness” covers retry timing beyond their goal of identifying duplicate charges. Move the timing advice to a retry-policy note.

[ru-08-cold-reference, sentence 5](../tests/golden/ru-08-cold-reference.md) — **variant**. Set the target goal to listing applied files from the tracking table. Keep migration design advice available to authors of migrations.

> Большие изменения данных лучше выносить в отдельную миграцию.

Для читателей target совет «лучше выносить в отдельную миграцию» уводит от поиска применённых файлов к планированию изменений. Перенесите совет в раздел о подготовке миграций.

### MIS001 · Misconception clash

EN: P S conflicts with the expectation that C R. F.

RU: P результат S расходится с ожиданием, что C R. F.

Explain the distinction that predicts the observed result.

[en-06-misconception, sentence 2](../tests/golden/en-06-misconception.md)

> When the user turns on slow-network mode, set `settings.timeout = 5000;` and every request after that waits longer.

For novice readers, “set `settings.timeout = 5000;`” conflicts with the expectation that const freezes settings (sentence 1). Explain that const fixes the binding while properties can change.

[ru-05-misconception, sentence 3](../tests/golden/ru-05-misconception.md)

> Повторите тот же `SELECT` в первой транзакции: он вернёт уже уменьшенный баланс.

Для читателей target слова «уже уменьшенный баланс» расходятся с ожиданием снимка на момент BEGIN. Уточните, что при Read Committed каждый запрос получает новый снимок.

### QUD001 · Unmotivated answer

EN: P S explains C before its purpose is clear R. F.

RU: P фрагмент S объясняет C раньше, чем становится понятна цель R. F.

Bring the motivating question or concrete failure forward. Apply the configured late-resolution policy before rendering.

[en-08-unmotivated, sentence 1](../tests/golden/en-08-unmotivated.md)

> Before PostgreSQL changes a data page, one of the 8 KB blocks a table is stored in, it appends a record of the change to the write-ahead log and flushes that log to disk.

For novice and target readers, “flushes that log to disk” precedes the reason for writing the log (sentence 5). Open with the risk of losing a committed change.

[ru-04-unmotivated, sentence 1](../tests/golden/ru-04-unmotivated.md) — **variant**. Insert two more header details after sentence 2. This moves the motivating question beyond the D20 withdrawal window. In the original it arrives at sentence 3; if the post-pass accepts it as a resolution, show no message.

> Перед запросом `PUT` на другой домен браузер сам отправляет запрос `OPTIONS` с заголовками `Origin` и `Access-Control-Request-Method`.

Для читателей novice и target слова «браузер сам отправляет запрос» описывают проверку до объяснения её цели (предложение 6). Начните с риска нежелательного запроса с чужого сайта.

### QUD002 · Unanswered question

EN: P the section ends with S unanswered R. F.

RU: P к концу раздела вопрос S остаётся открытым R. F.

Name the unresolved question (C) through its opening words. Give the writer one specific answer to supply. Evaluate the complete eligible section, including its ending.

[en-09-question-first, sentence 1](../tests/golden/en-09-question-first.md) — **variant**. Keep the opener, then give five sentences about log-file naming without answering the recovery question. The original answers it immediately.

> What happens to a committed transaction if the power fails a moment later?

For novice readers, the section ends with “What happens to a committed transaction” unanswered. State what the database recovers after power returns.

[ru-07-question-first, sentence 1](../tests/golden/ru-07-question-first.md) — **variant**. Follow the question with five sentences on header spelling alone. The original explains the risk and the check.

> Почему браузер не отправляет запрос `PUT` на другой домен сразу?

Для читателей novice к концу раздела вопрос «Почему браузер не отправляет запрос» остаётся открытым. Объясните, зачем браузер проверяет разрешение перед отправкой.

### QUD003 · Too many open questions

EN: P S opens question N while C remain unresolved R. F.

RU: P вопрос S становится N-м открытым вопросом вместе с вопросами о C R. F.

Use the actual open count N. At the first threshold crossing, identify one earlier question to answer before adding this one.

[en-09-question-first, sentence 1](../tests/golden/en-09-question-first.md) — **variant**. Prepend three unanswered questions about those topics. Use an open-question limit of three. The original starts with an empty stack.

> What happens to a committed transaction if the power fails a moment later?

For novice readers, “What happens to a committed transaction” opens a fourth question alongside commits, page writes and recovery. Answer the page-write question first.

[ru-07-question-first, sentence 1](../tests/golden/ru-07-question-first.md) — **variant**. Prepend three still-open questions about origin, method and headers. Use a limit of three; questions answered in turn would leave room for this one.

> Почему браузер не отправляет запрос `PUT` на другой домен сразу?

Для читателей novice вопрос «Почему браузер не отправляет запрос» становится четвёртым после вопросов об источнике, методе и заголовках. Сначала ответьте на вопрос об источнике.

### REF001 · Dangling reference

EN: P S has no identifiable referent for C R. F.

RU: P из слов S нельзя понять, о каком предмете идёт речь R. F.

Name the missing object. If the text did introduce it and readers merely lost track, use the cold-reference wording.

[en-03-cold-reference, sentence 9](../tests/golden/en-03-cold-reference.md) — **variant**. Omit sentence 1, the only introduction of a key. The original is a cold reference.

> When the retry goes out, the server sees the same key and returns the first result instead of charging the card twice.

For novice and target readers, “the same key” has no earlier key to refer to. Introduce the payment attempt’s identifier before the retry.

[ru-08-cold-reference, sentence 9](../tests/golden/ru-08-cold-reference.md) — **variant**. Omit sentence 1 and the two sentences mentioning a blocked table and renaming its column (6–7). No migration table has been introduced.

> При запуске инструмент сверяется с этой таблицей и применяет только те файлы, номеров которых в ней ещё нет.

Для читателей novice и target по словам «этой таблицей» нельзя определить, где записаны номера миграций. Представьте служебную таблицу при первом упоминании.
