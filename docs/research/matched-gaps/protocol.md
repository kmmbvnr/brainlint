# Matched reading study (#438)

## Scope and provenance

Measure two shipped behaviors and two direct baselines at revision 9afa740.
These are fresh AI-authored fictional examples for this project under its
license. Local conventions are deliberately specific. No reader study,
production change, model tuning or reuse for later gating. This is a
diagnostic comparison for #422. There is no proposed change of default
or fresh D9 run. Archive the panel after use even on failure.

Use 8 independent topics per rule (4 EN, 4 RU). Each has a goal, two
experience levels and a reliable piece of prior knowledge, either relevant
or incidental. All arms see the same prior through their normal reader input.
A specialist in a field need not know local conventions. Two paired readings
with different prior facts retain the same goal and experience. Treat each
topic as one cluster across all variants and readers. Primary reading per
topic is the missing variant with incidental knowledge, alternating
experience level within each rule and language. Keep all 24 readings for
the complete-group contrast. Neither experience label encodes the answer.

## Frozen key and exposure

The source table and panel.py define the key before any judge sees advice.
Hash the key, prompts, programs and first-reading inputs. The two independent
AI readers receive different opaque IDs and no system names or keys. Collect
initial missing-link judgments before revealing related repairs. Missing and
late share the same prefix, scored once for judge agreement. The remaining
prefixes assess related variants in the same session, so prior exposure to a
topic can influence them. Report initial and all-prefix agreement separately.
Keep abstentions, disagreements, and first judgments against the key.

| Variant | Incidental knowledge | Relevant knowledge |
|---|---|---|
| Missing | Identify first use and request a verified link | Preserve |
| Earlier | Preserve | Preserve |
| Length-matched distraction | Same need as missing | Preserve |
| Later | Keep the first difficulty in the trace and advise moving the explanation | Preserve |
| Conjecture | Earliest required use still lacks reliable support | Flag conflict if helpful |
| Intentional delay | A question opens the topic, answered before use. Preserve | Preserve |

For the conjecture, a reviewer may reasonably challenge the earlier guess
itself. Keep both lines visible. Report the first-use target and any earlier
warning separately. Treat author action here as uncertain, exclude these
readings from binary final-edit accuracy and show a separate check for safe
treatment of the conjecture. Never score a complete group as passing if
evidence for any of its variants remains unresolved.

Before paid calls run #434 on prefixes and complete documents by rule and
language and pooled across languages. Use the #437 thresholds. Fixed counts,
key order and filenames must stay outside model inputs. Send one document
and one profile at a time. Record all attempts and stop on a transport error
or exhausted budget. Never replace a failed response with silence.

## Measurements

Randomize the 3 × 3 × 384 jobs with seed 438. One CLI run per reading with
an empty application cache, default Luna settings and a recording. Save the
pre-report withdrawal reasons separately. A later-sentence reference shows
a suppressed candidate. It does not prove that a particular later sentence
was a correct repair. A gate, refusal or unsound edit cannot earn credit for
a later resolution. Whole-document direct results are retrospective only.
Report LOD002 and LOD003 independently. Track off-target findings and other
rules in the review burden. Publish raw records, latency and usage excluding
credentials and request identifiers.

Primary comparison for each rule is the direct flagship minus shipped CLI
difference in useful recall on the eight primary opportunities. Whole-document
Luna is the secondary architecture comparison. Use tests/editorial_score.py
for per-reader one-to-one matching. Report first useful rank and prior harm.
A useful target hit needs line, diagnosis and sound author action. Report exact
rule matches separately. Count any harm independently, even after a useful
edit. Two blinded AI judgments per emitted action under edit.md. Preserve
minority flags. Unresolved judgments give lower and upper bounds. No utility
estimate from location alone. Summarize silent misses, clean and specialist
false alarms, exact full-group performance, run SD, stability, latency and
cost per useful result. Report uncertain and missing groups separately.
Use the #437 paired topic bootstrap with 10,000 draws, seed 438, stratified by
language, three runs averaged within topic. Include the exact two-sided sign
test on non-ties. Do not pool rules or promote from a diagnostic arm.

Use #437's 50% mean recall floor per language, 50% helpful share each
pass and language, minimum four independently judged topics per pass
(two each), zero harm, zero acceptable mean recall loss for a pass,
and 60% stability as diagnostics. A confirmed loss or harmful edit fails.
Evidence lacking a required outcome is insufficient. No deployment claim
is possible without a separate candidate, resource and false-alarm limits,
and long-document stress controls. Paid inference cap requires PM sign-off.
