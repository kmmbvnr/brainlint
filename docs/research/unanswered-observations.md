# When an instruction needs an unanswered observation

The first actionable gap in the short rail tutorial is the reset at line 7. The question at line 5 identifies the missing observation. An author can fix the sequence by putting the amber-light criterion before the reset. In the longer version those locations move to lines 11 and 9. The default question warning appears only in the longer version and points back to the question.

## Paired replay

We used the built-in reader, Markdown source with a heading, supplied question and closure signals, and the ordinary rules at `6d0aa2c`. Each cell below gives short / long line numbers. A dash means silence in both. Current findings were all QUD002. The experimental column checks the open set when an instruction **labeled as needing that observation** arrives. This is an oracle for the dependency link. The unresolved question alone cannot distinguish an instruction to reset the rail from one to copy its label.

| Change to the tutorial | Current warning | Dependency check at the instruction |
| --- | --- | --- |
| No answer before reset | none / 9 | 7 / 11 |
| Correct indicator before reset | — | — |
| Copy the label instead, no stop observation needed | none / 9 | — |
| Room-light detail before reset | none / 9 | 9 / 13 |
| Correct indicator after reset | — | 7 / 11 |

Counting the two lengths separately, the current rule identifies an unresolved question somewhere in 2/6 passages with a blocked action, locates the instruction in 0/6, and warns in 1/4 passages with no blocked action. With the dependency supplied, the incremental check locates 6/6 and warns in 0/4. The late answer closes the question at section end while leaving the earlier instruction unsupported when read. Report that earlier gap even if the author eventually gives the criterion.

Recommend testing whether extraction can link a specific instruction to a specific observation before changing default reporting. Require the instruction, the open question and any earlier answer as source anchors. Abstain on uncertain dependencies. Lowering the minimum section length would expose the harmless short inventory question and still miss the late-answer case. These ten variants share one scenario and supplied signals. They measure reporting behavior only. No reader observations or model calls were collected. Spend $0.

## Reproduce

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.unanswered_observations`. The first list gives the ordinary diagnostics and the second gives the experimental action lines.

The base text, long additions and repair come from the project's [QA fixture on #153](https://github.com/kmmbvnr/brainlint/issues/153). The remaining variations are original project controls under the repository MIT license, generated with Codex (GPT-6), 2026-12-04, from the instruction to test harmless opening questions and an observation needed before the next instruction. No external corpus text is reproduced.
