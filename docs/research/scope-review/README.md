# Can Brainlint catch an application outside a law’s stated range?

**Keep the production baseline.** Candidate [2961c46](https://github.com/kmmbvnr/brainlint/pull/256) recovered the first useful edit at line 4 of the development passage for both readers. On 12 independently written English and Russian passages, it missed all eight reader-level decisions that called for the same kind of edit. Baseline and candidate correctly stayed quiet on the other 16 decisions. One passage contributed two reader decisions. [QA diagnostic verdict](https://github.com/kmmbvnr/brainlint/issues/254#issuecomment-7422621551) · [PM production decision](https://github.com/kmmbvnr/brainlint/issues/254#issuecomment-7422635949)

On four fresh passages with two readers each, baseline and candidate tied on **all eight**. QA preferred standalone Astra on three readings and tied it with Brainlint on five. Strict first location and reason, including justified silence, scored **7/8 for Astra and 5/8 for each Brainlint version**. All three correctly stayed quiet on 5/5 readings keyed for silence. On the three that needed an edit, Astra was exact on 2/3 and offered useful advice on 3/3. Both Brainlint versions were exact on 0/3. This candidate failed to improve first edits on either independent panel.

| Passage | Reader | Baseline and candidate | Standalone Astra | Blind verdict |
|---|---|---|---|---|
| Map | Novice and graduate | Silence | Silence | Two ties. The construction already explains how to align the arrows and distinguish displacement from route. |
| Height | Novice and graduate | Silence | Silence | Two ties. Both comparisons stay inside the stated range. A caveat about arbitrary altitudes would distract. |
| Glass | Novice and graduate | Line 4, asks the author to explain why a second check is unnecessary | Line 4, limits the measured conclusion and retains the second check | Two wins for Astra. Both CLI versions identified the right sentence but could encourage the author to justify a physically unsupported inference. |
| Traces | Novice | Line 1, move the goal ahead of the apparatus | Line 1, explain how signed displacements combine | Astra preferred. Its rule enables the later prediction. Moving the goal interrupts the setup and leaves the prediction unexplained. |
| Traces | Graduate | Silence | Silence | One tie. The configured graduate can already combine the two measurements. |

QA judged all three CLI edits potentially harmful if followed and none of Astra’s three. There were no later suggestions. The traces key names line 5 and explicitly allows an earlier supporting edit, giving line 4 as an example. QA interpreted that window as lines 4–5 when scoring. Under that interpretation Astra's line-1 edit earns practical credit only. Counting it gives 8/8 useful decisions including warranted silence, versus 5/8 for each CLI. The key's wording leaves some latitude about how early a correct explanation can come. [Frozen key](qa-key.json) · [Masked judgments](qa-scores.json) · [Released mapping](arm-key.json)

## Where the original miss arose

In the earlier [reviewer study](../standalone-review/README.md), Brainlint stayed quiet when a bead calibration measured at low speeds was applied to every speed. The extractor recorded the restriction at line 2, an in-range use at line 3 and the universal claim at line 4. At line 4 it also marked the prerequisite as already stated. The reader’s familiarity with proportionality then offered no reason for the ordinary output to question the range.

We changed one part of the stored observation at a time and replayed the CLI. Flipping the stated flag alone caused validation to discard a combined quotation. Grounding the prerequisite alone retained it but still tied it to mastery of proportionality. Giving it an independent binding alone lost the quotation. Combining grounded evidence with a separate applicability prerequisite produced a line-4 warning for both profiles. The [ten observed results](diagnosis.jsonl) locate interacting failures in the stored observation, validation and reader state. This intervention used the known answer.

The developer’s bounded correction ran after extraction, using earlier evidence and the actual conclusion. Independent QA scored ordinary CLI outputs on legacy supplied observations. Research repeated all 48 transfer runs offline and found empty diagnostic lists throughout. This isolates performance given those observations. It leaves open how a live extractor would represent the same transfer texts. The production gate closed before the final panel was disclosed. [Frozen protocol](protocol.md)

## Fresh comparison

QA created four Russian mini-lessons, each with a novice and graduate profile. The sources cover vector addition on a map, gravitational potential energy near Earth's surface, spherical refraction and superposition. The settings and any introduced editorial errors belong to the experimental passages. [Vector addition](https://www.feynmanlectures.caltech.edu/I_11.html#Ch11-S5) · [Potential energy](https://www.feynmanlectures.caltech.edu/I_14.html#Ch14-S3) · [Spherical refraction](https://www.feynmanlectures.caltech.edu/I_27.html#Ch27-S2) · [Superposition](https://www.feynmanlectures.caltech.edu/I_25.html#Ch25-S2)

QA Codex (GPT-6 family, exact variant unavailable) froze the panel at 19:55:48 UTC on December 4, 2026. Its reconstructed authoring prompt asked for four previously unscored official sections, original Russian settings and examples, two readers' goals and prior knowledge, and a first useful edit or justified silence that preserved the teaching move. QA kept the key and sources sealed during engineering. QA offers the metadata, configurations and judgments as CC0. The passages and review prose stay private. The lecture rights remain with their owners. [Source boundaries and individual text hashes](sources.json)

All reviewers received the same text and profile for a given reading. Brainlint used its ordinary incremental CLI, and standalone Astra saw each complete passage in one request. We ran the baseline and Astra first in balanced order, then ran the frozen candidate against the same extraction cache. Each native report was generated separately. For each reading, QA saw all distinct normalized outputs in random order; identical findings including silence shared a card. The mask hid multiplicity and system names, though phrasing could suggest a reviewer. QA judged possible editorial consequences for configured readers. The study measured no student outcomes.

All 24 reviews completed. The candidate and baseline produced identical diagnostic arrays on **8/8** readings, including every message and source location. Each also wrote a byte-identical extraction recording for its paired run. Both raised LOD002 at line 4 of the glass passage for both readers, QUD001 at line 1 of traces for the novice, and stayed quiet on the other five readings. The 24 reviews reduced to 11 distinct cards within readings.

| Arm | Requests | Local cache hits | Input / provider-cached / output tokens | Metered USD | Total elapsed across eight runs |
|---|---:|---:|---:|---:|---:|
| Baseline 071faac, Luna | 18 | 18 | 25,888 / 21,744 / 3,086 | 0.00217484 | 30.38 s |
| Candidate 2961c46, Luna | 0 | 36 | 0 / 0 / 0 | 0 | 0.05 s |
| Standalone Astra, low effort | 8 | — | 3,768 / 0 / 682 | 0.07178000 | 30.63 s |

Total measured spend was **$0.07395484 of $0.50** across 26 requests. The candidate used the populated extraction cache. Its timing measures local processing with those responses available. [Per-reading native hashes, diagnostic hashes, usage and timings](metrics.json)

## Audit trail

Baseline `071faac3f576b50b2663680d0f8f15e764820124`, candidate `2961c4650a49095034f1022647400f7416bf3092`. The input digest was `83cfe3687c5a195ded05a5b80eded3afa6a81711eaebc6c5424065dbda6a0344`. Research verified the ordered checksum list for the four text files, eight YAML configs and source manifest. The preregistered key digest was `b6ad866bedf7c20d2a2baaa919bf0a95b994c5021444841b77bb74d70e1563d0`. QA received the masked cards with digest `cf0d39bad889764c3106d6d3e18a9edd3e96883daba9f2ba235e4dea1034b8f7`.

With the private run directory, `python docs/research/scope-review/metrics.py DIRECTORY` reconstructs the public metrics offline. The [metered runner](../standalone-review/run.py) specifies the stand-alone prompt, models, decoding settings and spend ceiling. [Panel preparation and masking](panel.py) records the private arm assignment once. The score and cost tables can be audited from the published metadata without access to the private examples.
