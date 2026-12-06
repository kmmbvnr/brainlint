# #390 Study: Blind Two-Adjudicator Audit of `LOD003` Golden FPs and D9 Sample Against D14

> **Status: AI-adjudicated, pending human validation.** A human validation pass is a later step and is not part of #390.

**Issue**: [#390](https://github.com/kmmbvnr/brainlint/issues/390) · **Recorded baseline**: `origin/main` (`decide-v7`, after #387 PR #391 reduced golden `LOD003` FPs from `25 → 23`) · **Live OpenAI API spend**: **`$0.00`** (100% offline replay from `#381`/`#387` archives; adjudication performed by two independent blind subscription research agents on different models).

---

## 1. Adjudicator Independence & Pre-Run SHA-256 Lock

| Role | Agent / Model | What it could see | What was hidden |
|---|---|---|---|
| **Adjudicator A** | Fresh blind `research` subagent (`pro`, conv `686d1bbd-f2c5-4dd9-92f8-6325a6334808`) | ONLY `adjudicator-prompt.md` and `blind-pack.json` (passage/excerpt, persona profile + overlay, `LOD003` quote & message) | Golden YAML keys, expected verdicts, auto-classes, D9 QA annotations, `#390` issue text, source code |
| **Adjudicator B** | Fresh blind `research` subagent (`flash`, conv `f9ecb467-7af6-41b5-9915-b773cf684474`) | Exact same locked `adjudicator-prompt.md` and `blind-pack.json` | Exact same exclusions |

Pre-run SHA-256 lock (`pre-run.sha256`, verified prior to invoking either adjudicator):
```text
0e93e9cf938430799d67831ec805173bcb2fb1ef1c4fcdb59ecb1a17a1c378ae  extract_pack.py
bd2a261c21d387a71e6e449258672489af4868b9923740e905a01615401d7653  blind-pack.json
c6c927c362a2716dd0ca30860163b2bc85b05c3af74c5dbf79ecbdc2df30936a  adjudicator-prompt.md
```

**Mechanical Class 1 / Class 2 split**: Neither adjudicator saw golden keys. Both judged D14 strictly blind (`d14_true_undefined`, `introduced_in_context`, `not_a_term`). Joining agreed `d14_true_undefined` rows against `golden-key-lookup.json` mechanically separates **Class 1 (`key_predates_d14`, expected `ok`)** from **Class 2 (`rule_competition`, expected `LOD001`/`QUD001`)**. Any row where `pro` and `flash` disagreed stays `uncertain` and never modifies a key.

---

## 2. Headline Corrected Numbers

### Golden `LOD003` FPs (`25` on `decide-v6` → `23` on `decide-v7` → `18` genuine/uncertain)

- **Inter-adjudicator agreement (`pro` vs `flash`)**: **`21/23` (91.3%)**, Cohen's κ = **`0.866`**.
- **Key finding**: Contrary to the issue's initial loose-matcher estimate (21/25 possible key defects), blind adjudication shows that **`16/23` (69.6%) are agreed genuine false positives** (`9` `introduced_in_context` + `7` `not_a_term`), **`2/23` (8.7%) are `uncertain`**, and only **`5/23` (21.7%)** are agreed D14-true (`3` Class 1 `key_predates_d14` + `2` Class 2 `rule_competition`).

| Class | Count (`N=23`) | Share | Action |
|---|---:|---:|---|
| **Class 1: `key_predates_d14`** | **3** | 13.0% | Add `LOD003` to `alternatives` in separate PR (preserve `ok`) |
| **Class 2: `rule_competition`** | **2** | 8.7% | Add `LOD003` to `alternatives` per PM D15 policy (preserve `LOD001`/`QUD001`) |
| **Class 3: `introduced_in_context`** | **9** | 39.1% | Stays FP; file `status:triage` follow-up (post-`#387` inline/lookahead/table glosses) |
| **Class 4: `not_a_term`** | **7** | 30.4% | Stays FP; file `status:triage` follow-up (concept vs descriptive phrase/UI label) |
| **`uncertain` (disagreed)** | **2** | 8.7% | Stays FP; no key edit |

### D9 Stratified Sample (`N=30` of `125` `LOD003` warnings across all 11 active D9 docs, EN + RU)

- **Inter-adjudicator agreement**: `d14_class` **`24/30` (80.0%, κ = `0.702`)**; editorial `utility` **`27/30` (90.0%, κ = `0.790`)**.
- **Agreed editorial utility (`N=30`)**: **`6/30` (20.0%) `helpful`**, **`19/30` (63.3%) `unnecessary`**, **`2/30` (6.7%) `harmful`** (`D18` Kokoro edit contradicts L51; `D20` replay-based edit confuses recorded outputs with inputs), **`3/30` (10.0%) `disagreed`** (`pro`: 8 helpful / 19 unnecessary / 3 harmful; `flash`: 6 helpful / 22 unnecessary / 2 harmful).
- **Agreed D14 class (`N=30`)**: `9` `d14_true_undefined` (30.0%), `9` `introduced_in_context` (30.0% — table headers/cells, diagrams, immediate next sentences), `6` `not_a_term` (20.0%), `6` `uncertain` (20.0%).
- **Conclusion**: The golden distribution transfers directly to real D9 documents — `introduced_in_context` and `not_a_term` together drive the majority of `LOD003` noise on both corpora.

---

## 3. PM Policy Decision on Class 2 (`rule_competition`)

**Policy**: Accept a D14-true `LOD003` as an `alternative` alongside an expected `LOD001` or `QUD001` uniformly whenever both blind adjudicators agree it is `d14_true_undefined`.
- **Rationale**: Under D15 (`MIS001 > REF001 > LOD003 > LOD002 > QUD001 > MEM001 > LOD001`), `LOD003` has higher per-sentence priority than both `QUD001` and `LOD001`, and both `LOD001` and `QUD001` are experimental (`enabled: false`) in default config. Adding `LOD003` to `alternatives` (never replacing the primary `LOD001`/`QUD001` verdict) keeps the original editorial judgment intact while aligning the key with D14 and D15.
- **Applied uniformly in separate PR**: `G01` (`en-01-overload`), `G03` (`en-08-unmotivated`), plus Class 1 rows `G11`, `G12` (`ru-02-missing-bridge`), `G19` (`ru-08-cold-reference`) → `5` agreed rows total.

---

## 4. Full 23-Row Golden Adjudication Table (`decide-v7`)

| Row | Case | Line | Persona | Key | Quote | `pro` | `flash` | Final Class | Intro Line | Summary Reason |
|---|---|---:|---|---|---|---|---|---|---:|---|
| G01 | `en-01-overload` | 4 | novice | `LOD001` | `coroutine` | `d14_true_undefined` | `d14_true_undefined` | **`rule_competition`** | — | For a Python beginner with coroutine at level 0, L4 treats coroutine as known while describing it only via other level-0 terms (await, event loop, selector, sockets, future) without explaining that it is a pausable function. |
| G02 | `en-02-missing-bridge` | 4 | novice | `ok` | `full snapshot` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 4 | L3 contrasts Git storage against 'a chain of changes' and L4 immediately specifies 'a full snapshot of every file, and identical files are stored only once,' making the meaning of full snapshot clear to this Git novice. |
| G03 | `en-08-unmotivated` | 3 | novice | `QUD001` | `flushes that log to disk` | `d14_true_undefined` | `d14_true_undefined` | **`rule_competition`** | — | For an ORM developer with flush (fsync) at level 0, L3 uses 'flushes that log to disk' without explaining that flushing forces buffered writes onto persistent disk storage rather than leaving them in memory. |
| G04 | `en-08-unmotivated` | 4 | novice | `QUD001` | `report the commit as successful` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Report the commit as successful' in L4 is a plain-English descriptive verb phrase rather than an opaque technical term, and an ORM developer already understands reporting commit success to a client. |
| G05 | `en-08-unmotivated` | 7 | target | `ok` | `half-written data page` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Half-written data page' in L7 combines an everyday transparent modifier ('half-written') with 'data page,' which was already explicitly defined in L3 as one of the 8 KB blocks storing a table. |
| G06 | `en-08-unmotivated` | 8 | novice | `ok` | `replays the log` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 8 | L8 immediately explains 'replays the log' inline in the same sentence as 'and repeats every change that had not reached the data pages yet,' building on L3's introduction of change records. |
| G07 | `en-09-question-first` | 4 | target | `ok` | `half-written` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Half-written' in L4 is an ordinary, self-explanatory English adjective modifying 'a data page,' which is already defined inline in the same sentence. |
| G08 | `en-09-question-first` | 8 | novice | `ok` | `replays the log` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 8 | L8 explains 'replays the log' in the very same sentence via the immediate gloss 'and repeats every change that had not reached the data pages yet.' |
| G09 | `en-10-question-heading` | 7 | novice | `ok` | `a new commit that has two parents` | `d14_true_undefined` | `introduced_in_context` | **`uncertain`** | None/7 | For a junior IDE user with commit_parents at level 0, L7 uses Git's parent-pointer terminology ('has two parents') without explaining what a commit parent is or how a commit references preceding commits. |
| G10 | `en-11-unknown-copy` | 3 | novice | `ok` | `backup panel` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Backup panel' in L3 is a UI panel label obvious to a reader stereotyped as a 'First-time user of the backup panel' trying to recover a lost file, not an unexplained technical concept. |
| G11 | `ru-02-missing-bridge` | 3 | novice | `ok` | `слой образа` | `d14_true_undefined` | `d14_true_undefined` | **`key_predates_d14`** | — | For a novice with image_layer at level 0, L3 states that each Dockerfile instruction creates a separate 'слой образа' without defining what an image layer is or how Docker reuses cached layers. |
| G12 | `ru-02-missing-bridge` | 3 | target | `ok` | `слой образа` | `d14_true_undefined` | `d14_true_undefined` | **`key_predates_d14`** | — | For a target reader with image_layer at level 1 (heard-of only), L3–L5 never define what an image layer is or how layer reuse speeds up rebuilds. |
| G13 | `ru-03-filler` | 6 | novice | `ok` | `уровень важности` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 6 | L6 immediately explains the role and categories of 'уровень важности' in the same sentence: 'чтобы потом отделить ошибки от отладочных сообщений.' |
| G14 | `ru-04-unmotivated` | 3 | novice | `QUD001` | `запрос `OPTIONS`` | `introduced_in_context` | `d14_true_undefined` | **`uncertain`** | 4/None | L3 specifies that the browser sends 'запрос OPTIONS' before a PUT request, and the immediate next sentence L4 explains its gatekeeper role: only if PUT is in the server's Access-Control-Allow-Methods reply does the browser send the real request. |
| G15 | `ru-04-unmotivated` | 3 | target | `QUD001` | `запрос `OPTIONS`` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 4 | For a target backend developer who already knows Access-Control-Allow-Methods (level 2) and has heard of OPTIONS (level 1), L3–L4 explain that the OPTIONS request precedes the real PUT request and checks whether PUT is listed in Access-Control-Allow-Methods. |
| G16 | `ru-06-recap` | 7 | target | `ok` | `заголовком `If-None-Match`` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 7 | After L6 defines ETag as a content fingerprint, L7 explicitly introduces the 'If-None-Match' header inline as how the browser checks a stale copy by repeating that fingerprint (and L8 gives the 304 outcome). |
| G17 | `ru-07-question-first` | 5 | target | `ok` | ``OPTIONS`` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 5 | L5 explicitly introduces 'OPTIONS' inline before the colon as the request the browser sends to ask permission first ('Поэтому браузер сначала спрашивает разрешения: отправляет запрос OPTIONS...'). |
| G18 | `ru-07-question-first` | 6 | novice | `ok` | ``Access-Control-Allow-Methods`` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 6 | Following L5's statement that the browser asks permission, L6 inline explains the role of 'Access-Control-Allow-Methods' as the server's response header checked for PUT before the real request is sent. |
| G19 | `ru-08-cold-reference` | 8 | novice | `ok` | `заблокирует таблицу` | `d14_true_undefined` | `d14_true_undefined` | **`key_predates_d14`** | — | For a junior who has never written a migration and has table_lock at level 0, L8 mentions a long transaction locking the table ('заблокирует таблицу') without explaining what a table lock blocks or how it affects running queries. |
| G20 | `ru-08-cold-reference` | 10 | novice | `ok` | `приложение старой версии продолжит работать, пока выкатывается новая` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Приложение старой версии продолжит работать, пока выкатывается новая' in L10 is a plain-language explanatory clause describing rolling deployment behavior rather than a technical term. |
| G21 | `ru-09-reverse-cohesion` | 3 | novice | `ok` | `числовым адресам` | `introduced_in_context` | `introduced_in_context` | **`introduced_in_context`** | 3 | L3 uses the plain phrase 'числовым адресам' and immediately explains its role and gives a concrete example: 'Компьютеры в сети находят друг друга не по именам, а по числовым адресам, например 203.0.113.10.' |
| G22 | `ru-11-known-copy` | 3 | novice | `ok` | `копии` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Копии' in L3 is an everyday Russian word ('copy') rather than technical jargon, and it is obvious to a file-literate user opening the copy panel to recover a lost file. |
| G23 | `ru-12-helpful-aside` | 3 | novice | `ok` | `копию` | `not_a_term` | `not_a_term` | **`not_a_term`** | — | 'Копию' in L3 is an ordinary word for a previous version of a file (also referred to in L4–L5 as 'содержимое файла' and 'нужная версия') for a user restoring a lost file. |

---

## 5. Full 30-Row D9 Stratified Sample Table (`decide-v7`)

| Row | Document | Lang | Line | Quote | Class (`pro` / `flash`) | Utility (`pro` / `flash`) | Intro Line | Summary Reason |
|---|---|---|---:|---|---|---|---:|---|
| D01 | `airlint-reviewer-en-astra` | en | 25 | `phonemes` | `d14_true_undefined` | **`helpful`** | — | The reviewer knows linters rather than phonetics, and L25 lists 'phonemes' without defining it, so a brief gloss ('individual speech sounds') genuinely clarifies the lowest data-model unit and bridges to L26. |
| D02 | `airlint-reviewer-en-astra` | en | 45 | `dictionary variants` | `introduced_in_context` | **`unnecessary`** | 45 | L45 first mentions 'a bundled CMU pronunciation dictionary' and immediately clarifies 'dictionary variants' via 'must hold across the readings,' making an extra parenthetical definition redundant. |
| D03 | `airlint-reviewer-en-astra` | en | 52 | `Kokoro` | `d14_true_undefined` / `introduced_in_context` | `helpful` / `unnecessary` | None/51 | L52 drops the proper name 'Kokoro' (and 'Silero') without explicitly stating it is a speech model, so identifying it as the Kokoro speech model helps a reviewer unfamiliar with TTS. |
| D04 | `airlint-reviewer-en-astra` | en | 75 | `mean absolute word-duration error` | `not_a_term` | **`unnecessary`** | — | 'Mean absolute word-duration error' in L75 is a transparent descriptive statistical phrase that a Python developer can read directly from its constituent words in context. |
| D05 | `airlint-reviewer-en-luna` | en | 39 | `reading model` | `d14_true_undefined` / `introduced_in_context` | **`unnecessary`** | None/43 | Although 'reading model' is not yet defined within the visible L1–L41 excerpt, L39 is explicitly a high-level topic sentence ending in a colon immediately before the pipeline diagram block, so defining it inline before the diagram is low-value noise. |
| D06 | `airlint-reviewer-en-luna` | en | 68 | `common data model` | `introduced_in_context` | **`unnecessary`** | 68 | L62 introduces shared reading data and L68 immediately defines 'common data model' in the very next sentence ('It represents text as paragraphs and sentences containing tokens and pauses; tokens contain syllables and phonemes'), making the edit redundant. |
| D07 | `airlint-reviewer-en-luna` | en | 72 | `simulated tank` | `not_a_term` / `introduced_in_context` | **`unnecessary`** | None/72 | 'Simulated tank' in L72 is an anaphoric descriptive reference to the 'leaky air tank' model introduced two sentences earlier on L72 alongside 'air cost' and 'breath groups.' |
| D08 | `airlint-reviewer-en-luna` | en | 93 | `Breath demand` | `not_a_term` / `introduced_in_context` | **`unnecessary`** | None/93 | 'Breath demand' in L93 is a plain-English table label immediately exemplified in the adjacent column ('A breath group may exceed the configured limit'), so expanding the heading adds clutter. |
| D09 | `airlint-reviewer-en-luna` | en | 96 | `Pitch and intonation` | `not_a_term` | **`unnecessary`** | — | 'Pitch' and 'intonation' in L96 are everyday English words whose rule scope is already explained in the adjacent table column, so defining them inline adds patronizing bloat. |
| D10 | `airlint-reviewer-en-luna` | en | 133 | `Syntax analysis` | `not_a_term` | **`unnecessary`** | — | 'Syntax analysis' in L133 is standard terminology well known to a Python linter developer and already paired with 'parsing' on L128. |
| D11 | `airlint-reviewer-en-terra` | en | 9 | `the simulated reading` | `not_a_term` | **`unnecessary`** | — | 'The simulated reading' in L9 is a descriptive phrase referring to Airlint's aloud-reading estimates introduced in L7, and adding 'how the text may sound' in an overview list is unnecessary. |
| D12 | `airlint-reviewer-en-terra` | en | 71 | `document boundaries` | `introduced_in_context` | **`unnecessary`** | 71 | The very next sentence on L71 immediately illustrates 'document boundaries' with concrete Markdown examples ('For example, Markdown headings and paragraphs... list items and table cells'), making an inline gloss redundant. |
| D13 | `airlint-reviewer-en-terra` | en | 86 | `dictionary variants` | `introduced_in_context` | **`unnecessary`** | 86 | L86 mentions the 'bundled CMU pronunciation dictionary' and begins the flagged sentence itself with 'Pronunciation variants,' directly clarifying 'dictionary variants.' |
| D14 | `airlint-reviewer-en-terra` | en | 93 | `neutral-speech tank` | `not_a_term` / `introduced_in_context` | **`unnecessary`** | None/91 | 'Neutral-speech tank' in L93 is a transparent compound combining the 'tank' already introduced in L91 with everyday 'neutral-speech,' so an extra parenthetical gloss is redundant. |
| D15 | `airlint-reviewer-en-terra` | en | 109 | ``AIR001`` | `introduced_in_context` | **`unnecessary`** | 107 | L107's table header explicitly labels the column 'Rules' (following L105 on enabled rules), so adding '(the identifier for a specific Airlint rule)' inside the table cell for AIR001 is pointless noise. |
| D16 | `airlint-reviewer-en-terra` | en | 114 | `Dialogue and list modes` | `not_a_term` | **`unnecessary`** | — | 'Dialogue and list modes' in L114 uses ordinary self-explanatory words following 'by mode,' making definitions of 'dialogue' and 'list' unnecessary bloat. |
| D17 | `airlint-reviewer-ru-luna` | en | 50 | `фонемы` | `d14_true_undefined` | **`helpful`** | — | The reviewer has no background in phonetics and L43 only shows 'Phoneme' in a hierarchy without defining it as a speech-sound unit, so glossing 'фонемы' on L50 helps them understand what consumes simulated air. |
| D18 | `airlint-reviewer-ru-luna` | en | 87 | `Kokoro` | `introduced_in_context` | **`harmful`** | 87/51 | L51 already defines the optional neural speech models (and explicitly states 'Он не генерирует звук') while L87 identifies 'моделью Kokoro' inside tts.py, and the suggested edit falsely claims Kokoro 'converts text into speech' in Airlint, directly contradicting L51. |
| D19 | `airlint-reviewer-ru-luna` | en | 98 | `**PRO**` | `introduced_in_context` | **`unnecessary`** | 98 | The adjacent table column on the very same line L98 explicitly explains what the 'PRO' prefix checks, so repeating a definition in the prefix cell is redundant. |
| D20 | `brainlint-reviewer-en-terra` | en | 3 | `current replay-based implementation` | `d14_true_undefined` | **`harmful`** | — | In the visible L1–L5 excerpt 'replay-based' is not yet explained, but complying with the suggested edit ('which reprocesses recorded inputs') would distort replay execution by implying it replays inputs rather than recorded model outputs/signals. |
| D21 | `brainlint-reviewer-en-terra` | en | 101 | ``LOD001`` | `introduced_in_context` | **`unnecessary`** | 101 | L99's column headers ('IDs', 'Intended concern') and L101's parallel list ('Overload, missing bridges, undefined terms') already define what 'LOD001' denotes in the table, making an inline gloss redundant. |
| D22 | `brainlint-reviewer-en-terra` | en | 139 | `expert-boredom window` | `d14_true_undefined` | `harmful` / `unnecessary` | — | While 'expert-boredom window' is never defined before its passing mention in L139, the suggested edit ('the number of sentences an expert can read before boredom is flagged') misleads the reviewer by omitting redundancy/repetition from L103 and implying any five sentences trigger boredom. |
| D23 | `brainlint-reviewer-ru-astra` | en | 56 | `окно скуки эксперта` | `d14_true_undefined` | **`unnecessary`** | — | Although 'окно скуки эксперта' is not defined prior to L56, it appears only as an illustrative example of a threshold change (D23) alongside L49's mention of repetition ('RED — повтор'), so expanding or replacing the named concept here is low-value noise. |
| D24 | `brainlint-reviewer-ru-luna` | en | 63 | `риторическая роль` | `d14_true_undefined` | **`helpful`** | — | The reviewer explicitly has no background in discourse theory and L1–L65 never explains 'риторическая роль,' so adding a brief Russian gloss with examples helps them understand what the extractor outputs. |
| D25 | `brainlint-reviewer-ru-luna` | en | 200 | `spans` | `not_a_term` | **`unnecessary`** | — | 'Spans' in L200 is standard terminology for a Python developer and is immediately surrounded by 'длину и позиции' and 'строки, колонки,' making an extra definition unnecessary. |
| D26 | `brainlint-reviewer-ru-terra` | en | 23 | `риторическую роль` | `d14_true_undefined` | **`helpful`** | — | For a Python reviewer unfamiliar with discourse theory, 'риторическую роль' is introduced in L23 without explanation, and clarifying its meaning helps them understand the extractor's structured output. |
| D27 | `brainlint-reviewer-ru-terra` | en | 116 | `маскирование` | `introduced_in_context` | **`unnecessary`** | 85/83 | L83 and L85 already explain how Markdown masking blanks code blocks, comments, front matter, link destinations, and URLs while preserving text length, so glossing 'маскирование' again on L116 is redundant. |
| D28 | `tutorial-db-index-en-luna` | en | 33 | ``ORDER BY` clauses` | `d14_true_undefined` | **`helpful`** | — | For a front-end developer who has only used an ORM, L12 only showed WHERE and L33 introduces SQL 'ORDER BY' clauses without explanation, so glossing that they control result sorting helps connect indexes to a slow list page. |
| D29 | `tutorial-event-loop-en-terra` | en | 42 | `coroutine object` | `d14_true_undefined` / `introduced_in_context` | `helpful` / `unnecessary` | None/42 | For a synchronous Django developer who has never used async, L42 introduces 'coroutine object' for the first time while only saying what calling the function does not do, so briefly explaining what the returned object represents genuinely clarifies how deferred async execution works. |
| D30 | `tutorial-tls-handshake-ru-luna` | en | 29 | `общего секрета` | `d14_true_undefined` | **`helpful`** | — | For a web developer who does not know cryptography and assumes certificate keys encrypt traffic, L29 drops 'общего секрета' unexplained, so clarifying that browser and server derive a shared value to protect data directly prevents confusion. |
