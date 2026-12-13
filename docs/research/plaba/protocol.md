# #441 External check before prediction

One primary comparison on the ten attributed original/adapted pairs.
Does adding CLI warning frequency reduce held-out mean squared error
for individual perceived understanding? Expect lower ratings for alerted
sentences. Assume higher 1–5 means easier or better, as suggested by
the variable names. The release README gives no endpoint anchors.
Interpret as numeric scores if orientation is uncertain.

Use all included linked sentence annotations in those pairs. Test
one entire pair at a time, removing any of its workers from training.
Fit least squares with intercept and a 1e-6 diagonal ridge except
intercept, raw scales, no clipping. Base variables are log word count,
sentence index divided by document sentence count, mean word length,
share of words with at least eight letters and adapted indicator.
Use English ASCII letter runs. Use equal weight per response. Add
one number, fraction of three independent runs with any LOD002 or
LOD003 on the source line. Multiple hits collapse. Failed responses
count as zero, disclose all. Require all 180 scheduled jobs. Report
pooled adjusted slope and held-out base minus augmented squared loss.
Use 2,000 product bootstrap draws over pairs and workers (seed 441),
resampling fixed held-out differences, with 2.5 and 97.5 percentiles.
Do not interpret as refit intervals. Report positive and negative pair
counts. Only ten clusters. Treat apparent improvements as exploratory.

Secondary endpoints use identical scoring with processing ease and
binary quiz error (linear probability loss). Also adjust the primary
model for topic familiarity and reported academic article experience.
Keep topic familiarity separate from understanding. Use the released
item evidence sets after verifying the source mapping, excluding empty
sets, one observation per included response. Use mean text features
across its evidence lines and maximum warning frequency. Repeat on
single links and response-index concordant sets. No item-level question
validity claim. Compare matched direct Luna and Astra on every endpoint.
No tuning, per-rule selection, human recruitment or architecture promotion.

Use the shipped CLI and #438 standalone prompts on the same numbered
material and same general reader. Only English passage text is used in
inference. Keep participant data out of prompts, logs and predictions.
Model cap $9 inclusive under the #441 PM decision. No cache reuse.
Only line and rule flags, job metadata and usage are archived.
