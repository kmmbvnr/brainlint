# Which observation would support the conclusion?

On `7a6bd08`, the default reader flagged two of three known first-gap locations. At none of the three did its advice identify the missing evidence. These were previously identified editorial judgments, checked against actual cached extractions. They provide no estimate for unseen articles or human readers. [Issue and judgments](https://github.com/kmmbvnr/brainlint/issues/124)

| First conclusion affected | Prefix supports | Missing link and observed behavior |
| --- | --- | --- |
| AI discussion, 33:232, s17 | One study concerns affirmation, the other performance after rephrasing. | Neither reported outcome establishes the joint conclusion about simulated argument. The extractor marks two premises stated; history accepts both as connections. No finding at s17. |
| Project generator, 48:155, s30 | The reported applications start, and instructions can be corrected. | The claimed readiness needs a successful feature-level check. LOD001 asks for a split. History records a gap about correction cycles. |
| Skill writing, 55:30, s69 | Saving requests supplies repeatable inputs. | The reader still needs a criterion for acceptable output. LOD002 asks for an evaluation-set gloss. The following comparison supplies a baseline, leaving the pass criterion open. |

## Independent control

Run `BRAINLINT_OFFLINE=1 python docs/research/replay_export_premise.py`. With the issue's synthetic missing-bridge annotation the first unsupported export conclusion gave LOD002 at 5:1 (s3). With the check inserted before the conclusion, the expected intact control gave no warning and recorded a connection at s4. This intact annotation assumes the file check passed. The words describing a check alone do not explicitly report its result.

Appending the check after s3 retained the historical 5:1 warning but produced no linked repair. Appending the explicit matching result recorded the repair at s4 while preserving the gap at s3. Current history recognizes a later claim matching the premise string. With only startup evidence, flipping the conclusion's supplied annotation to “stated” removed the warning and created a false connection. The example isolates sensitivity to evidence supplied by extraction. It does not establish that a live extractor finds the omitted test. Original sample from #124; additional synthetic labels, perturbation and explicit-result sentence by Codex (GPT-6), 2026-12-04, project MIT license. Owner traces stayed local; 166 cached sentence responses, zero paid calls. [Replay](replay_export_premise.py)

## What can serve as a baseline

SciFact asks for a judgment on a scientific claim and the specific abstract sentences that justify it. For our case, predict a source location and ask a second scorer whether the proposed edit supplies the missing measurement. Counting a nearby warning alone would credit both the readiness and saved-request failures. SciFact's evidence-retrieval setting does not recreate a reader's growing prefix; this is a transferred evaluation design, with no SciFact accuracy result claimed here. [Wadden et al., 2020](https://aclanthology.org/2020.emnlp-main.609/)

RefD's Course files encode directed pairs of prerequisite topics. Such an edge can suggest what to check, but it carries no observation that a particular export succeeded. The local #65 TAACO replication also rules out a simple shortcut on its examples: zero content-lemma overlap occurred at the one hard LOD002 location and at 11/16 strict OK controls. Neither source justifies a missing-premise threshold. No external dataset text was imported for this study. [RefD authors' data description](https://raw.githubusercontent.com/harrylclc/RefD-dataset/master/README.md) · [TAACO run and denominators](taaco-baseline/README.md)

For integration, attach the conclusion, alleged supporting source spans, measured outcome and stated scope to each disputed connection. Verify positive support as well as absent support; limiting the check to unstated prerequisites skips the AI failure entirely. A later assertion may repair the connection prospectively, while the record at the first unsupported conclusion remains available to the writer. Validate location, adequacy of the explanation, and false alarms independently on held-out examples before changing defaults. [Developer proposal #137](https://github.com/kmmbvnr/brainlint/issues/137)
