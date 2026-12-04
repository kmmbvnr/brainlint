# Paired news stories and reader warnings

Neither preregistered directional criterion passed. Across six full stories, elementary versions averaged 4.38 fewer novice warnings and 1.44 more expert redundancy warnings per 100 sentences than advanced versions. Both paired 95% intervals crossed zero. Changing the denominator to words reversed the novice point estimate. These are results from a restricted offline extraction proxy. They cannot establish production-model or real-reader performance.

| Elementary minus advanced, equal weight per story | Per 100 sentences, mean [95% interval] | Per 1,000 words, mean [95% interval] |
|---|---:|---:|
| Novice LOD001, LOD002, LOD003 and MEM001 | −4.38 [−11.73, 3.01] | +1.20 [−1.94, 4.53] |
| Expert RED001 | +1.44 [−0.30, 3.57] | +1.49 [0.67, 2.63] |

| Story | Elementary / advanced sentences | Novice warnings E / A | Expert warnings E / A | Difference per 100 sentences, novice / expert |
|---|---:|---:|---:|---:|
| Planet | 29 / 25 | 10 / 9 | 2 / 1 | −1.52 / +2.90 |
| Morocco | 27 / 51 | 8 / 10 | 1 / 1 | +10.02 / +1.74 |
| Goodbye fish and chips | 30 / 25 | 3 / 7 | 1 / 1 | −18.00 / −0.67 |
| Hillsborough | 38 / 34 | 7 / 10 | 2 / 2 | −10.99 / −0.62 |
| False memory | 34 / 45 | 3 / 8 | 2 / 3 | −8.95 / −0.78 |
| Switched Babies | 23 / 43 | 5 / 8 | 3 / 3 | +3.13 / +6.07 |
| **Total** | **181 / 223** | **36 / 52** | **11 / 11** | |

Only Planet moved in both predicted directions per sentence. Morocco and Switched Babies retained proportionally more novice warnings: the elementary Morocco article keeps the first mentions of power technology while cutting much of the construction and finance narrative. The shorter custody story retains legal terms including maintenance and custody while omitting examples of other cases. Planet shows the opposite denominator effect: the elementary passage contains one more novice warning but also four more sentences.

For food, Hillsborough and memory, the expert rate moved in the opposite direction. In the food article concrete numerical details and the survey design survive simplification; both versions produced just one window warning. Both Hillsborough versions repeat the reason police statements were edited, so both produced two warnings. The advanced memory story includes two annotated restatements compared with one elementary restatement. Across all 12 articles the model produced exactly one low-load expert window per article. There were ten additional paraphrase findings spread across the 12. Relative rates of these sparse warnings depend heavily on article length.

## Sample, annotation and reproduction

The pinned release has 189 distinct IDs at each level and 189 complete elementary/advanced pairs. We selected six by a deterministic hash of story ID and scored all 404 sentences, with 3,311 elementary and 5,334 advanced words. The sample and thresholds were recorded before scoring. The percentile intervals resample six complete paired stories with replacement 10,000 times (seed 64). They describe variation across these stories, conditional on one annotation set. [Protocol recorded on #64](https://github.com/kmmbvnr/brainlint/issues/64#issuecomment-7413356741) · [Counts by rule](counts.csv)

The research agent read both versions and prepared annotations independently of brainlint's output, with the level labels visible. There was one annotator and no independent human ratings. The offline extractor uses a manually selected topic vocabulary, exact surface aliases, sentence-specific definition and prerequisite labels, and backward links for paraphrases. It assigns other sentences distinct claim IDs. It omits full semantic extraction, implicit references and competing rhetorical roles. Both versions share a vocabulary, goal, settings and profiles. The specialist knows all selected concepts at level 2; the general reader knows the listed familiar subset. Those overlay and floor choices are assumptions. With this design the specialist's window often measures prior knowledge more than the value of a new fact. Keep the two reader outcomes separate. [Annotations](annotations.yaml) · [Replay](run.py)

The collection is by Sowmya Vajjala and Ivana Lučić (2018), released under CC BY-SA 4.0. The local analysis normalized Unicode with NFKC and removed the BOM. Obtain the originals from the source. The corpus-derived annotations here are provided under CC BY-SA 4.0 with the same attribution. No paid extraction budget was assigned or used; API calls and spend were zero. [Pinned release and terms](https://github.com/nishkalavallabhi/OneStopEnglishCorpus/tree/37f8db3945cd2f3cc0caafe45674147b224349be)

Run from the experiment's brainlint revision (base 6f04b4a) with dependencies installed. With the pinned corpus checkout already present, the following command runs offline. The CSV goes to stdout and the intervals to stderr.

```sh
BRAINLINT_OFFLINE=1 PYTHONPATH=src python docs/research/ose-pilot/run.py /path/to/OneStopEnglishCorpus
```
