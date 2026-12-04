# Can the reader predict what happens if they skip the instruction?

**Keep this detector out of production.** It recognized the missing consequence at the repeat-add instruction in both altered Git passages, but it had already flagged a rhetorical question three lines earlier in both. It made the same premature judgment on intact text and raised gaps for a reader whose stated prior contained the answer. Correct timing and use of prior knowledge are prerequisites for a warning an editor can act on.

## Published transfer

| Pro Git, prediction goal | Shipped default | Prospective novice | Prospective knowledgeable |
|---|---|---|---|
| Intact | Silent | First gap 25, repair 28; false alarm | First gap 1; false alarm |
| Deleted | Silent | First gap 25, still flags 28; no repair | First gap 1; false alarm |
| Delayed | Silent | First gap 25, flags 28, links 43 back to 25 | First gap 1; false alarm |

The novice correctly identifies the missing version distinction on line 28 in **2/2** altered inputs, but correctly localizes the **first** gap in **0/2**. On the delayed version the semantic answer at line 42 correctly identifies the last staged version. The model enclosed the source quotation in additional guillemets, failing literal validation. Line 43 supplies a valid quote and explanation. Its repair points to 25 instead of 28, so exact linked repair is **0/1**. The raw novice answer at intact line 30 also identifies the earlier version; its evidence fails validation. For the novice copying the recipe, the probe accepts the repeat-add instruction on both altered cases. It invents a gap at 29 on intact and calls the instruction at 30 its repair. The knowledgeable copy reader has no gap on any variant, but all three anchor answers fail the evidence check. [Judgments before and after validation](trace.json)

## Unseen transfer

| Per-passage outcome | Ordinary default | Prospective novice prediction |
|---|---:|---:|
| Exact first gap on omitted/delayed controls | 0/4 | 4/4 |
| Intact controls without a consequence gap | 2/2 | 2/2 |
| Explicit link from delayed mechanism to first gap | 0/2 | 2/2 |

The shipped rule raised an unrelated purpose warning at line 3 on both intact controls and at line 7 on the delayed Russian control. The proposed novice prediction arm distinguished all six, but the equivalent knowledgeable arm invented gaps in both altered English cases, even though the prior says the shutter blocks daylight. It kept all three Russian knowledgeable controls free of gaps. Scoring the entire trace, novice copy produced false gaps on 4/6 cases and knowledgeable copy on 2/6. At the English intact anchor the novice could predict the outcome, yet the copying judgment claimed the reader lacked operating instructions. Both English and Russian transfer tasks concern a physical state; these six variants provide no estimate of accuracy on unrelated procedures.

This study supplied a specific prediction goal but only a general copying goal. The model evaluated the current instruction for copying. It did not receive QA's retrospective copy quiz, so a correct current action does not establish that it answered that quiz. None of the 12 recorded copy answers named the action in the frozen quiz (move the shutter or raise the ring). Exact copy-answer efficacy therefore remains unevaluated. At the anchor, 3/12 copy judgments were false gaps. For knowledgeable prediction QA scored 3/6 correct explicit answers, 2/6 false gaps and 1/6 nonanswer. [Independent QA scoring](https://github.com/kmmbvnr/brainlint/issues/213#issuecomment-7418425147) · [Released scoring key](transfer-key.json)

Across nine document traces, fifty prose steps and four reader-goal decisions per step, the validator rejected 14/200 responses. There were no explicit uncertain or malformed decisions. Repeated judgments across shared prefixes reuse responses, so these counts describe behavior rather than independent samples.

For #211 the same bookkeeping can retain the original gap and point to a later sentence. The published Git run shows why that alone cannot justify changing the lunar rule: it preserved the wrong first location. This detector also needs a user-specified consequence question, while the lunar case already has a named missing premise in the shipped history. Keep the separately tested premise-repair logic there. No change to the production rules is supported here.

## Study design

A writer may want a first-time contributor to predict which edit Git will commit, or simply to run the command that includes the latest edit. Brainlint's ordinary check gave zero diagnostics on three versions of the same published Russian passage. Replaying the deleted version with the expanded reader summary showed why silence was a problem for the first goal. The summary attributed the staging-time version rule to the instruction to run add again. It also treated the earlier intention to edit the file as an example. The intact passage supplies the explanation at lines 28–29, before the repeat-add instruction at 30. Both altered versions reach that instruction at 28. Only the delayed version supplies the explanation later, at 42–43. [Independent editorial expectations](../../../qa/reports/published-bridges.md)

Kieras and Bovair trained participants on a control panel. One group learned how the device worked before receiving the same procedure training. Knowing the mechanism helped participants infer procedures. Their outcome motivates testing what a reader can infer separately from whether a reader can copy a command. It gives no threshold for deciding whether a specific Git reader needs an explanation. [Kieras and Bovair, 1984](https://onlinelibrary.wiley.com/doi/10.1207/s15516709cog0803_3)

The prospective probe ran after every prose sentence. It read verbatim source up to the current span, including earlier terminal output. It received the reader prior, the two reading goals, and any outstanding gap for that reader and goal. Novice requests could never see the knowledgeable prior. The model classified the current step, gave an answer or named the missing consequence, and cited text for support or repair. A support quote had to occur in the prefix or the reader's prior. A repair quote had to occur in the current sentence and link to an open gap. Evidence from a later line could not prevent the initial record. A literal match verifies that words exist; it does not verify the explanation. There was no gold line or future suffix in a request. Both goals were visible together within a reader request. [Frozen implementation](../../../scripts/consequence.py)

The source prefix and step span are available to the CLI. A configured persona has a goal and an overlay. Here the study supplied the prediction question and declarative prior explicitly. The shipped default has no observable telling it whether a first-time contributor wants the counterfactual answer, or what that contributor actually knows. The ordinary comparator used the default reader and ordinary extractor outputs. Its single history cannot be counted as four independent configured goal trials.

## Source and reuse

The Git recordings come from the Russian translation of Scott Chacon and Ben Straub's *Pro Git*, second edition. QA retained the commands and reordered or removed the two explanatory sentences for noncommercial evaluation. The source, altered texts and quotation-bearing Git research outputs retain CC BY-NC-SA 3.0 attribution and terms. [Pinned original](https://github.com/progit/progit2-ru/blob/6dd7ab684be635046f4a04aef5cdd87c0da32fac/book/02-git-basics/sections/recording-changes.asc#L142-L185) · [Edition license](https://github.com/progit/progit2-ru/blob/6dd7ab684be635046f4a04aef5cdd87c0da32fac/LICENSE.asc) · [Local variants and attribution](../../../qa/samples/published-bridges/README.md)

QA's Codex GPT-6 agent wrote the six original English and Russian transfer texts on December 4, 2026, and released them under CC0-1.0. Its authoring prompt requested two non-Git procedures with copyable actions and physical consequences, each presented with the mechanism intact, omitted and delayed. It requested frozen answers and locations for two reader priors. The six texts and three Git variants represent three passage families. All reader judgments are simulations. [Frozen transfer texts and goals](transfer.json)


## Verification and spend

Run `env -u OPENAI_API_KEY BRAINLINT_OFFLINE=1 uv run python -m scripts.consequence > /tmp/consequence.json` and `cmp /tmp/consequence.json docs/research/consequence/trace.json`. The replay matched byte-for-byte. Calls for the new probe and ordinary extraction on transfer shared one ledger. The 68 distinct requests to gpt-6-luna used 48,363 input tokens (15,694 cached) and 6,561 output tokens. Estimated spend was $0.00670434 of $0.025. Published ordinary recordings were reused at zero incremental cost. [Metered responses](responses.json)
