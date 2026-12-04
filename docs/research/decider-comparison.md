# Choosing a decision layer for brainlint

On the 15-case holdout, the per-persona Decisions layout preserved 142/150 hard OK judgments, compared with 44/150 for code. It found 7/19 expected hard findings among the eight rules tested, versus 6/19 for code. Six further expected findings used rules outside the experiment. The gain on clean sentences therefore does little to solve missed warnings. Keep code for prerequisite and question checks, and trial Decisions for undefined terms and redundancy. The PM owns the production decision. [Issue #24](https://github.com/kmmbvnr/brainlint/issues/24)

## Comparison design

Each reader saw the current sentence, its recorded extraction, their persona and the reader state immediately before the step. Code maintained the same state for every method. The prompt received no expected verdict, annotation, case title or later sentence. One layout sent a separate request for each reader. The shared layout sent all three readers together and asked a separate predicate for each rule and reader. Code supplied sentence anchors and resolved competing positives in D15 order. The experiment measures the winning rule for a reader at a sentence or accepted window. It does not measure the wording or precision of a highlighted phrase. [Recorder](../../scripts/record_decisions.py) · [Scorer](../../scripts/score_decisions.py)

The original comparison fixes the 20 #23 cases (98 sentences, 294 reader-sentence pairs) and its seven rules. A separate six-sentence check isolates RED002 using two #8 cases. The expanded comparison uses all 30 production extraction fixtures from #36 (144 sentences, 432 reader-sentence pairs) and evaluates all eight predicates on every sentence. REF001, QUD002 and QUD003 contribute expected findings to the expanded denominator, although none of the compared implementations emits them. [Golden cases](../../tests/golden/README.md) · [Production recordings](../../tests/fixtures/golden)

Thresholds fit repetition one only. Original fit cases were EN 01, 02, 04, 05, 06 and RU 04, 05, 07, 08, 09. The expanded fit adds EN 11, 12 and RU 13, 14, 15. The remaining cases form the holdout, 10/20 or 15/30. Each CORS and WAL reordering family stays in one partition. Some related bilingual passages span partitions, and cases share personas. Generalization to unrelated articles needs independent readers and documents. The isolated RED002 check fits EN 12 and tests RU 12.

For each rule and layout, the scorer maximizes hard-window F1 over thresholds 0.25, 0.5, 0.75, 0.9, 0.99, 1 and 1.01, breaking ties by fewer false positives and then proximity to 0.5. With zero hard positives in fit it uses 0.5. These grid and tie choices are experimental assumptions. The scorer fits predicates separately, then applies winner priority. A refusal abstains on that predicate. A hard hit accepts the QA alternatives and window, counting a repeated window once. A false positive counts an unexpected rule in a hard window. Soft agreement requires an accepted outcome and zero unexpected rules. [Golden scorer](../../tests/golden_runner.py) · [Fitted thresholds for 20](decider-comparison/thresholds.csv) · [Fitted thresholds for 30](decider-comparison/expanded-thresholds.csv)

The hybrid starts with the code candidates, including lower-priority signals. It substitutes a shared predicate for LOD001 within one element of the ceiling, MIS001 when extraction marks a belief, QUD001 for a mechanism, and RED001 for filler or paraphrase. In the expanded experiment it also consults RED002 on any non-instruction. The full shared response is reused wherever any reader triggers a gate. This measures the exact gated decisions and estimates their cost from the corresponding timed requests. A narrower prompt or a different gate would be a new experiment.


## What each rule should use

Counts below come from repetition one of the expanded holdout. Each cell gives **hard hits / hard misses / false positives**. The recommendation names the next implementation to evaluate. A rule with zero hits still needs repair before its warnings can be relied on.

| Rule | Code | Shared Decisions | Per-persona Decisions | Hybrid | Recommendation and reason |
|---|---:|---:|---:|---:|---|
| LOD001 | 0/1/1 | 0/1/0 | 0/1/0 | 0/1/0 | **Code.** Every method missed overload. Inspect concept extraction and higher-priority winners before changing the load ceiling. |
| LOD002 | 2/0/0 | 2/0/13 | 2/0/8 | 2/0/0 | **Code.** It recovered both missing bridges without a false alarm. Both positives were Russian. |
| LOD003 | 2/0/105 | 1/1/3 | 1/1/4 | 2/0/117 | **Decisions**, shared, as a candidate. Its three false alarms make review practical on this set, at the cost of one missed positive. Two positives are insufficient to set a release threshold. |
| MEM001 | 0/2/0 | 0/2/5 | 0/2/0 | 0/2/0 | **Code** for further work. Every method missed both cold references. Check the replayed referent and cold state on those cases. |
| MIS001 | 0/2/13 | 0/2/0 | 0/2/0 | 0/2/0 | **Hybrid** for a targeted trial. Semantic confirmation removed 13 false clashes. It also lost one of two fit hits. No method recovered a held-out clash. |
| QUD001 | 2/0/3 | 0/2/2 | 0/2/2 | 0/2/0 | **Code.** It caught both English unmotivated answers. Three false alarms warrant review of motivation and heading linkage. |
| RED001 | 0/8/0 | 4/4/13 | 4/4/0 | 0/8/0 | **Decisions**, per persona. It found four of eight redundant steps with zero false alarms. The filler/paraphrase gate missed all eight. |
| RED002 | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | **Decisions** for further validation only. Code has no goal predicate. Shared Decisions found 2/2 English fit positives, but the holdout has no hard positive. The independent passage check below shows the threshold does not transfer. |

The rule choice affects competing findings. For example, suppressing MIS001 allowed more lower-priority LOD003 warnings in the hybrid. Combining individual recommendations into one mixed decider needs a fresh joint evaluation. REF001, QUD002 and QUD003 had respectively 3, 6 and 3 hard positives across the full 30 cases. They are outside the #23-plus-RED002 rule set. All were missed.

## Results by language

Each entry gives hard finding hits / expected hard findings (including out-of-scope rules in the expanded table), false positives, preserved hard OKs / hard OKs and soft agreements / all soft windows. The CSVs include every rule, language, partition and repetition, including zero-support groups. [Original scores](decider-comparison/scores.csv) · [Expanded scores](decider-comparison/expanded-scores.csv)

| Holdout | Language | Method | Hard findings | False positives | Hard OKs | Soft agreement |
|---|---|---|---:|---:|---:|---:|
| 20 cases | EN | code | 2/4 | 46 | 8/51 | 1/7 |
| 20 cases | EN | shared | 0/4 | 10 | 43/51 | 3/7 |
| 20 cases | EN | individual | 0/4 | 10 | 42/51 | 2/7 |
| 20 cases | EN | hybrid | 0/4 | 42 | 12/51 | 1/7 |
| 20 cases | RU | code | 2/13 | 29 | 16/38 | 3/8 |
| 20 cases | RU | shared | 6/13 | 10 | 29/38 | 6/8 |
| 20 cases | RU | individual | 4/13 | 12 | 29/38 | 5/8 |
| 20 cases | RU | hybrid | 2/13 | 28 | 17/38 | 3/8 |
| 30 cases | EN | code | 4/12 | 84 | 19/94 | 1/7 |
| 30 cases | EN | shared | 1/12 | 26 | 74/94 | 3/7 |
| 30 cases | EN | individual | 1/12 | 9 | 90/94 | 2/7 |
| 30 cases | EN | hybrid | 2/12 | 80 | 23/94 | 1/7 |
| 30 cases | RU | code | 2/13 | 38 | 25/56 | 3/8 |
| 30 cases | RU | shared | 6/13 | 10 | 47/56 | 6/8 |
| 30 cases | RU | individual | 6/13 | 5 | 52/56 | 5/8 |
| 30 cases | RU | hybrid | 2/13 | 37 | 26/56 | 3/8 |

The 20-case holdout contains zero hard LOD003 positives. It shows a reduction from 58 false positives for code to 13 for shared Decisions, but cannot establish sensitivity. The 30-case comparison adds two held-out English positives. On each holdout every method gave the same winning verdict twice for every reader-sentence pair (153/153 original, 222/222 expanded). Recorded refusals occurred twice among 8,304 predicates in the original-plus-supplement run and 22 times among 13,824 expanded predicates. Two repetitions on one date measure short-term repeatability only.

## Off-goal passages

The isolated #8 golden check used the six additional extractions recorded before #36 landed. Each method had 9 reader-sentence pairs per language. Both Decisions layouts and the hybrid identified 2/2 English off-goal labels and preserved 7/7 English OKs. On the Russian useful-aside control, shared Decisions preserved 8/9 OKs, per-persona Decisions and the hybrid preserved 9/9. Code defaulted to silence throughout. In the expanded eight-rule evaluation, priority and the production extractions changed those results. [Isolated scores](decider-comparison/scores.csv)

As a separate transfer check, we sent only each marked passage and its assigned persona for the six RED002 marks in #8's document annotations. This has one real evaluation persona per passage, no replay state and no negative controls. At the isolated threshold of 0.5 the single-persona predicate hit 1/2 English and 3/4 Russian marks in both runs. One English passage produced a refusal twice. At the expanded single-persona threshold of 0.9 it missed all six. This check measures recall on selected passages and cannot estimate false-positive rate. [QA annotations](../../corpus/ai-docs/annotations/) · [Source and license manifest](../../corpus/ai-docs/manifest.yaml) · [Goal responses](decider-comparison/annotated-goals.jsonl)

## Runtime and spend

These are **projections for 200 sentences and three readers**. The API columns scale the sum of measured client request durations to a sequential article, averaged over both runs. Six workers collected independent replay requests. A live pipeline that overlaps calls can have different wall-clock time. Extraction, network retries and author-facing report generation are excluded. Cost is shared across predicates within a request, so assigning the same cost to every rule would overcount. The CSVs give sentence and request counts, elapsed request seconds and usage-based dollars by language. [Original traffic](decider-comparison/traffic.csv) · [Expanded traffic](decider-comparison/expanded-traffic.csv)

| Layout | 20-case USD / seconds | 30-case USD / seconds |
|---|---:|---:|
| Code | $0 / 0.003 | $0 / 0.0025 |
| Shared Decisions | $0.0893 / 128 | $0.0869 / 129 |
| Per-persona Decisions | $0.1050 / 330 | $0.1082 / 331 |
| Hybrid | $0.0867 / 125 | $0.0849 / 127 |

Code time uses the median of five local replays timing only RuleDecider.decide, scaled to 600 persona calls. Hybrid estimates reuse the timings and usage of the selected shared calls. Its gates selected 141/144 expanded sentences per run. The timing difference from shared Decisions is consequently small.

**Estimated spend was $0.47531 of the $2 cap.** The original runs including the isolated supplement used 832 Decisions calls ($0.193406), the expanded runs used 1,152 ($0.280836), and the independent goal check used 12 ($0.000394). Six Responses extractions cost approximately $0.000670 at the repository estimator's rates. One rejected synthetic request returned HTTP 400 and no usage. There is no invoice reconciliation. Decisions estimates price the reported regular, cached-read and 30-minute cache-write tokens at $0.10, $0.01 and $0.125 per million respectively. [Decisions guide](https://developers.openai.com/api/docs/guides/decisions) · [Luna pricing](https://developers.openai.com/api/docs/models/gpt-6-luna)

The six extraction calls set `store: false`. Decisions rejected that field, so the PM authorized its omission on public text-only QA inputs. OpenAI lists no default application-state retention for Decisions subject to prompt-cache exceptions. Standard abuse-monitoring retention can extend to 30 days. Project ZDR status was unverified. [PM decision](https://github.com/kmmbvnr/brainlint/issues/24#issuecomment-7410654630) · [OpenAI retention controls](https://developers.openai.com/api/docs/guides/your-data#storage-requirements-and-retention-controls-per-endpoint)

## Reproduce offline

From the repository root with project dependencies installed, run the command below. It extracts production commit `612c0ae44dee9b2496c6ea115d8ff7be387fbaa5` (the #36 merge on main) into a temporary directory. This pins rules, reader state, golden cases, scorer and extraction fixtures. The script overlays the research runner and its recordings, runs both scopes offline and compares all seven CSV files byte for byte. Later changes to production rules can otherwise introduce predicates absent from the recordings. [Replay script](../../scripts/replay_decider_comparison.sh)

```sh
uv run --offline bash scripts/replay_decider_comparison.sh
```

The live recorder and separate passage check contain the exact prompts. All sampled text came from existing repository QA sources. The decision recordings used `gpt-6-luna` on 2026-12-04. [Golden source notes](../../tests/golden/README.md) · [Passage check](../../scripts/check_annotated_goals.py)
