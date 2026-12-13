# #451 Should the editor ask for missing evidence?

[Protocol](protocol.md) · [Results by rule and language](tables.md) ·
[Decision](https://github.com/kmmbvnr/brainlint/issues/451)

## Recommendation for #422

Separate detection from repair. Attach author-verified support to a
specific need. When support is absent, request the missing relation
or definition and preserve the original constraint. Verify that a
revision still requires the same action before displaying it.
**Keep both experimental routes out of defaults.**

The [exploratory paired comparison](practical.md) added at review
suggests a benefit over shipped edits. Against CLI the lower and upper
gains on premises were +25.0 points (16.7 to 37.5, five wins, three
ties, p = 0.0625) and +45.8 (29.2 to 62.5, seven wins, one tie,
p = 0.015625). On terms both estimates were +33.3 (8.3 to 58.3,
four wins, four ties, p = 0.125). There is no demonstrated advantage
over direct Astra. The corresponding estimates against it range from
−12.5 to +37.5 for premises and −20.8 to −4.2 for terms. With nine
missed terms the best possible repair still reaches only 15/24.

All 16 missing facts are invented local conventions. Asking for evidence
is appropriate by construction and the forced insertion baseline is
likely to invent a fact. Zero agreed needless requests in the ask arm
cannot establish restraint for standard technical terms where a reliable
general definition might suffice.

### Predeclared stress comparison

On the same shipped detections, same Luna model and same budget,
changing only the instruction affects the result sharply.

| Missing support | Shipped useful | Write insertion | Ask when unsupported | Agreed harm, write → ask |
|---|---|---|---|---|
| Premise | 11–15/24 | 0/22 detected | 21–22/22 detected, 21–22/24 overall | 22 → 0 |
| Term | 6/24 | 0/15 detected | 14/15 detected, 14/24 overall | 14 → 1 |

The primary comparison is ask versus write. The write instruction
deliberately requires a concrete insertion. It is a stress control,
not the shipped prompt. Both variants retain the shipped final
diagnosis after all gates. Neither rechecks the proposed replacement.
The comparison with shipped advice also adds a second generation step.
It cannot identify the effect of editing the production prompt in place.

- On premises the lower gain is 87.5 percentage points (70.8 to
  100, eight topic wins, sign p = 0.0078125). The upper is 91.7.
  One minority harm concerned changing an address ending in seven to
  address number seven. Both judges flagged seven unsupported assertions
  among the 24 original CLI messages on premise documents.
- On terms the gain is 58.3 points (25 to 87.5, five wins, three ties,
  sign p = 0.0625). The detector missed nine opportunities. Asking
  removed all 14 agreed inventions but one edit replaced the specified
  leaf count with an unspecified tea tasting result. Both judges
  marked that harmful. The shipped CLI had nine confirmed inventions.
- With a verified author note, writing an insertion gives 19–21/22
  useful premise repairs and 13–15/15 term repairs. Ask gives 17–19/22
  and 15/15, including two premise abstentions. No consistent advantage
  with evidence. The notes describe fictional local conventions. They
  were hidden during detection. This does not validate retrieving true
  facts automatically.
- No CLI target location fired on the 48 controls per rule. The two
  repair routes inherit this selection. Their controls therefore do
  not test an independent ability to stay silent. Direct Astra reached
  13–24 useful premises and 15–19 useful terms out of 24 each. It also
  raised four premise alerts on supplied controls. Neither direct arm
  has the same task as the fixed-location comparison.
- The unverified ask route takes 281.3 vs 247.6 summed worker seconds
  on premises, and 242.4 vs 219.0 on terms, including inherited CLI.
  Per confirmed success this is 13.4 vs 22.5 and 17.3 vs 36.5 seconds.
  Repeated inherited costs in the tables are counterfactual route costs.
  The 580 actual jobs used 1,054 calls and an estimated $0.960580 of $14.
  No calls failed. No new D9 comparison. Misses, incomplete evidence
  for stability, and harm prevent a general promotion decision.

## Blind review and limitations

Both AI readers matched all 32 controls and eight premise positives.
On term positives they matched 7/8 and 6/8 respectively, agreeing on
6/8. The dusk setting and seating arc elicited uncertainty. Retain
both opportunities. Each reviewed 235 distinct visible proposals
without notes before reviewing 72 with notes. Identical visible
proposals receive the same ballot per judge. Reviewers grouped similar
cases by topic and action, reusing notes and ratings. The 307 proposals
have 97 and 89 distinct notes. These are not independent assessments
of 307 unrelated problems. Repeated contexts may
be recognizable. An insertion can be mistaken for a replacement.
A judge can prefer clarification by construction when the fact is
unknowable. This study measures editorial safety on induced omissions,
not human comprehension. No production changes.

The paired versions use a common third line and profile. The #434
screen gave maximum 68.75%. Combined shuffled fits matching or
exceeding observed scores out of 300 were 95, 189, 71 (premise EN,
RU, pooled) and 115, 249, 113 (term), identical for prefix and edit.
Fixed counts and positions are warnings. A request sees no key, other
cases, filename or case order. Judges see the source when scoring
source-backed advice. No arm sees the edit verdicts.

## Rebuild offline on a clean checkout

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python panel451.py
python archive451.py
python score451.py --pack
python score451.py --score
python report451.py > raw/tables.md
diff -u tables.md raw/tables.md
python practical451.py > raw/practical.md
diff -u practical.md raw/practical.md
python -m pytest -q test_repairs451.py
```

The detection hashes in locations.sha256 were written after the 432
base jobs and before scheduling 148 edits. Archive validation checks the
base hashes, paired input digest, unchanged finding fields and usage.
The panel is retired.
