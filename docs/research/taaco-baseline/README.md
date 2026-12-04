# Can adjacent lexical overlap identify a failed reading step?

TAACO scored 56/56 adjacent English sentence pairs from the 15 golden passages at brainlint revision `25612e5`. The 71 sentences yielded 56 pairs because each passage's opening has no predecessor. All pairs aligned to exactly two spaCy sentences. Each target rule had **one** hard-positive anchor. No lexical metric separated the three diagnoses from ordinary transitions.

| Current sentence label | Pairs | All-lemma overlap | Content-lemma overlap | Noun overlap | Argument overlap |
|---|---:|---:|---:|---:|---:|
| REF001, en-11 s1→s2 | 1 | 0.250 | 0 | 0 | 0 |
| MEM001, en-03 s8→s9 | 1 | 0.200 | 0.182 | 0 | 0 |
| LOD002, en-02 s2→s3 | 1 | 0.133 | 0 | 0 | 0 |
| Hard OK for every reader, median [range] | 16 | 0.143 [0, 0.500] | 0 [0, 0.333] | 0 [0, 0.500] | 0 [0, 0.500] |

A pair is positive if at least one reader has that hard verdict. Each pair counts once, even when multiple readers agree. Strict controls require hard OK with no alternatives for all three readers. The remaining 37 pairs are still in the CSV with scores. Other findings, soft judgments and mixed expectations exclude them from the strict comparison. Each fraction divides the count of distinct lemmas from the predecessor repeated in the current sentence by the number of distinct predecessor lemmas in that category. TAACO's argument category includes nouns and pronouns. [Pair-level data and source IDs](pairs.csv)

- **REF001.** The undefined badge and the next, all-OK transition in the same passage both have zero content overlap. A low score cannot tell whether an earlier passage identified a referent.
- **MEM001.** The bare reference has positive content overlap despite the long gap since the relevant idempotency concept. An adjacent score sees the intervening topic. The one strict control in the same passage scores 0.250 on content overlap.
- **LOD002.** The Git inference has zero content overlap. No strict comparison anchor exists in the same story. Eleven of 16 pooled controls also score zero. A valid step can change vocabulary, while a missing premise can connect familiar terms.

If zero content overlap served as the alarm, it would catch the REF001 and LOD002 anchors, miss MEM001 and flag 11/16 strict controls. Zero noun overlap would catch 3/3 positives and flag 13/16 controls. The control ranges include every positive on every measure. These counts support using TAACO to describe surface continuity; they supply no basis for a diagnosis threshold or a general accuracy estimate. [Golden expectations](../../../tests/golden/README.md)

## Method and access

We ran the unmodified headless entry point at TAACO commit `ae5340c5385be849095f840004d70509d4732749`. The authors distribute the 2.1 series under CC BY-NC-SA 4.0. This was a noncommercial research comparison. The English model package declares MIT. The runner enables adjacent sentence overlap for all, content, noun and argument lemmas; it disables semantic spaces. One input file per golden pair contains the preceding and current sentence on separate lines. TAACO parses each line and computes overlap across the resulting sentence list. No headings, code blocks or earlier paragraphs enter the comparison. [Pinned software and license](https://github.com/LCR-ADS-Lab/TAACO/tree/ae5340c5385be849095f840004d70509d4732749) · [Runner](run.py)

Tested with Python 3.12.13, spaCy 3.8.7, en_core_web_sm 3.8.0, NumPy 2.5.5, Click 8.1.8, Typer 0.15.4 and PyYAML 6.0.4. The headless module also opens the release's adjective, noun and verb lists at startup. Install dependencies and keep the release, lists and model outside this repository. From brainlint, using that environment's interpreter, run the following. With the local resources installed, analysis uses no network or paid calls.

```sh
python docs/research/taaco-baseline/run.py /path/to/pinned/TAACO /tmp/taaco-pairs.csv
cmp /tmp/taaco-pairs.csv docs/research/taaco-baseline/pairs.csv
```
