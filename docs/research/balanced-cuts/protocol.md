# #439 predeclared experiment

Eight new AI-written topics under the project license, four in each language.
Two texts per topic keep a focal sentence fixed and change another sentence
so the focal sentence's role can change. Vary length, family, goal and target
position. The first version is intended to need the sentence, the second
to permit its removal. Independent initial ballots determine eligibility.
Record any failed manipulation. Keep every sentence including disagreements.
No tuning, use as regression only after this run. Do not merge before #438.

For each of two experience profiles, two independent sessions first assess
the original, answer two questions and label isolated removals. A pair of
S votes is safe, a pair of P votes is protected, otherwise unresolved.
Never infer safety from a missing response. Audit settled labels using #434,
grouping all variants and readers by topic. Use the #437 replacement rule.
Each task runs three times independently with empty application caches.

1. **Advice**: both readers, shipped check and two direct whole-document
   deletion-advice baselines. Count RED001 only for CLI. Rank exact deletion
   locations in delivered order. Score against every independently safe or
   protected sentence, separately from editorial usefulness. The two judges
   review the actual proposed edits blind. Record unnecessary advice,
   unsupported edits, first useful rank and earlier harm. On controls track
   inappropriate recommendations at the protected line, even when a different
   line can be cut safely.
2. **Isolated safety**: first-time reader, each individual sentence removed
   from a fresh original. Compare the shipped two-check veto with standalone
   Luna and Astra judging the same deletion. Do not treat a refusal as a hit.
3. **Cumulative shortening**: first-time reader, shipped CLI with enumeration
   as in #426 versus two independent whole-document rewrites. Target 25%
   fewer words, retain reductions from 15% through 35% inclusive by the
   shipped tokenizer. The extractive arm cannot set a target, so show all
   raw reductions. Compare quality on all outputs plus the subset in range
   with a maximum five percentage point difference across the three arms
   for the same task and pass. Count unchanged, empty and out-of-range text
   as failures for the unconditional success measure. Require retention of
   both factual answers, purpose, sequence, constraints and provenance, no
   unsupported additions or distortion and a usable standalone text.
   Track losses of motivating questions separately. Report accepted cuts
   against the original key as well as actual whole-output judgments.

Group by original topic for inference. Report safe precision and recall with
raw denominators, protected cuts, unknowns and complete matched pairs.
Primary contrasts are direct flagship minus shipped on useful advice at
the focal safe line (first-time reader, second version) and usable shortening
over the two versions. Report bounds for missing or disputed labels. Use
10,000 paired topic bootstrap replicates within language, seed 439, and
two-sided sign checks on non-ties. Evaluate against #437 as research evidence.
This study cannot alone enable a default. Keep budget at or below $16 including
smoke jobs. Source version 789fa8f. No transmission of ballots or reference
answers to evaluated systems. AI judgments await human validation.
