# Concept review from the reference cases

Issue #4. Reviewer: QA. Input: [docs/CONCEPT.md](../../docs/CONCEPT.md) at `f9ca592` and the 14
reference cases in [tests/golden/](../../tests/golden/).

Method: I read each case top to bottom as each of its three personas, stopping at every sentence
before reading the next one. Then I wrote down the verdict a correct tool should give and checked
whether the concept, as written, would produce it. Where the concept says nothing, says two
things, or would give the wrong verdict, it is a finding below. Case references are
`<case> s<N>` (sentence N).

Each finding has a proposed decision. The PM can accept or reject findings by number in #4.

Status: all 17 findings were accepted as D11–D18 (docs/CONCEPT.md, "QA concept review (#4)"). This
review uses the D7 code names; D8 replaced them with rule ids (`overload` LOD001, `missing_bridge`
LOD002, `cold_reference` MEM001, `redundant` RED001, `misconception_clash` MIS001, `unmotivated`
QUD001).
Numbers in proposals are marked `assumption` (D6) unless they come from a case.

## Summary

| # | Finding | Proposed decision | Affects |
|---|---|---|---|
| 1 | "Too complex / missing bridge" is one decision with two different fixes | Two codes: `overload` and `missing_bridge` | dev, research |
| 2 | Extraction is asked for "missing bridges", which is a difficulty judgement (against D1) | Extraction returns `prerequisites`; the decision layer decides what is missing for whom | dev |
| 3 | The load ceiling counts "bridged" elements and does not say what level 1 counts as | Load = new + cold elements; level ≤ 1 counts as new; bridges are checked separately | research, dev |
| 4 | Decay makes an expert's prior knowledge go cold; a named reminder is not distinguished from "the same key" | Decay only text-learned activation; prior level ≥ 2 never goes cold; cold reference needs an unnamed or bare reference | dev, research |
| 5 | Window aggregation is undefined beyond two examples | One root cause, one warning; suppression only if the example covers the dense concepts; anchor rules | dev |
| 6 | Several codes can fire on one sentence for one persona | At most one finding per persona per sentence, with a priority order | dev |
| 7 | Role exemptions protect examples and analogies, which is exactly what bores the expert | Expert `redundant` only at window level, message "can skip", never "delete" | dev, research |
| 8 | The report does not know who the article is for | Persona file marks the primary audience; others are informational | dev |
| 9 | The role list has no place for tutorial steps, consequences, motivation or paraphrase | Add `instruction`, `claim`, `motivation`, `paraphrase` | dev |
| 10 | The recap exemption has no conditions; a fake recap escapes | Recap exempt only after distance or a heading and only if it summarises preceding concepts | dev, research |
| 11 | Headings are not part of the "text read so far" | Headings are read text and open questions | dev |
| 12 | Misconception clash needs persona knowledge inside the shared extraction (against D2) | Pass the union of misconceptions as a watch list; extraction says contradicts / addresses | dev |
| 13 | The divergence table has four rows and misses the middle-persona pattern | Add rows; fall back to per-code advice | dev |
| 14 | "Unmotivated answer" has no operational definition | Defined via open questions, headings and the persona's level | dev, research |
| 15 | Concept IDs in persona overlays and in extraction are not tied together | The overlay inventory is the extraction vocabulary; extraction also says whether a reference names the concept | dev |
| 16 | Code is skipped by the splitter, but tutorials put the key step in code | Code is read text, not a sentence; findings never anchor in code | dev |
| 17 | "Raise mastery on use in examples" has no amounts | Definition → 1, worked example → 2 (`assumption`), calibrate | research |

## Findings

### 1. "Too complex / missing bridge" is one decision with two different fixes

**Evidence.** `en-01-overload s2` has five new terms; the fix is to split the sentence or introduce
the event loop first. `en-02-missing-bridge s3` and `ru-02-missing-bridge s2` contain **no** new terms;
the fix is to add a step ("all history is local", "a changed layer rebuilds every layer after it").
A message "too complex, split this" on `en-02 s3` would be `right-place-bad-message` by the rubric.
The divergence table's first row ("complex / complex / complex → broken logic or hidden jump →
rewrite") mixes the two as well.

**Proposed decision.** Two codes with separate messages: `overload` (count of new and cold elements
over the persona's ceiling; fix: split, introduce earlier, add an example) and `missing_bridge`
(a prerequisite of this step is below level 2 for the persona and the text has not supplied it;
fix: add the step, naming it). The golden cases already use both codes.

### 2. Extraction is asked for "missing bridges", which is a difficulty judgement

**Evidence.** Architecture, layer 1: extraction returns "hidden prerequisites / missing bridges".
Whether a bridge is *missing* depends on the reader: in `en-02 s3` the step "history is local" is
missing for the novice and present for the expert (level 3). If the extractor decides what is
missing, it decides for its own (expert) reader, which is trap 1 and contradicts D1.

**Proposed decision.** Extraction returns `prerequisites`: the concepts (canonical IDs) and short
propositions the step relies on, whether or not the text stated them, with a flag
`stated_in_text: true|false`. The decision layer fires `missing_bridge` for a persona when a
prerequisite is not stated and the persona's level on it is below 2.

### 3. The load ceiling counts "bridged" elements and does not say what level 1 counts as

**Evidence.** Persona pace: "load ceiling (new + cold + bridged elements per step)". Counting
bridges as load means `en-02 s3` (one bridge, no new terms) could only fire as overload if the
ceiling is 1, which would flag almost every sentence of `en-07`. For the target reader of
`en-01 s2`, three of the five concepts are at level 1 ("heard of") and one at 0; reading as that
persona I cannot say how the parts fit, so it must fire. If level 1 counted as known, the load would
be 1 and it would not.

**Proposed decision.** Load = number of distinct concepts in the sentence that are, for this
persona, at level 0 or 1 (new) or cold (finding 4). Bridges are not load; they are finding 1's
separate check. `assumption`: level 1 counts as a full new element until research calibrates a
weight.

### 4. Decay makes prior knowledge go cold, and the cold reference ignores how the concept is referenced

**Evidence.** `en-03-cold-reference s9`: "the server sees the same key". The novice and the target
reader lost the idempotency key seven sentences ago; the payments expert knew it before reading and
did not. The concept decays "activation of concepts not mentioned recently" with no exception, so the
expert would also get a cold reference. Also, the problem in s9 is partly that the reference is
bare ("the same key"); "the same idempotency key from step 1" would be fine for the target reader.
`ru-06-recap s9` mentions `Cache-Control` eight sentences after s1, and it must not fire because the
recap *is* the reminder.

**Proposed decision.** Activation decay applies to what the text taught. A concept whose prior level
in the overlay is ≥ 2 never goes cold for that persona within one article. A cold reference fires
when activation is below the threshold **and** the reference is not self-reminding: it does not
name the concept, or names it without restating what it is. Sentences with role `recap` never fire
`cold_reference`. Thresholds (sentences, decay rate) are `assumption` for research.

### 5. Window aggregation is undefined beyond two examples

**Evidence.** The concept gives two examples (a breather after a dense paragraph; a dense sentence
followed by an example). The cases need more:
- **Downstream consequences.** `en-01 s3`, `en-06 s3`, `ru-01 s3` fail for the novice *because*
  the previous sentence failed. A second warning repeats the first.
- **Suppression must check coverage.** `en-07 s1` is dense for the novice and must be suppressed
  because s2–s3 work through every part of it. An example that illustrates only one of three new
  concepts should not suppress the warning.
- **Anchoring.** `ru-02 s2–s3`: the reader may notice the gap at the claim (s2) or at the payoff
  (s3). `en-05`: expert boredom belongs to the section, not to one sentence.

**Proposed decision.** (a) One root cause, one warning: once a persona has a finding on sentence N,
a following sentence whose only problem is a reference to sentence N's unresolved content does not
get another finding of the same code. (b) A dense sentence is suppressed only if the next 1–2
sentences have role `example`/`analogy` and reference every concept that made it dense
(`assumption`: window 2). (c) A finding anchors on the sentence where the reader fails and carries
`related` sentence IDs for the cause. Window-level findings (finding 7) carry a span over the window.
The golden format's `window` field expresses this tolerance.

### 6. Several codes can fire on one sentence for one persona

**Evidence.** `ru-04-unmotivated s1` for the novice is both unmotivated (no question yet) and dense
(three new headers). In the reordered `ru-07 s3` the same headers no longer lose me, because I know
why they exist. So the root cause is the missing question, and two warnings would bury it.

**Proposed decision.** At most one finding per persona per sentence. Priority:
`misconception_clash` > `missing_bridge` > `unmotivated` > `cold_reference` > `overload` >
`redundant` (`assumption`, to check on real texts). Lower-priority signals go into the JSON report
as `also` for debugging, not into the text report.

### 7. Role exemptions protect examples and analogies, which is exactly what bores the expert

**Evidence.** Trap 2 says zero concept delta is filler only for `filler`/paraphrase roles, so the
analogy in `en-05 s4` and the example in `en-07 s2` are exempt. Correct for the novice: the analogy
is where it clicks. But the divergence row "ok / ok / redundant → tighten or collapsible note" needs
the expert to be bored *somewhere*, and in `en-05` the expert is bored by the whole section,
including the analogy. A per-sentence "this analogy adds nothing, cut it" would make the article
worse for the audience. Conversely, if the floor is checked per sentence, every definition in a
beginner article fires for the expert (`en-03 s3–s8`, `ru-06 s1–s9`), which floods the report.

**Proposed decision.** Role-exempt sentences (`example`, `analogy`, `recap`, `open_question`,
`transition`) never get a per-sentence `redundant`. For a persona, `redundant` from the
informativeness floor fires only at window level: ≥ 3 consecutive sentences below the floor
(`assumption`), reported once over the span with the message "experienced readers can skip; consider
a collapsible note or a skip link", never "delete". Per-sentence `redundant` stays for role `filler`
and `paraphrase` (findings 9, 10) and applies to all personas.

### 8. The report does not know who the article is for

**Evidence.** In `en-05` the expert finding is useful if the article is for mixed readers and noise
if it is a beginner tutorial. In `ru-01 s2` the novice's overload matters only if novices are in the
audience. The divergence table prescribes fixes ("footnote", "tighten") without knowing whom the
author is writing for, so it can advise hurting the primary reader to please a boundary one.

**Proposed decision.** The persona file marks exactly one persona `audience: primary` (default:
`target`). Findings for the primary persona are warnings. Findings for other personas are
informational, shown in the divergence view, and their fix must not make the text worse for the
primary persona. The golden cases assume `target` is primary.

### 9. The role list has no place for tutorial steps, consequences, motivation or paraphrase

**Evidence.** Roles are definition, mechanism, example, analogy, recap, transition, open_question,
filler. Tutorials are full of steps the reader performs (`ru-05 s1–s2`, `en-06 s1–s2`, `en-03 s7`),
consequences after "therefore" (`en-02 s3`, `ru-02 s3`), concrete motivation (`en-01 s1`,
`ru-04 s4`) and restatements (`en-04 s4`). Trap 2 already mentions "redundant paraphrase" roles, but
no such role exists. Forcing these into `mechanism` or `filler` makes the exemptions wrong.

**Proposed decision.** Add `instruction`, `claim`, `motivation` and `paraphrase`. `paraphrase` is
a restatement of the previous 1–2 sentences and is the per-sentence redundant role together with
`filler`. The golden cases use these roles.

### 10. The recap exemption has no conditions; a fake recap escapes

**Evidence.** `ru-06 s9` (after eight sentences and a heading "Итог") must not fire for the novice or
the target reader. `ru-03 s5` "Таким образом, можно с уверенностью сказать, что логирование — это
важно" looks like a recap and summarises nothing but sentence 1's cliché; it must fire. `en-04 s4`
"In other words…" restates the sentence right before it and drops half its meaning; it must fire for
the target reader. A role label alone cannot separate them.

**Proposed decision.** A sentence gets the recap exemption only if (a) it references at least two
content concepts introduced in the preceding section or window, and (b) it comes after a section
boundary or at least 5 sentences (`assumption`) since those concepts were introduced, or their
activation has decayed. Otherwise extraction's `recap` is treated as `paraphrase` (if it restates
the last 1–2 sentences) or `filler` (if it references no content concept).

### 11. Headings are not part of the "text read so far"

**Evidence.** `en-04 s1` "In this section, we will talk about caching" is redundant only because the
heading already says "Caching". `en-02`'s heading "Why switching branches is fast" opens the question
that s1–s3 answer; that is why the golden expectations treat s1–s2 as motivated. The concept talks about sentences
and section boundaries but does not say headings are read.

**Proposed decision.** Headings are read text: concepts they name count as referenced, and a
heading phrased as a question (or as "Why …") opens a question for finding 14. Headings are never
anchors for findings.

### 12. Misconception clash needs persona knowledge inside the shared extraction

**Evidence.** D2: one extraction per sentence, shared by all personas, and personas differ only in
state. But "this sentence contradicts what the reader wrongly believes" requires comparing the
sentence with the persona's free-text misconceptions. If the decision layer does it per persona with
an LLM, that is a second, persona-specific LLM call; if code does it, it has nothing to compare.
The cases also need **contradicts and addresses** kept apart from **contradicts without
addressing**:
- must not fire (the text corrects the belief explicitly): `en-02 s1`, `en-03 s5`, `en-07 s3`,
  `ru-04 s4`, `ru-06 s3`;
- must fire: `en-06 s2` (const object mutated silently), `ru-05 s3` (second SELECT sees the
  other client's commit);
- a vague hint is not addressing: `ru-05 s4` "Так работает уровень изоляции по умолчанию".

**Proposed decision.** The persona file's misconceptions get IDs. The union of all personas'
misconceptions goes into the single extraction call as a numbered watch list (persona-independent
input, so D2 holds). For each item extraction returns `contradicts`, `addresses` (states that the
belief is wrong, or explains the surprise) or nothing. The decision layer fires
`misconception_clash` for personas holding that misconception when the sentence contradicts it and
neither it nor the next sentence addresses it (`assumption`: window 1).

### 13. The divergence table has four rows and misses the middle-persona pattern

**Evidence.** `ru-05 s3` gives ok / clash / ok: only the target reader holds the misconception.
`en-02 s3` gives missing / (soft) missing / ok, and `ru-04 s1` gives unmotivated / unmotivated / ok.
None of these rows is in the table, and "complex" does not distinguish codes (finding 1).

**Proposed decision.** Key the diagnosis on the pattern of codes, not on "complex/redundant". Add
at least: "ok / X / ok → specific to the main audience, fix in the main text"; "X / X / ok → expected
for an expert-written step, fix for the audience" (with finding 8). When no row matches, show each
persona's per-code advice instead of guessing a diagnosis.

### 14. "Unmotivated answer" has no operational definition

**Evidence.** `ru-04-unmotivated` and `ru-07-question-first` have the same facts and personas in a
different order. ru-04 must fire on s1–s2, ru-07 must not fire anywhere, and the open question in
`ru-04 s3`/`ru-07 s1` must never count as filler. The concept lists "unmotivated answer" and
"questions opened and closed" but does not say when a reader "has the question". The expert has the
question already (knows the purpose), and the heading can open it (finding 11).

**Proposed decision.** A sentence with role `mechanism` that introduces a concept at level < 2 for
the persona fires `unmotivated` if no open question (from a sentence, a question-heading, or a
preceding `motivation`) is linked to it, and only on the first such sentence of a run. A persona
with level ≥ 2 on the concept never gets `unmotivated`. `open_question` sentences are never
`redundant`.

### 15. Concept IDs in persona overlays and in extraction are not tied together

**Evidence.** Overlays use author IDs (`idempotency_key`, `cache_control`). Extraction is to return
canonical IDs, but nothing says canonical against what. Without a shared vocabulary, "the same key"
(`en-03 s9`), "этот отпечаток" (`ru-06 s5`) and inflected Russian forms ("Диффи — Хеллмана",
"индексом") will map to IDs that no overlay has, and every such concept becomes level 0 for every
persona. Finding 4 also needs to know whether the reference **names** the concept.

**Proposed decision.** The union of the personas' overlay concepts (ID + label + optional aliases)
is passed to extraction as the vocabulary. Extraction maps references to it and marks anything
else as `new:<id>`, which counts as level 0 for every persona. Each reference also returns
`named: true|false` (the concept's name or alias appears in the sentence) and the surface span.

### 16. Code is skipped by the splitter, but tutorials put the key step in code

**Evidence.** #3 skips code blocks. The cases keep code inline, but in a real tutorial the `const`
mutation of `en-06 s2` or the `SELECT` of `ru-05 s1` usually sits in a fenced block, and the
misconception clash happens there.

**Proposed decision.** Code blocks are not sentences and never carry findings, but they are part of
the text read so far, passed to the extraction of the next prose sentence. A finding caused by a code
block anchors on the first prose sentence after it, with the code block's span in `related`.

### 17. "Raise mastery on use in examples" has no amounts

**Evidence.** In `en-07` the novice meets `closure` at level 0, reads a definition and two example
sentences. If the example does not raise the level, a later sentence about closures counts them as
new again and fires overload; if it raises them to 3, the novice becomes an expert after one example.

**Proposed decision.** `assumption` until research calibrates: a definition sets the persona's level
to at least 1; a worked example that references the concept raises it to at least 2; nothing in a
single article raises a concept to 3. Research to confirm or replace with a sourced value
(knowledge tracing in the concept's prior work).

## Notes for the developers

- The cases use the verdict codes, roles and persona fields from findings 1, 9 and 12 as proposed.
  If the PM rejects a finding, the affected cases change with it.
- The YAML is designed to be loaded as is: see [tests/golden/README.md](../../tests/golden/README.md)
  for the format and the semantics of `strict`, `window` and `alternatives`.
