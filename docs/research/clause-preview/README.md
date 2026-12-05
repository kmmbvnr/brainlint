# Does clause order or structural preview change the writer's first edit?

On 18 matched English and Russian readings, bounded structural preview improved the first writer action from **10/18 to 16/18** relative to a clause reader with the same manually supplied dependencies. All six gains came from recognizing answers already visible in the document structure. The ordinary CLI, run with uniform descriptive observations, stayed silent on all 18 and was correct on 12. This comparison supports testing automatic binding of visible answers. It does not justify changing the shipped reader. [Prospective protocol](protocol.md) · [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/280#issuecomment-7431778064)

| Frozen QA measure | Ordinary CLI | Linear clauses | Clauses + bounded preview |
| --- | ---: | ---: | ---: |
| Correct first action or justified silence | 12/18 | 10/18 | 16/18 |
| Correct first action, clause-order/mixed sentence | 4/6 | 4/6 | 4/6 |
| Correct first action, structure varied with prose fixed | 6/10 | 4/10 | 10/10 |
| Useful delayed question preserved | 2/2 | 2/2 | 2/2 |
| Needed edit located on the right clause | 0/6 | 6/6 | 6/6 |
| Exact span, including punctuation boundary | 0/6 | 4/6 | 4/6 |
| Warranted silence | 12/12 | 4/12 | 10/12 |
| Correctly recommended moving a specific existing later answer | 0/4 | 0/4 | 0/4 |

The language breakdown was identical. For each language, first-action scores were 6/9, 5/9 and 8/9. Of three needed edits per language, both clause controls found all three, two with exact offsets. Neither targeted the wrong sentence or the wrong semantic clause. On the unsupported mixed inference they included the final period outside the adjudicated span. Scoring credited a request to supply the missing rule at the correct place; four cases had a better, separately scored edit that moved the author's existing answer.

**Clause order.** When a conclusion followed an irrelevant observation, the clause controls identified the unsupported instruction in 2/2 languages. When the instruction came first and its supporting reason followed immediately in the same sentence, both controls recorded a real prefix gap but also recommended revising the sentence in 2/2. QA judged the completed sentence adequate. A reader waiting for the next clause is insufficient evidence for an author warning. A deliberate opening question followed by its answer produced no edit in any arm.

**Structure.** Each language had the same body under five layouts. A heading naming only the topic provided orientation. A heading stating the actual rule, a visible list entry giving the rule, and a displayed code mapping each provided the needed destination. The linear control requested an edit on all ten readings. The bounded control kept the six already-supported cases and flagged the four genuinely premature actions. Its first advice asked the writer to state the destination earlier. It did not point to the existing later answer. These were rendered research recommendations. The shipped first finding changed on zero readings in this experiment.

**What each prefix contained.** The linear input consisted of completed prose clauses, represented by exact source spans and manually coded facts. The bounded input also admitted inspected structural spans that had ended before the current clause. No hypothetical scroll-ahead was allowed. The four later body answers were unavailable at the earlier actions. Truncating the file at each clause end reproduced all 84 prefix traces and decisions across the two controls. All 44 references to prior evidence ended before the current clause started. QA identified no future evidence in 36 inspectable arm-readings. The ordinary output exposed no comparable evidence trace. Offsets in the local replay are half-open Unicode code-point intervals.

## What the ordinary replay can establish

QA provided texts and profiles, without extraction recordings. We split the Markdown with the shipped splitter, supplied each prose sentence as a claim and each explicit question as an opener, and invoked the ordinary CLI. No dependency or expected edit was supplied to that arm. Both research arms instead received manually coded clause roles, required relations, evidence spans and prewritten edit wording. The six paired preview gains isolate evidence visibility conditional on those inputs. No fresh extraction or observed reader behavior was evaluated.

As a separate check, the published #278 README recording produced 18 ordinary findings with its four crossed profiles, starting with QUD001 at line 3. It still flagged missing answers at lines 57 and 65 despite the commands in nearby fences. The actual extractor context can include a preceding fence and the current section heading. Merely exposing bytes does not establish that the downstream decision links an answer to the right task. This historical run is outside the 18-reading denominator. [Prior recording and analysis](../question-ownership/README.md)

**PM recommendation.** Test automatic, source-grounded binding of structural answers on independent layouts, with a title-only negative and a wrong-operation preview. Separately preserve the transient first-gap trace while delaying the writer decision until the sentence is complete. A later source can justify a retrospective move suggestion only after it is read. The next comparison should require that actionable move where the answer already exists.

## Reproduction and provenance

QA Codex (GPT-6 family) independently authored the bilingual passages and reader profiles on 2026-12-05. The authoring task was to vary routing clause order, mixed evidence and visible structural previews while keeping the body fixed, and to freeze first edits, transient difficulty and source bounds. The panel was released for local evaluation and aggregate-only publication. Inputs digest 00fca313620806176a496b110c81652cfe299865e486e364901d7bcab713c198. The held key locked at e3ca0440f2b23f0a08af6de4f5014d2e74b3b1ca9471877d2672c528d47e7799 and the 54 masked first-action scores at 7c1fdfeeba02c0847e0a11bf30b55a81e949551a5cd2e971e049a60bc322dc02. The protocol preceded predictions. All comparisons used offline replay at c1066b4, zero live calls and $0 spend.

The local archive contains the frozen blind directory and the researcher's separate coding file. The generic runner reconstructs CLI records, paired controls and the prefix truncation checks from those two inputs. Expected output SHA256 is 01df205c2c397df0085dcaa3d0f85fd81eab7848dcc608c428e1ca13b2b6f67f.

```sh
PYTHONPATH=src python docs/research/clause-preview/replay.py /private/tmp/qa280/blind /private/tmp/280-coding.json | shasum -a 256
```
