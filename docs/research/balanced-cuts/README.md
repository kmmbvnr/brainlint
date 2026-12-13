# #439 Redundancy, isolated deletions and whole-document shortening

[Issue](https://github.com/kmmbvnr/brainlint/issues/439) ·
[Protocol](protocol.md) · [Tables](tables.md) ·
[Architecture discussion](https://github.com/kmmbvnr/brainlint/issues/422)

## Verdict for #422

**Keep RED001 informational and keep shortening experimental.** Both
direct systems find more safe cuts, but neither clears the no-harm
requirement. The comparison uses the shipped CLI at 789fa8f and direct
Luna and Astra. The full [tables](tables.md) include raw denominators,
each achieved length, paired intervals, run variation and costs.

### RED001 advice

- The CLI offered 62 cuts in 96 readings. Of these, 61 had a settled safe
  label and one was unresolved. Both judges found 56 recommendations
  useful after editing, six unresolved and none jointly harmful. This
  restraint resembles #425 on the present panel. Recall is only 61/237
  safe opportunities (16/120 EN, 45/117 RU). The CLI missed the safe
  member of all 33 eligible paired contrasts, so it fails the recall floor.
  In 24 cases the repeated information arrives later, outside Stage 2's
  reading window (0/24). In nine it was already visible (0/9).
  A better test of incremental detection looks at the second mention,
  whichever copy comes last. In all 15 cases where this copy was safe
  to cut the reader had seen the first. CLI cut 0/15, Luna and Astra
  each cut 15/15. All three preserved the second copy in the 18/18
  cases where it carried protected information. Reading in order is
  intentional and does not explain these 15 misses.
  The earlier #438 signal of 71 harmful cuts on bridge topics remains a
  separate counterexample. Different genres and reader goals limit transfer.
- Direct Astra and Luna made the correct change on 27/33 and 26/33
  paired contrasts. Across all advice they had eight and 14 confirmed
  harmful recommendations respectively. Astra sometimes cut the only
  instruction to use the gallery side entrance. On the Russian station
  topic it conflated a way to verify a date with its original source.
  Five harms concern the entrance and three the station. The stated
  gallery goal omits the entrance asked about in a hidden question.
  The station manipulation failed. These two topics account for all
  Astra advice harms and limit generalization.
  Only six independent clusters support the primary contrast. Astra's
  83.3 percentage point gain on first-time readers has a descriptive
  paired interval of 50 to 100 points, five wins and one tie (sign
  p = 0.0625). Evidence for a safe replacement is insufficient.
- Exploratory rescoring credits either copy when individually safe in
  the key, still requiring preservation of the protected original.
  Six misses per direct model are valid alternatives, giving Astra
  33/33 and Luna 32/33. Counting useful advice for either copy gives
  Astra six topic wins among first-time readers (p = 0.03125).
  This still falls short of eight topics. Individual safety does
  not authorize deleting both copies together.
- A different question is whether a specified deletion is safe. The
  shipped isolated verifier allowed 109/117 safe and 27/234 protected
  cuts. It passed 11/18 paired contrasts. Astra passed 12/18 and Luna
  10/18. The isolated verifier sees the entire passage and can inspect
  an explicit candidate. Its performance cannot be credited to RED001
  discovery. In particular, the earlier position-only result of 46/48
  from #426 cannot establish deletion safety on these materials.

### Whole-document shortening

- Shipped enumeration retained 88/96 answers, but lost purpose in
  10/48 outputs, including six where both answers survived. The opening
  seedling question disappeared in three runs. Three Russian counter
  explanations lost their motivating problem. This replicates the
  failure mode in #426. The final logs contain 106 originally safe, 28
  protected and 14 unresolved cuts. Those labels concern single removals.
  Both judges flagged harm in 15 complete outputs.
- Astra met the length band on 48/48 and produced 44–47 usable documents
  compared with 10/48 for CLI. Its lower-bound paired gain was 70.8
  points (58.3 to 83.3, eight topic wins, sign p = 0.0078125).
  The CLI has no length target and 38/48 fall outside the band.
  Dropping length in an exploratory analysis yields 16/48 usable
  CLI outputs and 44/48 Astra, with 17 and three unresolved.
  The lower gain falls to 22.9 points (−2.1 to 50.0, four wins,
  one tie, three losses, p = 1). The upper gain is 64.6 points
  (37.5 to 85.4). Length control drives much of the combined result.
  One jointly harmful rewrite changed “lift the bowl” to “lift it”
  immediately after describing the box. Both factual questions still
  had answers. Direct Luna produced 31–32 usable documents with 10
  confirmed harms. Three malformed responses reached 1,000 output tokens
  and remained failed. No failed response was regenerated.
- CLI reduced words by 41.9% on average against the requested 25% for
  rewrites. Only two parallel outputs qualified for matched-length
  comparison. CLI and Astra both succeeded twice there. These data
  establish a difference in meeting the combined task, with insufficient
  evidence to rank meaning preservation at equal length. Every arm
  fails the zero-harm requirement. Test length control and verification
  of the complete edited document before considering a default.

The 1,530 jobs used 3,567 requests. Usage replay and the reservation ledger
agree at an estimated upper cost of $4.338585 under a $16 ceiling.
The reviewer pairs scored 354 distinct masked outputs each, including
repeated variants presented in different orders. No candidate saw the
questions, gold answers or human data. No product settings changed.

## Panel and first readings

Two independent AI sessions in separate contexts judged the originals
before seeing any candidate output. Each examined 16 texts for two reader
profiles. Of 244 single removals, 152 were protected by both, 79 allowed
by both, and 13 unresolved. These are synthetic judgments on eight topic
clusters. They await validation with readers. Earlier regressions in
[#425](../red001-argument-free/README.md), [#426](../reader-verified-shortening-v2/README.md)
and [#438](../matched-gaps/README.md) remain separate.

Each pair holds a focal sentence fixed. A different line changes the
reason for keeping it. The focal comparisons use the agreed labels.
Six of eight first-time reader pairs and five experienced-reader pairs
had the intended change. Both sessions still protected the example
about a costume fee and the attribution of station dates for first-time
readers even after a second statement of the same fact. Keep those
failed manipulations out of the contrast denominator and in the wider
sentence and document results. No substitute topics were added.

The six structural screens combined length, position and profile under
held-out topic folds. The highest position-only balanced accuracy was
68.6%, compared with the 80% screening threshold. The key and both
versions of each topic always stay together for resampling. Both
variants can contain several safe cuts and multiple dependencies.

## How to read the evidence

- The advice arm records RED001 only, including informational notices.
  Direct arms propose deletions for the same reader. A removable sentence
  is an opportunity, not necessarily a request to flag it. Editorial
  usefulness additionally requires a sound reason and useful edit.
- The verifier is tested once per original sentence per run, always
  removing it from a fresh copy. The shipped veto uses two internal
  checks, distinct from the three independent study runs.
- The shipped shortening command uses enumeration as in #426. Rechecks
  see the result of earlier cuts. Both rewrites target 75% of the original
  words. The shipped extractor offers no word target. Its operating point
  can differ systematically from that of a rewrite. Report all reductions.
  The matched subset is selected by achieved outcome and can be small.
  Never treat preserved answers alone as proof that the result still works.
- The same judges saw related versions and can remember equivalent material.
  Packets omit system names and keys, but formatting can suggest an arm.
  There is no guarantee of independence between judgments from one family
  of models. A harm requires agreement. Retain disputed and uncertain cases.

## Timing deviation

The protocol fixed measures before inference. The masking and scoring
implementations (masks.py and cut_scores.py) were written during analysis
and first committed with results at 820e291, outside run.sha256.
The reading-order split, either-copy and unrestricted-length analyses
were added after review. All original endpoints remain in the tables.

## Offline reconstruction

From this directory in the repository environment, on a clean checkout:

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c original.sha256 run.sha256
python key.py
python compare_cuts.py
python cuts_archive.py
python masks.py raw/masked
python cut_scores.py > raw/metrics.json
python cuts_tables.py > raw/tables.md
diff -u tables.md raw/tables.md
python -m pytest -q test_cuts.py
```

The reader data, key, published raw results and ballots are sufficient
to recalculate every comparison. The archive contains job responses
and usage, without the live database or client configuration. The
masked files can be reconstructed in five blocks of 306 scheduled jobs
each. Each distinct visible item receives one vote per judge and is
counted on every occurrence. Only missing jobs were eligible on resume.
Do not reuse this retired panel for promotion or tuning.
