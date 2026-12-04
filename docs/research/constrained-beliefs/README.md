# Constrained misconception identifiers

## Replaying the five historical losses

The #171 ordinary extractor returned five genuine relations with an invalid ID in ten fresh prefixes. In the archive scenario it marked the still-readable address as a contradiction and the explanation of archiving as a repair. In the ticket scenario it marked both the remaining admission and the instruction to admit the next visitor as contradictions, and the explanation of the stamp as a repair. Four raw IDs contained only the belief description. The fifth contained the ID, a colon and the description. All five were discarded on replay because none matched the configured identifier `belief`. One further genuine archive contradiction had no raw relation to recover. [Historical raw responses](../direct-repair/responses.json) · [Frozen labels](../direct-repair/controls.json)

These historical cases each had one watched belief. A human can identify all five intended attachments. The blind comparison uses two simultaneous beliefs, so an arbitrary fallback to the only watched item is unavailable. The experimental schema restricts the ID to the actual watch list plus an abstention. The model must still decide which belief applies and whether the sentence corrects it. [OpenAI structured output documentation](https://platform.openai.com/docs/guides/structured-outputs)

## Transfer to the actual edit

The edited README example at 17:38 explains that the current script finishes before the callback runs, so the printed order follows from the scheduling rule. Both arms selected `timeout_zero_immediate` and marked the sentence as `contradicts`. The candidate quoted the right clause at document offsets [542,614). Substituting that relation into the actual #165 recording left the novice MIS001 warning at 17:38. The writer would still be asked to explain what this sentence already explains. This single known transfer case was outside blind scoring. [Recorded ordinary and substituted warnings](predictions.json)

## Replay

Run `BRAINLINT_OFFLINE=1 uv run python -m scripts.constrained_beliefs > /tmp/brainlint-178.json`, then `cmp /tmp/brainlint-178.json docs/research/constrained-beliefs/predictions.json`. For the historical result run `BRAINLINT_OFFLINE=1 uv run python -m scripts.direct_repair` and compare its output with the #171 predictions. Forty-five distinct paid requests covered both systems and the separate transfer check. They used 40,214 input tokens (31,388 cached) and 3,907 output tokens. Estimated spend was $0.00314998 of $0.01. Identical request hashes replayed without a new charge. [Frozen protocol](protocol.md)

## Independent blind results

| QA measure | Ordinary | Constrained |
| --- | ---: | ---: |
| Correct ID on relation-bearing presentations | 8/8 | 8/8 |
| Correct ID and relation together | 6/8 | 4/8 |
| Direct repair recognized as addressed | 2/4 | 0/4 |
| Unexplained contradiction recognized | 4/4 | 4/4 |
| Wrong near-neighbor ID on a positive presentation | 0/8 | 0/8 |
| Abstained when the reference was ambiguous | 0/4 | 4/4 |
| Abstained when evidence was only in the prior sentence | 4/4 | 4/4 |
| Complete verifiable current source span | 0/8 with a span field | 4/8 |

There were **zero additional correct positive attachments** to recover in these controls. Ordinary extraction emitted six unsupported attachments on the four ambiguous presentations. The candidate emitted none. With generic IDs the ordinary arm got 4/4 positive ID-and-relation judgments, falling to 2/4 with descriptive IDs. The candidate got 2/4 in each condition. These are eight wording pairs with two naming conditions, not sixteen independent passages.

All eight candidate quotes occurred in the current sentence. The four English quotes included the full frozen evidence. The four Russian quotes omitted either the storage explanation or the closing condition. All eight survived the mechanical source check. The ordinary schema offers no relation-specific source-span field. A located sentence alone cannot verify that the ordinary arm picked the supporting clause. [Released frozen key](gold.json) · [Independent QA adjudication](https://github.com/kmmbvnr/brainlint/issues/178#issuecomment-7416559015)

**Keep production defaults.** The candidate's useful behavior was abstention on ambiguous references. It lost two correct repair labels, recovered no additional correct positive ID and left the actual README warning in place. A future experiment could isolate abstention while holding the ordinary relation prompt fixed, then test fresh examples where the evidence and replacement rule occupy different clauses. Do not infer from the two domains that generic IDs work better generally.
