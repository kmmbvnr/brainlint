# Can the panel be solved without reading? (#434)

## Decision for #422

Keep the original regression cases and judgments. Exclude #359, #425 and #426
from standalone evidence for promotion until fresh, balanced comparisons in
#438 and #439. Structural success demonstrates a weakness of the evaluation.
It does not establish which features a model used.

* **#359** — Hold out each topic including both reader profiles. Among training
  novices, take the midpoint between the longest positive and shortest control
  in words. Flag short novice passages at the modal training positive line.
  This gives 8 hits and 24 correct silences, **32/32** under the historical
  scorer. With #433 the eight locations match, but all eight warnings lack a
  rule and independent review. Rule precision and helpful share are undefined.
* **#426** — Predict the majority label for the sentence position in the other
  five passages. The control protects 29/30 essential sentences and permits
  17/18 safe deletions, **46/48** versus 27/30 and 17/18 (**44/48**) for the
  recorded comparative verifier. The six passages supply six independent
  groups. This descriptive difference does not establish superiority.
* **#425** — All eight positives target line 3. The third record per topic is
  always positive in the key. Its within-topic order predicts 8/8 positives
  and 16/16 negatives. [The runner](../red001-argument-free/run_eval.py)
  sends each reading independently without the key or neighboring records.
  The model had no access to this order. Vary the location of the filler to
  establish localization beyond the fixed target line.

## Reproduce and check a new panel

Run from the repository root with the locked development environment installed.

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python -m scripts.panel_audit
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python -m scripts.panel_audit panel-rows.json
```

The first invocation prints the reproductions and full inventory, including
held-out group sizes, class counts and confusion counts for each control.
The second reads a JSON array and exits 0 for pass, 1 for review or 2 for invalid input. Example row

```json
{"group":"g17","text":"The relay opened.","positive":true,"profile":"novice","line":4}
```

Use one row per reading with full passage text. For deletion use one row per
candidate with sentence text, one-based input position and positive meaning
deletion breaks the reading. Optional line is the first expected output line.
Keep every variant, mirror translation and reader of a source in one group.
Verify source lineage manually. The duplicate detector only recognizes identical
text after whitespace and case normalization. Supply optional filename for a
label-token scan. Never pass this annotated file to a candidate model.

## Proposed review rule for fresh panels

Freeze this screen before scoring. Request review for missing classes, duplicate
text across groups or any input control reaching 80% balanced accuracy (mean
positive and negative recall). Report suspicious names, constant positive count,
fixed target line and high key-order scores as separate exposure warnings.
Check whether those fields are visible to the model before drawing conclusions.
For instance, paired designs often have a fixed answer count. A pass alone
cannot authorize promotion. The 80% threshold is a proposed screen for #437.

Hold out each source group in turn. Retain always-silent, always-flag and raw
majority as reference baselines. For fitted controls weight each class by its
inverse frequency in the entire training fold, including when fitting a subgroup.
Use weighted majority by position, reader role and within-group record order.
Fit the word-count split by minimizing weighted errors. The combined control
fits a split within each role and position, falling back to the role and then
the training pool. Ties favor silence and the lowest threshold. Names, target
lines and answer counts never enter the predictors. Document-level readings
lack candidate positions. Pool held-out predictions before computing rates.

## Archived inventory

**11/16** panels reached the combined threshold after correcting the training
objective. The earlier 7/16 count minimized unweighted errors and overlooked
minority positives. The profile control alone scores 83.3% on both Luna
panels. Review rows remain regression evidence pending fresh validation.

For each panel, shuffle labels within each topic and reader profile 300 times
(seed 434), refit on the training folds and count combined scores at least as
high as observed. The shuffle column shows that fraction. This preserves
class counts and profile effects. It probes additional structure within those
blocks. For #425, 63/300 shuffles match or exceed 81.25%, so the threshold
alone is weak evidence. Zero exceedances in 300 trials cannot establish
zero probability. These exploratory comparisons have no multiplicity correction.

| Panel | Groups | Rows | Combined % | Shuffle % | Order % | Review triggers | Exposure warnings |
|---|---:|---:|---:|---:|---:|---|---|
| [lod002-repeated-metaphor](../lod002-repeated-metaphor/) | 8 | 24 | 50.00 | 72.3 | 18.8 | pass | fixed positive count, fixed target line |
| [lod003-context-gloss](../lod003-context-gloss/) | 8 | 32 | 89.58 | 0.0 | 41.7 | combined | fixed positive count, fixed target line |
| [lod003-precision-v8](../lod003-precision-v8/) | 10 | 30 | 82.50 | 4.3 | 75.0 | combined | fixed positive count, fixed target line |
| [lod003-stage2-role-gloss](../lod003-stage2-role-gloss/) | 8 | 32 | 89.58 | 0.0 | 41.7 | combined | fixed positive count, fixed target line |
| [lod003-stage3-predicates](../lod003-stage3-predicates/) | 8 | 24 | 75.00 | 35.0 | 75.0 | pass | fixed positive count, fixed target line |
| [luna-k3-validation](../luna-k3-validation/) | 8 | 32 | 100.00 | 1.0 | 100.0 | combined, length, profile | fixed positive count, fixed target line, label-like filename or ID, order |
| [luna-recall-recovery](../luna-recall-recovery/) | 8 | 32 | 87.50 | 13.7 | 100.0 | combined, profile | fixed positive count, fixed target line, label-like filename or ID, order |
| [reader-verified-shortening](../reader-verified-shortening/) | 8 | 38 | 77.50 | 4.3 | 58.3 | pass | — |
| [reader-verified-shortening-v2](../reader-verified-shortening-v2/) | 6 | 48 | 92.22 | 0.0 | 95.6 | combined, position | fixed positive count, order |
| [red001-argument-free](../red001-argument-free/) | 8 | 24 | 81.25 | 21.0 | 100.0 | combined | fixed positive count, fixed target line, order |
| [red001-deletion-integrity](../red001-deletion-integrity/) | 8 | 24 | 84.38 | 5.3 | 75.0 | combined | fixed positive count |
| [red001-dependency-predicate](../red001-dependency-predicate/) | 8 | 24 | 68.75 | 70.0 | 100.0 | pass | fixed positive count, fixed target line, order |
| [red001-stage3-calibration](../red001-stage3-calibration/) | 8 | 24 | 84.38 | 3.3 | 100.0 | combined | fixed positive count, fixed target line, label-like filename or ID, order |
| [red001-stage3-split](../red001-stage3-split/) | 8 | 24 | 81.25 | 12.0 | 75.0 | combined | fixed positive count |
| [ref001-red001-bar](../ref001-red001-bar/) | 10 | 30 | 65.00 | 81.7 | 100.0 | pass | fixed positive count, label-like filename or ID, order |
| [stage2-per-rule](../stage2-per-rule/) | 8 | 24 | 90.00 | 6.0 | 76.7 | combined | — |

The binary inventory omits eight optional-info readings from context-gloss
and two disputed labels from the first shortening study. Preserve those cases
as uncertain. For multi-line alternatives only the first target is inspected.
Folder names link to the original protocols. #405 and #427 compare supplied
edits for factual consistency and require a separate edit-pair audit. D9
(#419, #424) has incomplete marks, and #412 measures repeated runs. Keep them
for coverage, review and stability respectively. Neither unmarked locations nor
repeated passes supply independent clean examples.
