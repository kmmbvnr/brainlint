# Why 19 annotated definitions never reached the writer

On frozen main `91817a3`, the ordinary CLI reproduced **334 diagnostics across the 12 complete D9 articles**. All 19 marked target phrases were present in the source and inside a processed sentence. **Zero produced an LOD003 candidate at that sentence.** Changing warning priority, removing duplicate suppression or widening the reporting window would therefore recover **0/19** on these recordings. The reader question often asks for a distinction, an example or a test. A dictionary gloss alone would leave some of these questions unanswered. [Original questions and judgments](../../../qa/reports/d9-replay/marks.csv)

## First point of loss

| Earliest evidenced problem relative to the annotated reader question | Marks |
|---|---:|
| Recorded extraction omitted the target or attached the words to another concept, a list or the wrong source span | 8/19 |
| Recorded extraction treated a named but unexplained item as introduced | 6/19 |
| A relevant used reference survived, but the unfamiliar-term evidence check returned an empty quote | 5/19 |
| First lost at sentence segmentation, warning ranking, postpass or rendering | 0/19 |

The classification assigns the earliest visible mismatch, even where a second obstacle would independently block the same warning. A raw ID already assigned to the wrong reference is an extraction error. In one case later canonical deduplication compounded the error. Classification of compound phrases is explicitly qualified below. These are engineering judgments against archived QA annotations, with no new observations of human readers.

## Per-mark evidence

Source locations below use original Markdown line and numbered splitter sentence. The corpus has no configured concept overlay for these readers. A level above zero in this table came from preceding sentences. “Taught” is the program's state bit. The [offline replay](replay.py) emits exact source offsets, raw references, canonical IDs and spans, mastery and prior mention, term eligibility, all pre-postpass candidates in rank order, and actual rendered messages for every target. Long line annotations can include several sentences. This audit locates the operative phrase within its sentence. The source texts, readers and provenance are in the [D9 corpus](../../../corpus/ai-docs/manifest.yaml).

| Document, line / sentence | Target and first loss | What the author actually saw in the target sentence |
|---|---|---|
| Airlint EN Astra 25 / s26 | **phonemes** was grouped with syllables under `pronunciation_lookup` (level 0). The record never represented a separate phoneme. | Open with the purpose of the backend output list (QUD001). It leaves the phoneme/syllable distinction implicit. |
| Airlint EN Astra 45 / s70 | **delimited modifiers**, exact ID and span, level 0, marked introduced by a statement that a checker recognizes them. | Explain the purpose of the syntax checks (QUD001). Load was a secondary candidate. |
| Airlint EN Astra 47 / s72 | **phonological word**, exact ID and span, level 0, marked introduced. The example gives a joining condition. It leaves the resulting token count open. | Explain or qualify a cross-word pronunciation premise (LOD002). It does not answer the token-count question. |
| Airlint EN Luna 68 / s35 | **phonemes**, exact used `phonemes`, level 0, untaught. Ordinary plural text gave the rule no term quote. | No warning. The hierarchy supplies containment but no unit definition. |
| Airlint EN Luna 95 / s62 | **repeated onset** had an exact surface but raw ID `articulation_stress_checks`, already taught at level 1. | Recall a dense consonant sequence (MEM001), a different list item. The reader asked for an example across words. |
| Airlint EN Luna 193 / s123 | **abstention cases**, exact used ID, level 0, untaught, no eligible term quote. | Answer the checklist question before section end (QUD002, postpass). An example of abstention might help, but pre-answering the checklist for every reviewer changes its purpose. |
| Airlint EN Terra 87 / s48 | **G2P output**: the used acronym maps to `grapheme_to_phoneme_conversion`, level 0, untaught, no eligible quote. This counts the acronym as a relevant candidate. The output structure was never independently represented. | No warning. The acronym expansion and approximation caveat already appear in this bullet. A useful edit would identify an output component the rule can trust. |
| Airlint EN Terra 110 / s75 | **repeated falls** was part of the whole rhythm list, attached to the taught `repetitive_rhythm` (level 1). | Name the earlier rhythm concept (MEM001). The request concerns which acoustic quantity falls. |
| Airlint RU Luna 50 / s18 | **фонемы**, exact used `phonemes`, level 0, untaught. No term quote. | State the purpose of the base level (QUD001). The reader asked what consumes air in the model. |
| Airlint RU Luna 85 / s51 | **CMUdict** marked introduced at level 0 in a line saying that a module uses it. | No warning. The dependency is named, its contribution to the check remains implicit. |
| Airlint RU Luna 98 / s65 | **pitch** marked introduced at level 0 in a table cell requiring pitch data. | Give a purpose for monotonous contours (QUD001). That does not identify the measured quantity. |
| Brainlint EN Terra 95 / s69 | **automated chunk** associated with the already taught `persona_configuration_fields` (level 1), rather than a performance level. | No warning. The level label is supplied. The reader asks what the person can do. |
| Brainlint RU Astra 21 / s16 | **уровне 0–1** has no raw reference to either mastery level. The record instead names the reader and the diagnostic ID. | No warning. The paragraph explains how to read a load count. The two underlying mastery states are a separate question. |
| Brainlint RU Luna 65 / s36 | **«холодной»** appears in the sentence, but raw `cold_knowledge` points to the word *знаний* and is marked introduced. | Put the purpose before the mechanism (QUD001). The reader asked for the observable change. |
| Brainlint RU Luna 78 / s46 | **informativeness_floor** is present raw, but shares the introduced `reader_personas` ID with `load_ceiling`. Canonical extraction retains only the latter surface. Prior for that ID is level 1, taught. | No warning. This combines raw identity collapse, incorrect introduction and canonical loss of the target span. |
| Brainlint RU Terra 25 / s17 | **активность понятий**, exact ID and span, level 0, marked introduced by a sentence listing what the system updates. | Explain the purpose of updating state (QUD001). It leaves activity versus knowledge unresolved. |
| Brainlint RU Terra 31 / s20 | **пороги нагрузки и информативности**, used combined-threshold ID, level 0, untaught, no term quote. This is partial coverage of the specific informativeness measure. | No warning at s20. Sharing a line with another sentence does not ground a definition. |
| Event loop EN Terra 43 / s9 | **awaitable operation**, raw introduced `awaitable_operation` (surface includes the article), level 0. The sentence explains what await does, without telling how to recognize an awaitable HTTP method. | Explain the conflict about blocking a thread (MIS001). Relevant to the article, insufficient for this reader's recognition task. |
| TLS RU Luna 45 / s23 | **цепочка подписей**, exact words mapped raw to `certificate`, level 2 and taught. A certificate and the signature chain are different objects. | No warning. The request also includes a troubleshooting decision about which certificate to inspect. |

In all six “introduced” cases the current reference fails the used-and-unexplained requirement regardless of its prior. In the five term-evidence cases a relevant unknown, untaught use exists, but the unconfigured prose lacks a form that the current code recognizes as terminology. The named flag alone is insufficient. Several wrong-ID cases additionally inherit teaching about another entity. The rule has no way to distinguish that from instruction about the actual term. [Eligibility and ranking](../../../src/brainlint/rules/decider.py) · [Literal term check](../../../src/brainlint/terms.py) · [Withdrawal and deduplication](../../../src/brainlint/rules/postpass.py)

## One upstream change per replay

For each mark independently, supply the literal target as a named **used** reference in its recorded sentence, removing any same-ID introduction. Reuse the exact-surface ID if available. Otherwise supply a fresh, previously unseen ID. The rest of that full document, including earlier teaching, later observations, empty configured vocabulary, and rule policy, is unchanged. This is a supplied observation diagnostic. Reusing a semantically wrong exact-surface ID can retain an erroneous taught state. A fresh ID can instead overstate novelty. Neither intervention estimates the performance of a live extractor.

Only **1/19** interventions displayed LOD003 at the marked phrase: the Russian `informativeness_floor` control. The unchanged rule recognizes that identifier's form and asks the author to define it on first use. The request would still need an explanation of the measured quantity. None of the other 18 displayed a definition at the target. On *pitch*, changing the extraction replaced a purpose warning with a missing-bridge warning. This changed advice without recovering the requested edit. The recordings show two separate problems worth testing: which exact object extraction represents, and what evidence downstream accepts for ordinary-looking technical terms.

## Cost of broadening the rule

The integrated CLI did emit **21 LOD003 warnings elsewhere**. In Russian at Brainlint Astra line 19 it asks to define the common English word *expert*, shown as an example persona ID. In English at Airlint Luna line 28 it asks to define the familiar filename README.md in a linked inventory. QA judged both requests unnecessary. At database tutorial line 31, explaining SQL WHERE as a filter could help the English ORM reader. At Russian Brainlint Luna line 17, a short invocation hint for uv could help the reviewer execute the first command. These useful warnings occur outside the frozen marks. [Per-warning independent judgments](../../../qa/reports/d9-replay/warning-diff.csv)

**Prospective test.** Freeze new bilingual passages before changing a rule. Use the same ordinary-looking noun first as a familiar label and then as a domain term whose missing distinction changes the next action. Include a version that supplies the distinction before use. Have independent reviewers mark the first useful edit or justified silence. Compare the ordinary CLI with one upstream observation that binds the exact phrase, its intended entity and whether it was explained. Preserve all downstream logic. Score correct source and actionable distinction together, plus false requests on the familiar and explained controls. A gain only on backticked identifiers would leave the prose problem unresolved.

## Reproduction

Run from the repository root with the project's locked dependencies. The script reads the committed source documents and existing #261 archive, replays all 12 documents through the ordinary CLI, and compares its ordered diagnostics with the instrumented run for each mark before applying the single-observation intervention. No extraction or API calls are made over the network. The annotation targets are research inputs only. This study changes no production code.

```sh
uv run python docs/research/definition-trace/replay.py /tmp/d9-definition-trace.json
```
