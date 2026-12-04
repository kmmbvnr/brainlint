# The novice warning after a direct correction

Keep the second edited sentence at line 17. It tells the novice that JavaScript finishes the current script before the timer callback runs, and explains the printed order. Adding another explanation in response to MIS001 would repeat that information. Running the example with Node printed `now` and then `later`. The first edited sentence alone, about scheduling the timer, leaves the timing unresolved. [Timer behavior](https://developer.mozilla.org/en-US/docs/Web/API/Window/setTimeout) · [QA baseline and source](../../../qa/reports/readme-first-use.md)

| Prefix at line 17 | Ordinary novice MIS001 | Belief-specific comparator | Frozen editorial judgment |
| --- | --- | --- | --- |
| Original 17:1, observed print order | Silent | Contradicts | Unexplained outcome |
| Original 17:26, waits for current script | Silent, extracted as addressed | Contradicts, quotes previous sentence | Direct correction |
| Edited 17:1, schedules the timer | Warns | Neutral | Retain unresolved warning |
| Edited 17:38, explicitly states execution order | Warns again | Contradicts | Direct correction |

The ordinary column replays the two actual #165 extract-v3 recordings with the example profiles and computed rules. The shipped extract-v2 demonstration, a separate recording on the original text, emits novice MIS001 at **both** original locations. The prospective classifier would keep the unnecessary warning on the target edit (1/1). Used on its own, it would also lose the first edited warning. On the two known repairs the ordinary pipeline warned unnecessarily on 1/2, and the comparator labeled 2/2 as contradictions. One comparator quotation fails the required current-sentence check. Rejecting that quotation permits abstention there but still misses the edited repair, whose quote is accurate.

## Fresh domains

Across ten distinct fresh prefixes, the ordinary pipeline missed 4/4 genuine unresolved clashes. The candidate missed 0/4. Both direct repairs produced no ordinary warning (0/2 unnecessary), but neither cleared the stored belief. The candidate correctly marked 2/2 repairs with exact current-sentence evidence. On the two partial explanations and two unrelated corrections, it issued 1/4 spurious clash labels and marked 0/4 as repairs. The ordinary pipeline stayed silent on all four. Candidate three-way agreement with frozen labels was 9/10. A blanket suppression of a second consecutive clash would lose both genuine follow-on clashes on these passages if the first and second clashes had been extracted.

Five of ten raw ordinary extractions actually proposed a watched relation. All five used the belief text in the ID field, including one with an ID prefix. The exact-ID canonicalizer discarded them. This explains why the ordinary pipeline was silent even on the two fresh direct corrections. The fresh controls use a generic watch ID and one belief per reader. The example uses descriptive IDs and multiple beliefs. The experiment cannot isolate the effect of the ID name or estimate production prevalence. [Follow-up on constrained IDs](https://github.com/kmmbvnr/brainlint/issues/178)

**Recommendation.** Preserve the ordinary default. Neither replacing the ordinary relation detector nor using the candidate solely to clear a warning fixes the actual edited passage. Test constrained watch IDs, explicit current-sentence boundaries and a source-grounded replacement rule on unseen examples before another integration decision. The prospective fresh controls came from the same researcher who froze the labels and prompt. They cover two English domains and do not constitute independent reader validation.

## Replay and spend

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.direct_repair > /tmp/brainlint-171.json`, then `cmp /tmp/brainlint-171.json docs/research/direct-repair/predictions.json`. Shared opening sentences recur in the output because each continuation starts with the same text. Each opening counts once per domain above. Review `responses.json` for raw pre-canonicalization relations. The present study used 24 new requests, 15,101 input tokens (10,340 cached) and 1,565 output tokens. Estimated charge was $0.001362 of the $0.01 cap. The ordinary #165 recordings incurred no new charge. [Frozen protocol](protocol.md)
