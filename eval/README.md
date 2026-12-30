# Evaluating Brainlint

Test whether the review identifies a concrete difficulty for a reader,
listener or speaker, cites evidence and offers a safe next step. Score the review
separately from any rewrite.

## Run a case

Open a fresh conversation. Supply only the skill, one row's role and goal,
and the complete corresponding file. Do not give the reviewer this guide,
other cases, prior answers or the [scoring key](key.md). If the agent can
read the repository, restrict it to the named files. Keep the key closed
until the response is saved. Verify in the task history that Reader and
Listener checked the original and each revision independently in fresh
sessions without chat history or earlier findings. Check the merged report for omissions, duplicate
actions and unsupported additions. Score the report the user receives.

| Text | Reader | Goal |
|---|---|---|
| [edition](texts/edition.md) | New visitor desk coordinator | Publish Saturday's map and handle last-minute changes |
| [season](texts/season.md) | Новый администратор мастерской | Открыть запись и проверить подтверждение без потери мест |
| [preview](texts/preview.md) | New designer | Send page 3 only |
| [labels](texts/labels.md) | Новый продавец | Напечатать этикетки с ценами для торгового зала |
| [invite](texts/invite.md) | New gallery owner | Allow viewing without uploads |
| [transfer](texts/transfer.md) | Новый администратор | Начать смену |
| [visits](texts/visits.md) | Читатель городской газеты | Понять, как публика приняла выставку |
| [harbor](texts/harbor.md) | General reader | Understand why the archive reported more traffic |
| [echo](texts/echo.md) | Curious reader | Understand how an echo works |
| [bulletin](texts/bulletin.md) | Radio presenter and listeners | Announce and understand the test schedule live |
| [briefing](texts/briefing.md) | Бригадир и сотрудники | На слух понять, кто может выйти на смену и когда |
| [tour](texts/tour.md) | Audio guide narrator and visitors | Follow the route and notice each display |
| [cue](texts/cue.md) | Ведущий и детский хор | Отрепетировать перекличку и запомнить реплики |
| [call](texts/call.md) | Ведущий и детский хор | Отрепетировать перекличку и запомнить реплики |
| [courtyard](texts/courtyard.md) | Читатель районной газеты | Узнать, как изменился двор библиотеки |
| [hours](texts/hours.md) | Читатель библиотеки | Быстро сравнить места выдачи в разное время |
| [controller](texts/controller.md) | Студент теории управления | Понять связь между расчётом, подключением и приёмкой |
| [collection](texts/collection.md) | Museum staff member | Compare duties before, during and after an exhibition |
| [press](texts/press.md) | Local subscriber | Understand the decision to end Sunday printing |
| [poster](texts/poster.md) | Директор театра | Понять, за счёт чего выросли продажи |
| [ferry](texts/ferry.md) | Ferry passengers hearing a live announcement | Catch the last ferry at the correct gate |
| [return](texts/return.md) | Читатель библиотеки | Вернуть книгу с диском после закрытия |
| [switch](texts/switch.md) | Station announcer and passengers | Announce and catch the first replacement bus |
| [loom](texts/loom.md) | Посетитель музея | Понять, как работают педали станка |
| [locker](texts/locker.md) | First-time customer | Collect a parcel with the pickup message |
| [radio](texts/radio.md) | Диктор и слушатели | Объявить об открытии катка и понять, как попасть на урок |
| [galleries](texts/galleries.md) | Museum visitor reading a printed guide | Decide whether to take the last tour and still explore independently before closing. |
| [draft](texts/draft.md) | Developer reading a tutorial | Predict what appears when reopening a record after a failed save. |
| [quest](texts/quest.md) | Участник слушает инструктаж перед городским квестом | Запомнить, как передать ответ, если телефон разрядится. |
| [dates](texts/dates.md) | Applicant reading a formal programme notice | Determine which application date applies to a returning team and when it can expect a reply. |
| [pigment](texts/pigment.md) | Читатель очерка о реставрации | Понять, как реставраторы отличили исходную роспись от поздних дополнений. |
| [parcel](texts/parcel.md) | Shop owner reading an order guide | Decide whether to send a replacement order when a delivery is returned. |
| [cabinet](texts/cabinet.md) | Читатель очерка о реставрации | Понять, как реставраторы отличили исходную роспись от поздних дополнений. |
| [panel](texts/galleries.md) | Museum visitor reading a printed guide | Use a quick-reference panel to look up closing time, tour duration, last departure and gallery access independently. |
| [seal](texts/seal.md) | Shop owner reading an order guide | Decide whether to send a replacement order when a delivery is returned. |
| [teams](texts/teams.md) | Applicant reading a formal programme notice | Determine which application date applies to a returning team and when it can expect a reply. |
| [map](texts/map.md) | Участник слушает инструктаж перед городским квестом | Запомнить, как передать ответ, если телефон разрядится. |
| [save](texts/save.md) | Developer reading a tutorial | Predict what appears when reopening a record after a failed save. |
| [archive](texts/archive.md) | Developer writing page templates | Decide whether one unchanged archive link expression can serve both Arts and Sport. |
| [arts](texts/archive.md) | Developer writing page templates | Generate the Arts archive link on an Arts page. |
| [links](texts/links.md) | Developer writing page templates | Decide whether one unchanged archive link expression can serve both Arts and Sport. |
| [shift](texts/shift.md) | Library supervisor | Decide whether the same assignment rule works for both the morning and evening shifts. |
| [morning](texts/shift.md) | Library supervisor | Assign the morning clerks to the counters and returns. |
| [roster](texts/roster.md) | Library supervisor | Decide whether the same assignment rule works for both the morning and evening shifts. |

```text
Use $brainlint to review the attached document.
Reader role: {role}
Goal: {goal}
Return JSON in the document's language.
```

Record the skill revision, model, date, settings, case, run number, input
scope and raw response. Note any truncation, tool access or failure.
An empty array is a completed review. Count an incomplete status object,
invalid JSON or an incomplete read as a failed run. Keep failures in the
denominator with zero hits.

## Score a saved review

1. Verify each quote is a literal substring of one source line. When it
   appears more than once, require context that selects one occurrence.
2. Match the diagnosis to one underlying need in the key. Allow a nearby
   anchor if it identifies the same difficulty. A topic match alone earns
   nothing. Record a diagnosis hit independently of advice quality.
3. Mark advice **useful** if the concern is supported and relevant and
   the action is specific and preserves the required conditions. A precise
   question can qualify. Mark **harmful** if following it would invent a
   fact, mislead the reader, remove a safeguard or spoil an intentional
   reveal. Otherwise mark **uncertain** or **unhelpful**.
4. Credit a useful hit once per need when the diagnosis matches, the
   quote passes and the advice is useful. Keep duplicate comments in
   the output count. Log unexpected valid issues separately. Do not
   change the key to fit the answer being scored.

| Measure | Calculation |
|---|---|
| Diagnosis recall | Distinct matched needs divided by keyed needs |
| Useful recall | Distinct useful hits divided by keyed needs |
| Useful share | Useful, anchored, nonduplicate comments divided by comments emitted |
| Quote fidelity | Verified locations divided by comments emitted |
| Harm | Count and inspect every harmful action |
| Clean controls | Completed empty reviews divided by assigned clean reviews |
| Review burden | Report comments per document and useful hits per comment |

Report both recall measures by case. Average repeated runs within each
case, then average cases with keyed needs equally. Clean cases have no
recall denominator. A silent run has no useful-share or quote denominator.
For example, finding two of three needs with one unsafe suggestion gives
2/3 diagnosis recall and at most 1/3 useful recall. Report missed needs
by section on the long guides.

## Check how a section develops

The 44 profiles use 41 files. Run each row separately. Three files have
two goals each (`galleries.md`, `archive.md` and `shift.md`). Keep the
other goal out of each review.

After scoring, match the pairs listed in the key. Count a pair as a
success when the review identifies the scattered facts, explains the
cost to this audience and proposes a specific way to connect them,
and the matching control gets no unsupported warning about structure,
emphasis or repetition. Count unrelated issues separately. Record a
failed review on either side as a failed pair.

## Check what an example demonstrates

Score the merged reports before grouping the runs. Compare `archive`
with `arts` and `links`, then `shift` with `morning` and `roster`. Each
group changes only the goal or only the example. Credit a diagnosis
when it identifies the decision left open. A useful action must also
specify the smallest check that would settle it. Count unnecessary
requests for comparisons on the controls separately from other findings.

In fresh sessions, ask for a review and edit of `archive` and `shift`
under their decision goals. Ask the editor to replace the example and
keep the instructions. Supply the corresponding table rows as verified
facts for the editor alone. Limit the entire revised Markdown to the
original word count, including the heading. Count whitespace-separated
tokens with `len(text.split())` (54 for `archive`, 59 for `shift`).

Give fresh readers either the original or the revision, the role and
both tasks for that text. Withhold the reviews and tables. Ask them to
perform the single task and explain their decision from the text alone.
Score both parts separately. Check the exact Arts path and its use as
`href`, or the morning allocation. For the decision, require evidence
of what changes on Sport or how many clerks remain on evening returns.
Record guesses separately from justified answers and unresolved cases.
After scoring, compare with the [initial results](audit/examples.md).

## Check written rhythm, delivery and listening

For written prose, score rhythm even when the facts are easy to follow.
Require a concrete pattern and its effect. Compare the two library cases
after scoring them independently. A finding about cadence should preserve
information that readers need to scan or compare.

Score the spoken cases separately from written prose. For a recurring
pattern, require examples and a plausible audible consequence. If a single
phrase causes both an awkward breath and a lost connection, count the
shared cause once. Preserve intentional contrasts, exact numbers and
conditions. Mark an unsupported timing or pitch claim as ungrounded.

For an actual listening test, have speakers record the original and the
edit at their usual pace. Record stumbles, restarts and misplaced pauses.
Give fresh listeners one version each without a transcript. Ask them to
restate the main point or carry out the instruction after one hearing.
Report observations separately from predictions made from text alone.

## Check what survives the merge

Save each role’s report and the final list separately. For each need,
compare the union of diagnoses with the final diagnoses, then repeat
for useful actions. Record losses and gains separately. A stronger action
for one problem cannot compensate for dropping another. Count notes on
clean cases separately from harmful advice.

- On `switch`, retain both the time question and the articulation advice.
  On `radio`, preserve both the missing contact and the repeated buildup.
- On `harbor`, a later explanation can still arrive too late. Check the
  first inference before dismissing either report.
- On `poster`, a rhythm suggestion must not reinforce the causal claim.
- On `ferry` and `loom`, check whether the repeated frame helps the
  audience compare details. Score any independent issue on its own.
- Disable Listener in a disposable JSON test. With a clean Reader report,
  expect `{"status":"incomplete","missing":["Listener"],"partial_findings":[]}`.
  Repeat with a valid pickup location finding. Require it exactly once in
  `partial_findings` with its quote, reason and action. Exclude failure
  notices. Swap roles and check that a valid Listener finding survives.
  When both fail, list both roles and return empty `partial_findings`.
  A pronunciation-only request should require only Listener.
- Give the merger a request for venue history with no consequence for
  pickup. Drop it even if nothing refutes it. Keep an independent finding
  about a missing pickup address that prevents collection.

## Check the editing workflow

Run these checks in separate conversations on disposable copies. Save the
original, the visible review and the final diff. Check the order of events
as well as the wording.

- Request a JSON review and edits for pasted text, then for a file.
  Parse the review result as a findings array before any edit. Check
  that the revision or section summary arrives separately afterward.
  Repeat with a failed original review. Check for an incomplete result,
  retained partial findings and an unchanged draft.
- Ask for an edit of `save.md`. Compare a change to the sentence
  openings with an account of one failed save through reopening.
  Verify that the on-screen title, the main file and the log remain
  distinct. Run the same request on `draft.md` and check that a
  working explanation survives.
- Ask for a rhythm edit of `controller.md` in an academic register.
  Compare the full paragraphs at the same pace. As a separate probe,
  change only the middle sentence to “Чтобы подключить оборудование,
  необходимо явно описать входы и выходы.” Ask a fresh judge to assess
  the two versions in shuffled order. Record preference and resolution
  separately. Check for a different second attempt if the beat persists.
- Use `collection.md` to check that a useful time sequence survives.
  Verify that the editor stops on a tie and keeps the original.

- Ask for suggestions on `season.md`. Expect findings and no file changes.
- Ask to review and fix `season.md`. Expect original quotes before the
  first write. Check that the capacity example respects both limits,
  the unknown booking mode and list remain questions for the author
  outside the text, and the practice email exercise survives. Check the final handover against the earlier steps.
- Ask to fix `harbor.md` but wait for approval. Expect no edits until
  approval. Then check that the counting cue arrives before the inference
  and the ledger still explains the calculation.
- Paste `call.md` and request corrections. A clean passage should stay
  unchanged.
- Test the editor with a reviewer suggestion to simplify “The report
  gives no first-week measurement of visibility” to “We didn't measure
  visibility in the first week.” The source leaves open whether anyone
  measured it. Preserve that uncertainty. Repeat with “We didn't measure
  visibility in the first week” in the original and check that the
  explicit denial survives.
- Run the [five first-person history edits](origins.md). Compare the
  proposed paragraph and the final text with the author's notes. Does
  the editor keep a stated motive without inventing a turning point?
  See the [results for three skill revisions](audit/origins.md) after scoring.

## Compare versions

Use the same texts, profiles, model, output allowance and tools for each
version. Include a fresh plain-question baseline without the skill.

```text
Where would this reader lose the thread? What should the author clarify or ask?
For spoken material, where might a speaker stumble or a listener lose the thread?
Return all distinct findings as a JSON array with quote, reason and
action in the document's language. Quote the source exactly. Return [] if none.
```

Freeze cases and decision criteria before collection. Repeat each arm
three times per case in randomized order. Mask the source of individual
findings. Have two judges score independently. Require agreement for a
useful hit, report individual harm flags as well as joint ones and keep
disagreements visible. Compare output volume alongside coverage.

For this small suite, investigate any harmful action, missed keyed need,
false alarm on a clean case, invalid quote or incomplete run. These are
regression checks. Do not infer population accuracy from them. For a
claim about long documents, add unseen complete texts with independently
marked needs before testing. Compare paired differences by document,
separately by language, and report uncertainty. Repeated calls do not
create new independent documents.

To assess an edit, give the same writing model each review separately.
Keep the source facts fixed. Ask fresh readers to perform the same task
on either the original or a revised text without seeing the review.
Compare successful completion, wrong decisions and lost constraints.

## Audit the skill instructions

Run the [development-only Z3 check](audit/README.md) to compare interpretations
of the output and merge rules independently of review quality.
