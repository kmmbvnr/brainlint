# Public-passage check with actual extractions

The general reader received **four warnings across two intact passages**. Following any of the four would make the introduction or worked example harder to read. In a paired test the tool correctly located a newly inserted reference to a nonexistent rule. This is evidence from two short passages and one reader profile.

## What was checked

Both samples used the built-in English primary reader, with no supplied domain vocabulary. I read the energy passage as a beginning physics student and the Python tutorial as a programmer learning Python. I ran the actual extractor on `6f04b4aede5c4a45111b323ffc399a00c7596f1b`, then reused its responses for the reader-summary review on merged main `25612e54427918fe4b5370e7da96c3e8dd907233`.

| Local Markdown input | Selection and preparation | Sentences | Calls / hits | Input / output tokens | Estimated USD |
| --- | --- | ---: | ---: | ---: | ---: |
| energy.md | Original section heading and opening two consecutive prose paragraphs of Feynman I §4-1. They announce, name and state the law before the longer analogy. | 7 | 7 / 0 | 8,343 / 814 | 0.001241 |
| python.md | Complete Python 3.13.18 tutorial §4.1, including the interactive transcript and final cross-reference. | 7 | 7 / 0 | 8,333 / 894 | 0.001280 |
| python-broken.md | Identical §4.1 plus one original sentence pointing to a rule the tutorial never introduced. | 8 | 1 / 7 | 1,344 / 139 | 0.000204 |

Total estimated **$0.002725** for 15 calls, with zero cached input tokens billed at the discounted rate. The seven local cache hits in the third run incurred no calls. Model `gpt-6-luna`, prompt `extract-v2`. Sources are [Caltech, chapter 4 §4-1](https://www.feynmanlectures.caltech.edu/I_04.html#Ch4-S1) and [Python tutorial §4.1](https://docs.python.org/3.13/tutorial/controlflow.html#if-statements) ([PSF license](https://docs.python.org/3.13/license.html)). The restricted passage and recordings stay local.

## Writer’s verdict on every finding

| Input, position | Rule | General reader’s verdict |
| --- | --- | --- |
| Energy 3:142 | LOD002 | **False positive.** The opening tells me why the author chose this law. Explaining that theoretical physics involves reasoning adds no step needed to follow the invariant. Keep the introduction moving. [#94](https://github.com/kmmbvnr/brainlint/issues/94) |
| Python 3:65 | RED001 | **False positive.** “For example:” announces the transcript immediately below. Its extracted role was filler. Cutting the signpost would weaken the transition from prose to code. [#92](https://github.com/kmmbvnr/brainlint/issues/92) |
| Python 21:1 | QUD001 | **False positive.** I have just seen several branches in one example. The next sentence tells me which parts are optional. Starting a new motivating question would interrupt the answer. |
| Python 21:70 | LOD001 | **False positive.** Expanding the keyword and explaining how it reduces indentation is one useful step. Separating the pieces would make the keyword harder to remember. |
| Broken Python 25:1 | REF001 | **Useful.** “Apply the calibration rule described above before choosing a branch.” No such rule appears earlier. The finding quotes “calibration rule” and points to its first and only occurrence. The original three findings were unchanged. |

I found no indispensable missing bridge in the selected energy introduction. For Python, a first-time reader who has never seen another language’s branching syntax may want a gloss of the switch/case comparison on line 21. That is a debatable miss for the broad general profile. It is secondary to preserving the worked example.

## What the reader summary communicated

On the merged revision the energy takeaway correctly describes an invariant and cites line 5. But the next three learning bullets reproduce three sentences from that paragraph. One starts with a pronoun and another repeats the takeaway. The Python takeaway correctly connects `elif` to avoiding indentation at line 21, then a learning bullet repeats it. At narrow widths this pushes open questions down the screen. Keep the source references and show each distinct idea once. [#93](https://github.com/kmmbvnr/brainlint/issues/93)

The broken version still says “No questions left open.” That faithfully reports its question state. The missing calibration rule appears only in diagnostics. A writer who wants to know everything that remains unclear needs both views.

## Reproduce or audit

Use a clean directory. Write UTF-8 with LF, one paragraph per line and a blank line between blocks. For energy use a level-one heading and the two paragraphs specified above. For Python omit heading numbering, use the heading `# if Statements`, strip inline HTML markup, collapse prose whitespace and keep the transcript verbatim in a tilde-fenced Python block. The broken variant appends a blank line and the sentence quoted above. SHA-256 prefixes for the three inputs in table order were `f52fca8c9a50`, `7f8ac42b084f`, and `c028adbc7aa4`.

```sh
# Repeat for energy, python, python-broken. Use the same local cache in all three.
brainlint check "$sample.md" --record "$sample-record.json" --format json > "$sample-result.json"
BRAINLINT_OFFLINE=1 brainlint check "$sample.md" --backend replay --fixtures "$sample-record.json" --reader-summary
```

All three intact/broken file checks exited 1 for findings. The second command requires the local recording and makes zero model calls. A fresh live extraction may differ. The table records observed extractions, not hand-authored fixture labels.
