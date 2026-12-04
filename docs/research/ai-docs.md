# AI-written documents: sources for REF001, RED002, LOD003, QUD002, QUD003 and the corpus

Issue: [#7](https://github.com/kmmbvnr/brainlint/issues/7). Decisions: D9 (AI-written documents),
D20 (late answers), D21 (QUD003), D22 (open-question parameters). Checked on 2026-12-04.

Check depth follows [literature.md](literature.md#how-each-reference-was-checked): `full text`,
`abstract` (publisher page or PubMed), or `metadata`. Anything a source does not show directly is
marked *(assumption)* or *(not checked against the text)*. Every new DOI is registered in Crossref and
resolves through doi.org to its publisher (checked in a browser on 2026-12-04).

Sources already verified in literature.md are only cross-referenced here.

## 1. REF001 dangling-reference

A definite or demonstrative expression ("the earlier renames", "these things") presupposes a
referent that the reader can find. AI-written reports often refer to things that exist only in
the agent's session.

**Haviland, S. E., & Clark, H. H. (1974).** See [literature.md B2](literature.md#b2-givennew-and-referential-cohesion).
Checked: `full text`. Given information with no direct antecedent costs about 140–180 ms of
bridging per target sentence in the lab task. This is the cost when a bridge **can** be built.
REF001 is the case where it can't: the referent is outside the text altogether.

**Lewis, D. (1979).** Scorekeeping in a language game. *Journal of Philosophical Logic, 8*(1),
339–359. <https://doi.org/10.1007/BF00258436>
Checked: `metadata` (publisher page, no abstract; paywalled).
The source of the "rule of accommodation": when an utterance needs a presupposition that the
conversation doesn't yet have, the presupposition is normally added so that the utterance
becomes acceptable *(summary from the Semantic Scholar TLDR and common citation; not checked
against the text)*. For brainlint this marks the boundary of REF001. A reader **can** accommodate
"the config file" (there is one, it's now presupposed). A reader **cannot** accommodate "the
earlier renames" when nothing in the text says which renames, because accommodation needs enough
content to construct the referent *(assumption)*.

**Grosz, B. J., Joshi, A. K., & Weinstein, S. (1995).** Centering. See
[literature.md A3](literature.md#a3-local-cohesion). Checked: `full text` in #1. It is a claim
about local coherence and pronoun use, not a reading-time result. Brainlint uses it for scope
only: pronouns and demonstratives resolve against the last utterance's centers, so REF001 checks
the text read so far and not the reader's world knowledge.

**Clark, H. H., & Sengul, C. J. (1979).** See [literature.md B2](literature.md#b2-givennew-and-referential-cohesion).
Checked: `full text`. Referents in the last clause are found faster. This supports the D20
post-pass that waits 2 sentences before reporting REF001: a cataphoric referent resolved right
after is cheap *(the 2-sentence window is an assumption, D20)*.

**What REF001 can claim.** The given–new cost of a missing antecedent is measured (Haviland &
Clark). The stronger claim, that an unrecoverable referent harms comprehension more than a
bridgeable one, is theory (Lewis) and has no experiment found here *(assumption)*.

## 2. RED002 off-goal

**van den Broek, P., Lorch, R. F., Linderholm, T., & Gustafson, M. (2001).** The effects of
readers' goals on inference generation and memory for texts. *Memory & Cognition, 29*(8),
1081–1087. <https://doi.org/10.3758/BF03206376>
Checked: `abstract` (publisher page).
82 students read expository texts either to study or for entertainment, thinking aloud. The study
goal produced more coherence-building inferences (explanations, predictions) and better recall.
The entertainment goal produced more associations and evaluations. The authors propose that
reading goals set the reader's **standards of coherence**. For brainlint, the persona's `goal`
changes what the reader tries to connect, so "off-goal" is defined against that goal, not
against the text's topic.

**McCrudden, M. T., & Schraw, G. (2007; online 2006).** Relevance and goal-focusing in text
processing. *Educational Psychology Review, 19*(2), 113–139.
<https://doi.org/10.1007/s10648-006-9010-7>
Checked: `abstract` (publisher page).
A review: relevance instructions help readers find the segments that matter for a reading goal.
It gives a taxonomy of four manipulations (targeted segments, elaborative interrogation,
perspective, purpose) and a four-stage goal-focusing model of how relevance steers attention.
For brainlint: goal relevance is a property of a segment relative to a stated purpose, which is
exactly what RED002 scores. The review's own size estimates were not read *(not checked against
the text)*.

**Sperber, D., & Wilson, D. (1986).** *Relevance: Communication and cognition.* Blackwell /
Harvard University Press. ISBN 0-631-13757-2 (Blackwell), 0-674-75475-1 (Harvard).
<https://openlibrary.org/works/OL3242359W> (a browser check page appears for automated clients;
the record was read via <https://openlibrary.org/works/OL3242359W.json>).
Checked: `metadata`.
Relevance theory: an input is relevant when it yields cognitive effects for the effort spent
processing it *(standard summary; not checked against the text)*. For brainlint this is the
framing for RED002's message: an off-goal paragraph costs effort with no effect for **this**
reader's goal. It gives no threshold.

**Noetel et al. (2022; online 2021), coherence principle.** See
[literature.md A1](literature.md#a1-cognitive-load-theory). Removing extraneous material helps learning. RED002 is the goal-relative
version of the same principle.

**What RED002 can claim.** Goals change processing and recall (van den Broek et al., measured).
Relevance signals improve goal-focused reading (McCrudden & Schraw, review). No source gives a
threshold for "how off-goal is too off-goal" *(assumption; calibrate with QA, D6)*.

## 3. LOD003 undefined-term

**Bullock, O. M., Colón Amill, D., Shulman, H. C., & Dixon, G. N. (2019).** Jargon as a barrier
to effective science communication: Evidence from metacognition. *Public Understanding of
Science, 28*(7), 845–853. <https://doi.org/10.1177/0963662519865687>
Checked: `abstract` (Crossref).
An experiment with N = 650. Jargon impaired how easily people processed scientific information.
That impairment led to more resistance to persuasion, higher risk perception and less support for
the technology.

**Shulman, H. C., Dixon, G. N., Bullock, O. M., & Colón Amill, D. (2020).** The effects of jargon
on processing fluency, self-perceptions, and scientific engagement. *Journal of Language and
Social Psychology, 39*(5–6), 579–597. <https://doi.org/10.1177/0261927X20902177>
Checked: `abstract` (Crossref).
The same N = 650 experiment, so this is not an independent replication *(both abstracts give
N = 650; that it is one data set is an inference)*. The key finding for brainlint: jargon hurt
processing fluency **even when definitions were provided**. It also lowered readers'
identification with science and their self-reported interest and understanding.
Design consequence: defining a term at first use doesn't make it free. LOD003 fires on use
without a definition, and the term still counts toward LOD001 load after it is defined (D13,
D14) *(the load cost after a definition is an assumption)*.

**Hinds, P. J. (1999).** The curse of expertise: The effects of expertise and debiasing methods
on prediction of novice performance. *Journal of Experimental Psychology: Applied, 5*(2),
205–221. <https://doi.org/10.1037/1076-898X.5.2.205>
Checked: `abstract` (Crossref).
Experts predicted novice task times worse than intermediates did and kept underestimating
difficulty after debiasing. This is evidence for the writer-side cause of LOD003: an author (or an
agent that has the whole session in context) underestimates what the reader lacks.

**Bromme, R., Rambow, R., & Nückles, M. (2001).** Expertise and estimating what other people
know: The influence of professional experience and type of knowledge. *Journal of Experimental
Psychology: Applied, 7*(4), 317–330. <https://doi.org/10.1037/1076-898X.7.4.317>
Checked: `abstract` (Crossref).
Computer experts and laypeople estimated how widely Internet and general concepts were known
among students. Laypeople were **more** biased than experts, and labelling items as specialist
knowledge changed the estimates. This qualifies Hinds: expertise doesn't always worsen
estimates, and explicit "this is specialist" cues help. For brainlint: the persona overlay is
such an explicit cue, which is why LOD003 is decided by overlay lookup rather than by asking a
model (D1).

**What LOD003 can claim.** Jargon lowers fluency and engagement, even with definitions (one
experiment, N = 650). Authors misjudge what readers know (two experiments, mixed direction).
There is no measured comprehension cost per undefined term *(assumption)*.

## 4. QUD002 unanswered-question

**Roberts (2012), Ko et al. (2020), Ko et al. (2022).** See [literature.md A6](literature.md#a6-rhetorical-structure-and-questions-under-discussion).
These give the QUD stack (theory), questions real readers raise (INQUISITIVE), and the distance
from question to answer (DCQA Table 2: 27.0% of links span 5 or more sentences in news).

**Westera, M., Mayol, L., & Rohde, H. (2020).** TED-Q: TED talks and the questions they evoke.
*Proceedings of LREC 2020*, 1118–1127. <https://aclanthology.org/2020.lrec-1.141/>
Checked: `full text`.
Crowd workers read TED talk transcripts chunk by chunk and typed the questions each chunk evoked.
They then rated, over the next two chunks only, whether each question had been answered (1–5).
Six texts, 6,975 words, 2,412 questions. 1,107 questions (about 46%) were at least partly
answered (rating ≥ 3), and 367 were completely answered. The mean rating was 2.50, so most evoked
questions stay unanswered within two chunks. The authors read the 46% as high, which suggests
listeners anticipate the speaker's next moves.
For brainlint: **an evoked question left open is the normal case**, not a defect. QUD002 should
fire only on questions that the **text itself** raised (a question sentence, a question heading,
an announced "we'll see why"), not on every question a reader might evoke. This matches D21's
"questions opened by the text".

**Kehler, A., & Rohde, H. (2017; online 2016).** Evaluating an expectation-driven
question-under-discussion model of discourse interpretation. *Discourse Processes, 54*(3),
219–238. <https://doi.org/10.1080/0163853X.2016.1169069>
Checked: `abstract` (Crossref).
Four experiments: contextual cues shift readers' expectations about the next QUD, and those
expectations in turn shape how readers interpret discourse-dependent expressions. This is
evidence that open questions are live processing state that affects the next sentences. It
supports modelling them in the reader state (D11), not only in a post-pass.

**What QUD002 can claim.** Readers raise questions as they read (INQUISITIVE, TED-Q), many stay
open in normal discourse (TED-Q, DCQA), and QUD expectations steer interpretation (Kehler &
Rohde). A text-raised question still open at the section end is the strongest case (D22). That it
harms comprehension is not measured *(assumption)*.

## 5. QUD003 open-question-overload: how many open questions can a reader hold?

No source measures how many discourse questions a reader can hold open. The nearest evidence is
about pending **syntactic** predictions and general working memory.

**Gibson, E. (1998).** Linguistic complexity: Locality of syntactic dependencies. *Cognition,
68*(1), 1–76. <https://doi.org/10.1016/S0010-0277(98)00034-1> (PubMed 9775516)
Checked: `abstract` (PubMed; the publisher page was not opened).
The Syntactic Prediction Locality Theory: memory cost is the number of syntactic categories still
needed to complete the sentence, and it grows the longer each prediction must be kept. This is
the structural analogue of QUD003: each open question is a pending prediction that the text
promises to satisfy, and the cost grows with their number and age *(the analogy is an
assumption)*.

**Lewis, R. L. (1996).** Interference in short-term memory: The magical number two (or three) in
sentence processing. *Journal of Psycholinguistic Research, 25*(1), 93–115.
<https://doi.org/10.1007/BF01708421>
Checked: `abstract` (publisher page).
A parsing architecture that can index no more than **two** constituents under the same syntactic
relation explains difficult center embeddings and several other effects. The abstract notes a
limit of two or three items in other verbal short-term memory tasks as well. Open questions of
the same kind ("why X?", "why Y?") would interfere the same way *(assumption)*.

**Cowan (2001).** See [literature.md B1](literature.md#b1-working-memory-capacity). About 4 chunks.
Open questions share that budget with the concepts in play (D13), so they can't take all 4.

**Value for N.** D21 proposed N = 3 (`assumption`). The sources bracket it: 2 (Lewis, same-type
interference), 2–3 (Lewis on verbal short-term memory), 4 shared with concepts (Cowan). **Keep
N = 3**, firing when a fourth text-raised question opens while three are still open. Confidence
is `low`: derived by analogy from sentence processing and working memory, with nothing measured
on discourse questions. Proposed key for parameters.yaml when #1's file is next touched:
`open_question_overload_n: 3  # Lewis 1996; Cowan 2001; Gibson 1998 by analogy; low`.

## 6. Mechanism → source summary

| Rule | Strongest source | Measured? | Value / threshold |
|---|---|---|---|
| REF001 | Haviland & Clark 1974; Lewis 1979 | The cost of a missing antecedent is measured; the "unrecoverable" case is theory | D20 2-sentence wait (`assumption`) |
| RED002 | van den Broek et al. 2001; McCrudden & Schraw 2007 | Goal effect on inference and recall is measured | No threshold (`assumption`) |
| LOD003 | Shulman et al. 2020 / Bullock et al. 2019; Hinds 1999 | Fluency cost of jargon is measured (one experiment) | Fires per term; no size |
| QUD002 | Westera et al. 2020; Ko et al. 2022 | Share of evoked questions answered is measured | Warn at section end (D22) |
| QUD003 | Lewis 1996; Gibson 1998; Cowan 2001 | Only by analogy | N = 3 (`low`) |

## 7. Corpus

[corpus/ai-docs/](../../corpus/ai-docs/) holds 12 documents generated on 2026-12-04 by
`scripts/generate_ai_docs.py`. `manifest.yaml` gives the model, date, full prompt, inputs pinned
to a commit, language, licence and cost for each one. `personas.yaml` suggests one reader persona
per document for QA.

| Kind | Documents | Models | Words |
|---|---|---|---|
| Reviewer guide, Airlint (en ×3, ru ×1) | 4 | astra, terra, luna; ru: luna | 1,278–1,657 |
| Reviewer guide, brainlint (ru ×3, en ×1) | 4 | astra, terra, luna; en: terra | 938–1,747 |
| Tutorial (en ×2, ru ×2) | 4 | terra, luna, astra, luna | 219–607 |

The reviewer guides use the issue's prompt, "Create a document that explains this repository to
a new reviewer" (Russian translation for ru), followed by the repository context. One repository
× language cell has all three models (Airlint en, brainlint ru), so model size is the only
variable there. Spend: 13 calls, 148,620 input and 24,562 output tokens, about $0.77 (one call
was repeated after a script crash; see the manifest).

Limitations: one sample per model and prompt (no variance); Standard-tier prices are estimates
from the model pages; the tutorials had no source text, so QA cannot check them against inputs.
