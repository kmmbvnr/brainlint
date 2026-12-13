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
  and 16/16 negatives. Key order may be invisible during inference. Randomize
  presentation, remove answer-bearing names and vary filler position before
  drawing conclusions about localization.

## Reproduce and check a new panel

Run from the repository root with the locked development environment installed.

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python -m scripts.panel_audit
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python -m scripts.panel_audit panel-rows.json
```

The first invocation prints the reproductions and full inventory, including
held-out group sizes, class counts and confusion counts for each control.
The second reads a JSON array and exits 1 for review or 0 for pass. Example row:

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
text across groups, suspicious names, constant positive count per group, a
single target line, or any control reaching 80% balanced accuracy (mean of
positive and negative recall). This is a proposed diagnostic threshold for
#437, not a calibrated statistical test. Fixed counts may be legitimate in
paired studies. Check which fields are exposed and document the decision.
A pass alone cannot authorize promotion.

Hold out each group in turn. Compare silence, always flag, training majority,
a word-count split minimizing training errors, position majority, reader-role
majority and a length split within matching role and position. Missing strata
fall back to role then training pool for combined, or training pool for single
features. Majority ties predict silence. The order probe uses the index within
the group in key order. Names, answer lines and counts are never predictors.
For document-level tasks position is unavailable, so that control falls back
to majority. Scores pool held-out predictions. No sampling uncertainty is implied.

## Archived inventory

Values show balanced accuracy in percent. Review rows remain regression or
diagnostic evidence only pending exposure checks and fresh validation. The
order column is a metadata check. The combined column uses only input features.

| Panel | Groups | Rows | Combined | Order | Review triggers |
|---|---:|---:|---:|---:|---|
| [lod002-repeated-metaphor](../lod002-repeated-metaphor/) | 8 | 24 | 50.0 | 50.0 | fixed positive count, fixed target line |
| [lod003-context-gloss](../lod003-context-gloss/) | 8 | 32 | 89.6 | 41.7 | combined, fixed positive count, fixed target line |
| [lod003-precision-v8](../lod003-precision-v8/) | 10 | 30 | 82.5 | 25.0 | combined, fixed positive count, fixed target line |
| [lod003-stage2-role-gloss](../lod003-stage2-role-gloss/) | 8 | 32 | 77.1 | 41.7 | fixed positive count, fixed target line |
| [lod003-stage3-predicates](../lod003-stage3-predicates/) | 8 | 24 | 65.6 | 25.0 | fixed positive count, fixed target line |
| [luna-k3-validation](../luna-k3-validation/) | 8 | 32 | 100.0 | 100.0 | combined, fixed positive count, fixed target line, label-like filename or ID, order |
| [luna-recall-recovery](../luna-recall-recovery/) | 8 | 32 | 89.6 | 100.0 | combined, fixed positive count, fixed target line, label-like filename or ID, order |
| [reader-verified-shortening](../reader-verified-shortening/) | 8 | 38 | 79.6 | 43.3 | pass |
| [reader-verified-shortening-v2](../reader-verified-shortening-v2/) | 6 | 48 | 95.6 | 95.6 | combined, fixed positive count, order, position |
| [red001-argument-free](../red001-argument-free/) | 8 | 24 | 68.8 | 100.0 | fixed positive count, fixed target line, order |
| [red001-deletion-integrity](../red001-deletion-integrity/) | 8 | 24 | 78.1 | 25.0 | fixed positive count |
| [red001-dependency-predicate](../red001-dependency-predicate/) | 8 | 24 | 62.5 | 100.0 | fixed positive count, fixed target line, order |
| [red001-stage3-calibration](../red001-stage3-calibration/) | 8 | 24 | 75.0 | 100.0 | fixed positive count, fixed target line, label-like filename or ID, order |
| [red001-stage3-split](../red001-stage3-split/) | 8 | 24 | 81.2 | 25.0 | combined, fixed positive count |
| [ref001-red001-bar](../ref001-red001-bar/) | 10 | 30 | 70.0 | 100.0 | fixed positive count, label-like filename or ID, order |
| [stage2-per-rule](../stage2-per-rule/) | 8 | 24 | 90.0 | 54.4 | combined |

The binary inventory omits eight optional-info readings from context-gloss
and two disputed labels from the first shortening study. Preserve those cases
as uncertain. For multi-line alternatives only the first target is inspected.
Folder names link to the original protocols. #405 and #427 compare supplied
edits for factual consistency and require a separate edit-pair audit. D9
(#419, #424) has incomplete marks, and #412 measures repeated runs. Keep them
for coverage, review and stability respectively. Neither unmarked locations nor
repeated passes supply independent clean examples.
