# Reader-model parameters: values, sources, confidence

Issue: [#1](https://github.com/kmmbvnr/brainlint/issues/1). Sources and verification status:
[literature.md](literature.md). Machine-readable defaults: [parameters.yaml](parameters.yaml)
(same keys, same values).

**Confidence**

- `high`: measured directly in a source that was read, and the transfer to brainlint is direct.
- `medium`: measured in a source that was read, but the transfer to brainlint needs an
  interpretation (different population, genre or task).
- `low`: derived from sourced numbers by an arithmetic step or an analogy stated below.
- `assumption`: no source supports the number. It is a starting default for QA calibration
  (decision D6).

None of these values was calibrated on readers of explanatory prose read sentence by sentence,
because no such data was found. Every threshold below is a default to be replaced by QA calibration.

## Table

| parameter | value | unit | source | confidence |
|---|---|---|---|---|
| `wm_capacity_chunks` | 4 (range 3–5) | chunks | Cowan 2001 | medium |
| `load_ceiling_elements` | 3 | elements per sentence | derived: Cowan 4 − 1 given slot (Haviland & Clark 1974) | assumption |
| `cost_level_0_unknown` | 1.0 | element | Chen, Paas & Sweller 2023 (count relative to learner knowledge) | low |
| `cost_level_1_heard_of` | 0.5 | element | — | assumption |
| `cost_level_2_operational` | 0.0 (if active) | element | Sweller et al. 2019 (LTM schemas lift WM limits) | low |
| `cost_level_3_automated` | 0.0 | element | Sweller et al. 2019; Chase & Simon 1973 (chunking) | low |
| `cost_cold_reactivation` | 1.0 | element | — | assumption |
| `cost_missing_bridge` | 1.0 | element | Haviland & Clark 1974 (cost exists; size in elements not measured) | assumption |
| `bridge_time_cost_ms_min` / `bridge_time_cost_ms_max` | 137 / 181 | ms per sentence | Haviland & Clark 1974, Exp. II / Exp. I | high (for the lab task) |
| `hot_window_clauses` | 1 | clauses | Clark & Sengul 1979 | high (for the lab task) |
| `recent_referent_advantage_ms` | 364 | ms (last sentence vs 2–3 back) | Clark & Sengul 1979, Exp. 1 | high (for the lab task) |
| `earlier_referent_difference_ms` | 77 (not reliable) | ms (2 vs 3 back) | Clark & Sengul 1979, Exp. 1 | high (for the lab task) |
| `reading_rate_wpm_en` | 238 (range 175–300) | words/min | Brysbaert 2019 | high |
| `reading_rate_wpm_ru` | 190 | words/min | derived from Brysbaert 2019 (Russian uses ≈20% fewer words) | low |
| `decay_d` | 0.5 | — | Taatgen, Lebiere & Anderson 2005 (ACT-R community default) | low (convention, not fitted to reading) |
| `cold_after_seconds_single_mention` | 100 | s | — | assumption |
| `activation_threshold` | −2.30 | log-odds units | derived: −`decay_d` · ln(`cold_after_seconds_single_mention`) | assumption |
| *cold after, in sentences (illustration, not in yaml)* | ≈20 | sentences | derived from the two lines above at 20 words/sentence (assumption) | assumption |
| `window_sentences` | 4 | sentences | — (concept proposed 3–5) | assumption |
| `window_min_signals` | 2 | signals | — | assumption |
| `open_question_hint_after_sentences` | 5 | sentences | Ko et al. 2022 (DCQA Table 2: 73% of links within 4) | medium |
| `open_question_warn_at` | `section_end` | — | Ko et al. 2022 (27% of links span 5 or more) | low |
| `expertise_reversal_d_novice` | +0.505 (95% CI 0.26–0.75) | Cohen's d | Tetzlaff et al. 2025 | high (meta-analysis) |
| `expertise_reversal_d_expert` | −0.428 (95% CI −0.65 to −0.21) | Cohen's d | Tetzlaff et al. 2025 | high (meta-analysis) |
| `reverse_cohesion_severity_ratio` | 0.85 | ratio to missing-bridge severity | derived: 0.428 / 0.505 | low |
| `boring_run_sentences` | 3 | consecutive zero-delta sentences | — | assumption |
| `cohesion_recall_ru_original` / `cohesion_recall_ru_revised` | 0.301 / 0.406 | share of propositions recalled | Solnyshkina et al. 2026 | medium (children) |

## Derivations and notes

### 1. Working-memory budget per sentence

Cowan (2001) puts the pure capacity limit at about 4 chunks (3–5), **under conditions that
prevent chunking**. Ordinary reading does not prevent chunking: a concept the persona has
mastered is one chunk regardless of its size. So the limit should be applied to elements
*weighted by the persona's mastery*, not to raw concept counts. Chen, Kalyuga & Sweller (2016)
and Chen, Paas & Sweller (2023) support the same move: the expertise reversal effect is the
element interactivity effect with the count taken relative to the learner.

`load_ceiling_elements = 3` reserves one of the 4 slots for the given element the sentence hangs
on. This follows the given–new strategy, under which each sentence attaches new information to an
antecedent already in memory (Haviland & Clark 1974). The subtraction is a modelling choice, not
a measurement (`assumption`).

Per-sentence load for persona *p*:

```text
load(s, p) = Σ_new cost_level[p.level(c)]          # concepts introduced or referenced, weighted by mastery
           + Σ_cold cost_cold_reactivation          # referenced concepts below activation_threshold
           + Σ_bridges cost_missing_bridge          # hidden prerequisites / missing bridges from extraction
overload  ⇔ load(s, p) > load_ceiling_elements
```

Use one ceiling for all personas by default and let the persona YAML override it (the concept's
"Pace" field). Persona differences then come from the overlay, which is where the cited sources
put them.

Mastery costs (`cost_level_*`) are assumptions. Only the ordering is supported: unknown concepts
cost the most, and mastered ones approach zero (Sweller et al. 2019; chunking per Chase & Simon
1973 and Gobet & Simon 1996). Level 1 ("heard of") at 0.5 is a placeholder.

### 2. Activation and "cold after N"

ACT-R base-level activation (equation as given in Taatgen, Lebiere & Anderson 2005 and Whitehill 2013; origin in Anderson & Schooler 1991):

```text
B(c, now) = ln( Σ_k  t_k^(−d) )      t_k = seconds since the k-th mention of concept c
```

**Time unit.** ACT-R uses seconds. Brainlint should measure text position in **words read** and
convert with the reading rate (238 wpm for English non-fiction; Brysbaert 2019):

```text
t_k = words_since_mention_k / (reading_rate_wpm / 60)
```

A sentence clock would give a 40-word sentence the same duration as a 6-word one. A word clock
avoids that.

**Unit independence.** Multiplying every `t_k` by a constant *c* changes `B` by −d·ln c for every
concept. Rankings are therefore unchanged, and only the absolute `activation_threshold` depends
on the unit. Whatever unit the code uses, derive the threshold in that same unit.

**`d = 0.5`** is the ACT-R community default across many applications (Taatgen, Lebiere &
Anderson 2006, read in full). It was not fitted to text reading, and Whitehill (2013) notes that
`d` is defined differently across ACT-R papers. Confidence is therefore `low`: the source is
solid, but the transfer to reading is untested.

**Threshold.** For one mention, B = −d·ln t. Setting "cold after 100 s for a single mention"
(`assumption`; about 400 English words, or ≈20 sentences at an assumed 20 words per sentence,
roughly two to three paragraphs) gives `activation_threshold` = −0.5·ln 100 ≈ −2.30. Two spaced
mentions raise B and keep the concept warm longer, which is the intended effect. Pavlik & Anderson
(2005) show that massed repetitions add less than spaced ones. Their activation-dependent decay is
a later refinement, and the MVP uses constant `d`.

**Hot window.** Clark & Sengul (1979) found a discontinuity rather than a smooth decay. Referents
in the last clause were resolved about 360 ms faster, while two versus three sentences back
differed by only about 80 ms (not reliable). Brainlint should treat anything mentioned in the
previous clause or sentence as fully active (`hot_window_clauses = 1`) and apply the power-law
threshold beyond it. Their paragraphs were three sentences long, so the data say nothing about
the 20-sentence range.

**Section boundaries.** Gernsbacher's "shifting" suggests that a new section legitimately starts
a new substructure. The rule "don't flag cold references in a section's first sentence when the
heading names the concept" is an `assumption` and is not encoded as a number.

### 3. Window aggregation

No source gives an aggregation window for reader warnings. `window_sentences = 4` sits inside the
concept's 3–5 range, and `window_min_signals = 2` encodes the concept's "one dense sentence
followed by an example does not fire". Both are `assumption`s for QA to tune.

### 4. Open questions

The only measured distribution found is DCQA (Ko et al. 2022, Table 2). It gives the distance
from the sentence that raised a question to the sentence that answers it, in news text:

| distance (sentences) | 1 | 2–4 | ≥5 |
|---|---|---|---|
| DCQA (news, first 20 sentences) | 48.8% | 24.2% | 27.0% |
| TED-Q (talks) | 58.2% | 41.8% | 0.0% |
| INQUISITIVE (news, first 5 sentences) | 18.1% | 27.8% | 54.1% |

A rule that closes or flags questions after 2–5 sentences would fire on about a quarter of the
links in edited news. Recommendation: emit at most an `info` hint after 5 sentences
(`open_question_hint_after_sentences`), and warn only if a question opened in a section is still
open at the section end (`open_question_warn_at`). Tutorial prose may differ from news. QA should
measure this on the brainlint corpus.

"Unmotivated answer" (an answer before its question is raised) has theoretical support (Roberts
2012) but no comprehension experiment behind it. Keep it at `info` severity.

### 5. Mastery and expertise reversal

Tetzlaff et al. (2025): instructional assistance helps low-prior-knowledge learners (d = +0.505)
and hurts high-prior-knowledge learners (d = −0.428). Heterogeneity is large (I² ≈ 91%), and the
effect is weaker in language and humanities. For brainlint:

- An unbridged step for the novice persona is the more costly failure. The expert "too much help"
  warning has about 0.85 of its weight (`reverse_cohesion_severity_ratio`, `low`: it maps effect
  sizes onto warning severity, which the meta-analysis did not do).
- McNamara et al. (1996) found the expert benefit of less coherent text on deep
  (situation-model) measures, not on recall. "Expert bored" is a claim about engagement and deep
  learning, and the warning text should say "could be tightened for experts", not "redundant".

### 6. Informativeness floor ("too small a step")

No source gives a number. Kidd et al. (2012) and Metcalfe & Kornell (2005) support the idea that
learners disengage from material that is too simple, but they studied infants and study-time
choice. `boring_run_sentences = 3` (consecutive sentences with zero concept delta whose role is
`filler` or redundant paraphrase) is an `assumption`. Sentences with roles `example`, `analogy`,
`recap` and `transition` are exempt (RST: Mann & Thompson 1988; Skulmowski & Xu 2022 on
extraneous load that still helps).

### 7. Russian

- Cohesion effects replicate in Russian in the one experiment found (Solnyshkina et al. 2026):
  recall rose from 30.1% to 40.6% after a cohesion revision. The readers were 11–12-year-olds, so
  the size will not transfer to adult readers of tutorials, but the direction supports applying
  the bridge rules to Russian.
- `reading_rate_wpm_ru = 190`. Brysbaert (2019) has no Russian row. He notes that Russian needs
  about 20% fewer words than English, so wpm should be about 4/5 of English (238 × 0.8 ≈ 190).
  This value is derived, hence `low`.
- Russian sentence splitting and the definition of "word" (clitics, hyphenated forms) affect the
  word clock. That is the developer's call, behind the language interface (D3).

## What would raise confidence

1. QA-annotated "lost the thread here" marks on real tutorials (en + ru) to fit
   `load_ceiling_elements`, `activation_threshold` and `window_*` (D6).
2. A fit of `decay_d` and `activation_threshold` to reading data. The ACT-R value is a convention from other tasks.
3. An open-question distance count on tutorial prose, using the DCQA scheme on 3–5 corpus texts.
