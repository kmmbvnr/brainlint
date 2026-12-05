# Frozen editorial judgments

QA selected two passages from the public D9 corpus because each explains a decision using an earlier concept and each has a full-article ordinary recording. These judgments were frozen before this issue’s CLI replay. QA had previously worked with D9; these are fresh judgments on familiar articles. Both profiles read from the start of the article.

| Passage | Novice | Informed reader |
|---|---|---|
| Python event loop, lines 60–76 | Keep. By line 62 the reader has seen how tasks share one thread and when the loop can resume them. The blocking and yielding sleep examples demonstrate the consequence. | Keep. The contrast is an actionable check even for someone familiar with threads and cooperative scheduling. |
| TLS certificate checks, lines 39–50 | At line 45, identify a signature chain as the sequence of issuers connecting the site certificate to a trusted root, and explain why a valid chain matters: a site's own assertion of its identity is insufficient. The earlier single-issuer description on line 37 does not show how intermediate issuers establish that link. | Keep. A reader already familiar with chain validation can use this as a checklist. |

The goals are to choose a nonblocking delay and to understand a browser certificate check, respectively. For the TLS novice a single concise explanatory sentence can carry both pieces of information. Repeating the list item or defining “certificate” again would not supply either.
