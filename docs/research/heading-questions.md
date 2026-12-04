# Two residual questions in a procedural article

On `c675b39` the default reader finished the owner's how-to article with two residual questions after 34 offline cache hits. Only one represents a duplicate. No article text or recordings are included here. [Research issue](https://github.com/kmmbvnr/brainlint/issues/110)

| Origin | Replay | Reader judgment |
| --- | --- | --- |
| Heading at line 21 | The pipeline opened heading-2. The extraction at s7 opened s7.q1, a paraphrase about why the defaults fail. At s9 the explanation of agreeableness closed s7.q1 alone. | The two IDs ask for the same cause in this context. The section supplies an explanation and goes on to discuss the second failure mode. Carry the grounded closure across equivalent IDs; preserve both anchors in history. |
| Transition at line 35 | S19 promises a name for the problem. Its extraction opened s19.q1 asking for that name. S20 names an approach to addressing the problem. Later prose describes the problem and the remedy. | The extraction reasonably represents the literal promise. The text does not supply a name for the fault. Keep this question open; a writer could clarify the transition by announcing a remedy instead. |

The current causal-heading fallback requires a mechanism and an explicit result clause linked to a stated premise. It does not propagate an explicit closure from a separate question ID. Decide equivalence by whether a grounded answer to one would answer the other at the same scope: same requested relation, event, participants and conditions. Topic overlap alone gives no such guarantee. Two failure modes can need two pieces of evidence even when two question IDs represent a single inquiry. [Pipeline](../../src/brainlint/pipeline.py) · [Developer proposal #120](https://github.com/kmmbvnr/brainlint/issues/120)

## Redistributable controls

Run `BRAINLINT_OFFLINE=1 python docs/research/replay_heading_questions.py` in the project environment. Two sentences per case. With a jammed float and a paraphrased heading, current code leaves one heading open; expected zero. With an otherwise identical heading about sinking, current and expected are one: a bent guide explains jamming, not sinking. In the naming pair the named repair leaves the fault-name question open (1); an explicit name for the fault closes it (0). These four controls agreed with the expected final count in three cases. The two naming labels were specified in advance, so they test downstream behavior given an extraction. They do not measure extractor accuracy. The answer-deleted hatch control from #99 also left one evidence question open when only a definition remained. [Float and naming controls](replay_heading_questions.py) · [Hatch procedure](observation-answer.md)

The four new cases and labels are original, generated together by Codex (GPT-6) on 2026-12-04. Prompt: create shareable same/different heading controls and a fault-versus-remedy naming pair for #110. Repository MIT license. One recorded article, one default reader, zero live calls and $0 spend.
