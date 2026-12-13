# Prior work for the brainlint reader model: verified literature

Issue: [#1](https://github.com/kmmbvnr/brainlint/issues/1). Companion files:
[parameters.md](parameters.md) (values with sources) and [parameters.yaml](parameters.yaml)
(the same values as loadable defaults).

## How each reference was checked

Every reference listed under "Prior work to verify" in [CONCEPT.md](../CONCEPT.md#prior-work-to-verify-research-track)
was resolved against a primary record on 2026-12-04: the DOI record (Crossref, `doi.org`),
the publisher or ACL Anthology page, arXiv, MIT DSpace / HAL, or an OpenLibrary edition record
for books without a DOI. Abstracts came from OpenAlex, Semantic Scholar or the publisher page.
Where an open-access full text existed, it was downloaded and the relevant passages were read.

**Status** (as the issue defines it):

- `verified`: the work exists with the authors, year and topic the brief gives (small
  title/year fixes are noted).
- `exists but different content`: the work exists, but the year, title or claim attached to it
  in the brief is wrong, or it does not support what the brief uses it for.
- `not found`: no matching work found.

**Checked**: how deeply the source was read.

- `full text`: the open-access text was read for the claims made here.
- `abstract`: only the publisher or index abstract was read. Claims stay within the abstract.
- `metadata`: only the bibliographic record was opened (usually books). The "useful for" note
  then describes the work's known role. That description is marked *(not checked against the text)*
  and should be treated as an `assumption`.

All summaries are paraphrases. No paper text is quoted.

## Summary of corrections to the concept brief

| Brief says | Finding |
|---|---|
| Sweller, van Merriënboer & Paas (2019), "Cognitive load theory: A retrospective" | Real title: *Cognitive Architecture and Instructional Design: 20 Years Later*. |
| Chen, Kalyuga & Sweller (2019?) | No 2019 paper by these authors on this topic. The relevant papers are 2015 (*J. Educ. Psych.*), 2016 (*Educ. Psych. Review*), and Chen, Paas & Sweller 2023 (*Educ. Psych. Review*). |
| Noetel et al. (2022) | Online 2021; issue 2022 (*RER* 92(3)). Eight authors, not six. |
| Skulmowski & Xu (2022) | Online 2021; issue 2022 (*EPR* 34(1)). |
| Fiorella & Mayer (2021?), *Learning as a generative activity* | The book is from 2015. The 2021 item is a chapter by the same authors in the *Cambridge Handbook of Multimedia Learning*. Mayer's *Multimedia Learning* 3rd ed. is 2020. |
| Kala & Ayas (2023) | Exists. Thermodynamics instruction for 37 chemistry students. No transferable parameter. |
| Triana-Vera & López-Vargas (2026) | Exists (*KM&EL* vol. 18, 2026; online 2025). About motivational scaffolding and cognitive style, not text structure. No transferable parameter. |
| Lamacchia et al. (2026) | Exists. A conceptual framework on attention in digital learning that proposes a pilot MOOC. It reports no data, and its relevance to brainlint is nil. |
| Kidd, Piantadosi & Aslin (2012), "Goldilocks zone" for readers | Exists, but the study is about **7–8-month-old infants looking at visual sequences**. Applying it to adult readers of text is an analogy, not evidence. |
| Chi (2008) | Exists (in Vosniadou, ed., Routledge). The open copy available is the 2013 2nd-edition chapter, which has a different title. |
| GPTeach, Generative Students show "LLM learners leak knowledge" | Neither paper reports leakage. Generative Students reports that simulated profiles **correlated** with real students. The leakage evidence comes from Liu et al. 2023, Do, Sonkar & Sachan 2026 and Xu et al. 2026 (see B7). |
| Open questions should close within 2–5 sentences | In DCQA (news), 27% of question–answer links span 5 or more sentences (see Ko et al. 2022). |
| ACT-R decay `d≈0.5` | Verified as the ACT-R community default in Taatgen, Lebiere & Anderson (2005), full text. It is a modelling convention, not a value measured for reading. |

No reference in the brief was `not found`.

---

## A. References from the concept brief

### A1. Cognitive load theory

**Sweller, J., van Merriënboer, J. J. G., & Paas, F. (2019).** Cognitive architecture and
instructional design: 20 years later. *Educational Psychology Review, 31*(2), 261–292.
<https://doi.org/10.1007/s10648-019-09465-5>
Status: `exists but different content` (title in brief is wrong). Checked: `abstract`.
A 20-year review of cognitive load theory. New information passes through a working memory
with limited capacity and duration. Once it is stored as schemas in long-term memory, those
limits no longer apply when the information is used. This is the core justification for
treating an element as "free" once a persona has mastered it (overlay levels 2–3).
Supports: **overload**, mastery-dependent cost.

**Chen, O., Kalyuga, S., & Sweller, J. (2015).** The worked example effect, the generation
effect, and element interactivity. *Journal of Educational Psychology, 107*(3), 689–704.
<https://doi.org/10.1037/edu0000018>
Status: `exists but different content` (brief says 2019). Checked: `abstract`.
Five factorial experiments in geometry and trigonometry. High guidance helped novices on
material with high element interactivity. The advantage disappeared or reversed as learners
gained expertise, because expertise lowers effective element interactivity. This is direct
evidence that one sentence can be too dense for one persona and fine for another.
Supports: **overload**, **reverse cohesion**.

**Chen, O., Kalyuga, S., & Sweller, J. (2016).** The expertise reversal effect is a variant of
the more general element interactivity effect. *Educational Psychology Review, 29*(2), 393–405.
<https://doi.org/10.1007/s10648-016-9359-1>
Status: `exists but different content` (year). Checked: `abstract`.
A theoretical paper. Expertise reversal arises because a learner's knowledge changes how many
elements interact, so one mechanism (element count relative to the persona) explains both
overload for novices and redundancy for experts. This supports a single cost model per persona
rather than separate rules.
Supports: **overload**, **reverse cohesion**.

**Chen, O., Paas, F., & Sweller, J. (2023).** A cognitive load theory approach to defining and
measuring task complexity through element interactivity. *Educational Psychology Review, 35*(2),
article 63. <https://doi.org/10.1007/s10648-023-09782-w>
Status: added (closest match to the brief's "Chen, Kalyuga & Sweller 2019?"). Checked: `abstract`.
Defines complexity by counting interacting information elements, and argues that the count only
makes sense relative to what the learner already holds in long-term memory. The paper states that
the information structure is easy to count, but learner knowledge can only be estimated (for
example, by teacher judgment or tests). That matches brainlint's split: the LLM extraction counts
elements, and the persona overlay supplies the knowledge estimate.
Supports: **overload** (method for counting elements per persona).

**Noetel, M., Griffith, S., Delaney, O., Harris, N. R., Sanders, T., Parker, P., del Pozo Cruz,
B., & Lonsdale, C. (2022; online 2021).** Multimedia design for learning: An overview of reviews
with meta-meta-analysis. *Review of Educational Research, 92*(3), 413–454.
<https://doi.org/10.3102/00346543211052329>
Status: `verified` (year and author list corrected). Checked: `abstract`.
An overview of 29 reviews (1,189 studies). It found reliable learning benefits for signaling,
coherence (removing seductive details), segmentation and verbal redundancy principles, and larger
effects of good design for more complex material. Most principles concern multimedia, not prose,
so only the coherence and segmentation results transfer to brainlint, and only by analogy.
Supports: **redundant** / filler (coherence principle), weakly.

**Skulmowski, A., & Xu, K. M. (2022; online 2021).** Understanding cognitive load in digital and
online learning: A new perspective on extraneous cognitive load. *Educational Psychology Review,
34*(1), 171–196. <https://doi.org/10.1007/s10648-021-09624-7>
Status: `verified`. Checked: `abstract`.
Argues that some "extraneous" load, such as redundancy, disfluency or interactivity, can still
help motivation and learning, so reducing load is not always right. This is a caution against
flagging every redundant sentence: examples and recaps can add load and still help.
Supports: the concept's trap 2 (examples and rhythm). It argues against an aggressive
**redundant** rule.

**Fiorella, L., & Mayer, R. E. (2015).** *Learning as a generative activity: Eight learning
strategies that promote understanding.* Cambridge University Press.
<https://doi.org/10.1017/CBO9781107707085>
and **Fiorella, L., & Mayer, R. E. (2021).** The generative activity principle in multimedia
learning. In R. E. Mayer & L. Fiorella (Eds.), *The Cambridge Handbook of Multimedia Learning*
(3rd ed., pp. 339–350). <https://doi.org/10.1017/9781108894333.036>
Status: `exists but different content` (the brief's 2021 is the chapter; the book is 2015).
Checked: `metadata`.
Known for arguing that learners understand more when they actively select, organise and
integrate material, for example by self-explaining or summarising *(not checked against the text)*.
It is marginal for a linter. At most it suggests that a recap or example is a rhetorical role,
not filler.
Supports: nothing directly.

**Mayer, R. E. (2020).** *Multimedia learning* (3rd ed.). Cambridge University Press.
<https://doi.org/10.1017/9781316941355>
Status: `verified`. Checked: `metadata`.
The standard source for the multimedia principles (coherence, signaling, segmenting)
*(not checked against the text)*. Use Noetel et al. for effect sizes instead.
Supports: nothing directly.

**Kala, N., & Ayas, A. (2023).** Effect of instructional design based on cognitive load theory on
students' performances and the indicators of element interactivity. *Journal of Turkish Science
Education, 20*(3), 468–489. <https://doi.org/10.36681/tused.2023.027>
Status: `verified` (exists). Checked: `abstract` (open full text downloaded, not read in detail).
A quasi-experiment with 37 first-year chemistry students on thermodynamics. Study time, cognitive
load, and retention and transfer scores served as indicators of element interactivity. A
CLT-based design helped on high-interactivity topics. The sample is small, the domain is narrow
and there is no reading-level measure, so it gives brainlint no parameter.
Supports: nothing beyond Chen et al.

**Triana-Vera, S., & López-Vargas, O. (2026; online 2025).** Differential effects of a fixed and a
faded motivational scaffold on cognitive load and learning in multimedia environments.
*Knowledge Management & E-Learning, 18*. <https://doi.org/10.34105/j.kmel.2026.18.001>
Status: `verified` (exists). Checked: `abstract`.
145 tenth-graders. Field-dependent students reported more intrinsic load. Self-faded scaffolding
gave better performance, and the scaffold type did not change cognitive load. A related 2025 paper
by the same authors in *Contemporary Educational Technology* 17(2), ep570
(<https://doi.org/10.30935/cedtech/16030>) covers self-efficacy only. Neither addresses text
structure. Do not cite for brainlint design.
Supports: nothing.

**Lamacchia, M., Carruba, M. C., Lampugnani, P. A., di Padova, M., Facciorusso, F., & Dipace, A.
(2026).** Between gesture and interface: A cyclical model for attention in digital ecologies.
*Journal of Inclusive Methodology and Technology in Learning and Teaching.*
<https://www.inclusiveteaching.it/index.php/inclusiveteaching/article/view/514>
Status: `verified` (exists; no DOI). Checked: `abstract`.
A conceptual framework that treats attention as distributed across body, interface and setting,
and plans a pilot MOOC to test it. It reports no results. Do not cite for brainlint design.
Supports: nothing.

### A2. Comprehension as incremental model building

**Kintsch, W. (1988).** The role of knowledge in discourse comprehension: A
construction-integration model. *Psychological Review, 95*(2), 163–182.
<https://doi.org/10.1037/0033-295X.95.2.163>
Status: `verified`. Checked: `abstract`.
Comprehension first builds propositions and associations bottom-up without context, then a
spreading-activation step integrates them into a coherent network. The architectural point for
brainlint: keep an explicit graph of concepts and relations (the "text base") and settle it
after each sentence. Do not rely on a single free-text summary.
Supports: state design (concept trap 5), **cold reference**.

**Kintsch, W., & van Dijk, T. A. (1978).** Toward a model of text comprehension and production.
*Psychological Review, 85*(5), 363–394. <https://doi.org/10.1037/0033-295X.85.5.363>
Status: added (predecessor of the C-I model). Checked: `abstract`.
A coherent text base is built in processing cycles that working-memory limits constrain, and
macro-operators reduce it to its gist. How much is carried from cycle to cycle, and what happens
when a new cycle does not connect, are in the paper body, which was not read *(assumption)*. This is the origin of the "small active buffer plus long-term text
graph" in the concept. The buffer size used in the paper was not checked (paywalled), so no value
is taken from it.
Supports: **cold reference**, **missing bridge**.

**Kintsch, W. (1998).** *Comprehension: A paradigm for cognition.* Cambridge University Press.
ISBN 0-521-58360-8. <https://openlibrary.org/works/OL2691723W>
Status: `verified`. Checked: `metadata`.
The book-length statement of the C-I model *(not checked against the text)*. Cite the 1988
article for specific claims.

**Gernsbacher, M. A. (1990).** *Language comprehension as structure building.* Lawrence Erlbaum
(reissued Psychology Press, 2013, <https://doi.org/10.4324/9780203772157>).
<https://openlibrary.org/works/OL4475275W>
Status: `verified`. Checked: `metadata`.
Known for the foundation / mapping / shifting account: readers lay a foundation, map coherent
input onto it, and shift to a new substructure when input does not cohere *(not checked against
the text)*. For brainlint this motivates treating a topic shift as a legitimate new foundation
(section start) and not as a cold reference.
Supports: **cold reference** (exception at section boundaries), as an `assumption`.

**Kamp, H., & Reyle, U. (1993).** *From discourse to logic.* Springer.
<https://doi.org/10.1007/978-94-017-1616-1>
Status: `verified`. Checked: `metadata`.
The standard reference for Discourse Representation Theory: discourse referents introduced
incrementally, with accessibility constraints on anaphora *(not checked against the text)*. It
justifies canonical concept IDs as discourse referents, but brainlint needs none of its formal
machinery.

### A3. Local cohesion

**Grosz, B. J., Joshi, A. K., & Weinstein, S. (1995).** Centering: A framework for modeling the
local coherence of discourse. *Computational Linguistics, 21*(2), 203–225.
<https://aclanthology.org/J95-2003/>
Status: `verified`. Checked: `full text` (framework and claims sections).
Each utterance has a backward-looking center that links it to the previous one. Transitions
range from continuing the same center to shifting to a new one. The theory's central claim is that
a discourse that keeps to the centering constraints is more coherent and puts less inference load
on the hearer. That is stated as a claim, motivated by examples, not as a reading-time result. For brainlint, an entity that is not mentioned in the previous
sentence, and is not set up as the new topic, is a candidate for a bridge or cold-reference
check.
Supports: **missing bridge**, **cold reference**.

**Barzilay, R., & Lapata, M. (2008).** Modeling local coherence: An entity-based approach.
*Computational Linguistics, 34*(1), 1–34. <https://doi.org/10.1162/coli.2008.34.1.1>
Status: `verified`. Checked: `abstract`.
The entity grid represents a text as each entity's syntactic role, sentence by sentence. Learned
transition patterns ranked sentence orderings, judged summary coherence and predicted readability.
This is a ready baseline for an offline cohesion check that needs no LLM.
Supports: **missing bridge** (an offline baseline for QA).

**McNamara, D. S., Graesser, A. C., McCarthy, P. M., & Cai, Z. (2014).** *Automated evaluation of
text and discourse with Coh-Metrix.* Cambridge University Press.
<https://doi.org/10.1017/CBO9780511894664>
and **Graesser, A. C., McNamara, D. S., Louwerse, M. M., & Cai, Z. (2004).** Coh-Metrix: Analysis of
text on cohesion and language. *Behavior Research Methods, Instruments, & Computers, 36*(2),
193–202. <https://doi.org/10.3758/BF03195564>
Status: `verified`. Checked: `metadata` (book), `abstract`/summary (2004).
Coh-Metrix measures cohesion with indices such as argument overlap and noun overlap between
adjacent sentences, connectives and referential cohesion. Classic readability formulas use only
word and sentence length. Its local-overlap indices are cheap QA baselines.
Supports: **missing bridge**.

**McNamara, D. S., Kintsch, E., Songer, N. B., & Kintsch, W. (1996).** Are good texts always
better? Interactions of text coherence, background knowledge, and levels of understanding in
learning from text. *Cognition and Instruction, 14*(1), 1–43.
<https://doi.org/10.1207/s1532690xci1401_1>
Status: `verified`. Checked: `abstract`.
Junior-high students read biology texts with local and global coherence varied independently.
Low-knowledge readers learned more from the coherent text. High-knowledge readers did better
with the minimally coherent text on situation-model measures (inference, problem solving,
sorting), presumably because gaps forced them to process actively. On recall of the text base
the pattern differed. This is the primary source for the **reverse-cohesion** row of the
divergence table. It also warns that the "expert bored" effect is about deep learning, not
recall.
Supports: **reverse cohesion**, **missing bridge**.

### A4. Information density and the Goldilocks zone

**Jaeger, T. F. (2010).** Redundancy and reduction: Speakers manage syntactic information
density. *Cognitive Psychology, 61*(1), 23–62. <https://doi.org/10.1016/j.cogpsych.2010.02.002>
Status: `verified`. Checked: `abstract`.
Corpus evidence from spontaneous speech that speakers spread information evenly (UID). For
example, they include an optional "that" more often when the following clause is less
predictable. This is evidence about **production**, not comprehension.
Supports: the later surprisal/UID feature (not MVP).

**Meister, C., Pimentel, T., Haller, P., Jäger, L., Cotterell, R., & Levy, R. (2021).** Revisiting
the uniform information density hypothesis. *Proceedings of EMNLP 2021*, 963–980.
<https://doi.org/10.18653/v1/2021.emnlp-main.74>
Status: `verified`. Checked: `abstract` (open full text downloaded).
Reading times fit a slightly super-linear effect of surprisal, which is consistent with UID.
Non-uniform information density predicted lower acceptability ratings. The best UID measure was
the deviation from a language-wide mean surprisal, not a per-sentence mean. If brainlint later
adds logprob-based density, it should compare against a corpus-level mean.
Supports: the later surprisal/UID feature.

**Hale, J. (2001).** A probabilistic Earley parser as a psycholinguistic model. *Proceedings of
NAACL 2001*, 1–8. <https://doi.org/10.3115/1073336.1073357>
and **Levy, R. (2008).** Expectation-based syntactic comprehension. *Cognition, 106*(3),
1126–1177. <https://doi.org/10.1016/j.cognition.2007.05.006>
Status: `verified`. Checked: `abstract`.
Together they define word-level processing difficulty as surprisal (negative log probability
given the prefix). Levy shows this is equivalent to the cost of updating a probability
distribution over interpretations. These are word-level and syntactic. They do not measure
concept novelty, so they do not replace the extraction-based concept delta.
Supports: the later surprisal feature.

**Kidd, C., Piantadosi, S. T., & Aslin, R. N. (2012).** The Goldilocks effect: Human infants
allocate attention to visual sequences that are neither too simple nor too complex. *PLoS ONE,
7*(5), e36399. <https://doi.org/10.1371/journal.pone.0036399>
Status: `exists but different content`. Checked: `abstract` (open full text downloaded).
7–8-month-olds were most likely to look away from visual events whose complexity under an ideal
learner model was very low or very high, giving a U-shaped curve. The participants were infants,
the stimuli were visual, and the measure was look-away. It supports the *idea* of an
informativeness floor and ceiling, but gives no number for adult readers of prose. Treat the
"Goldilocks zone" in the concept as a metaphor.
Supports: **redundant** / informativeness floor, as an `assumption`.

**van den Broek, P., Risden, K., & Husebye-Hartmann, E. (1995).** The role of readers' standards
for coherence in the generation of inferences during reading. In R. F. Lorch & E. J. O'Brien (Eds.),
*Sources of coherence in reading* (pp. 353–373). Lawrence Erlbaum.
Book record: <https://openlibrary.org/works/OL19363238W> (ISBN 0-8058-1637-2)
Status: `verified` (chapter listed in the book's table of contents in a library catalogue; page
range from a citing reference list; no DOI). Checked: `metadata`.
The source of the "standards of coherence" idea: readers keep making inferences until the text
meets their own criterion for adequate understanding, and that criterion varies with reader and
task *(not checked against the text)*. A later review chapter by the same group (Oudega & van den
Broek 2018, *Standards of coherence in reading*, in *Deep comprehension*, Routledge,
<https://doi.org/10.4324/9781315109503-5>, checked: `abstract`) describes standards as a target
level of comprehension set by task, text and reader factors. For brainlint this argues for a
persona-level "pace" setting: a skimming expert and a studying novice tolerate different gaps.
That supports the concept's per-persona thresholds, but it gives no number.
Supports: **missing bridge** (per-persona tolerance), as an `assumption`.

**Metcalfe, J., & Kornell, N. (2005).** A region of proximal learning model of study time
allocation. *Journal of Memory and Language, 52*(4), 463–477.
<https://doi.org/10.1016/j.jml.2004.12.001>
Status: `verified`. Checked: `metadata`.
Known for showing that learners choose and persist on items that are neither already known nor
too hard *(not checked against the text)*. Like Kidd et al., it supports the floor/ceiling idea
without giving a text parameter.

### A5. Expertise reversal, chunking, and the KLI framework

**Kalyuga, S., Ayres, P., Chandler, P., & Sweller, J. (2003).** The expertise reversal effect.
*Educational Psychologist, 38*(1), 23–31. <https://doi.org/10.1207/S15326985EP3801_4>
Status: added (original naming of the effect). Checked: `abstract`.
Techniques that reduce working-memory load for novices can lose their benefit, or harm, for
more experienced learners.
Supports: **reverse cohesion**.

**Kalyuga, S. (2007).** Expertise reversal effect and its implications for learner-tailored
instruction. *Educational Psychology Review, 19*(4), 509–539.
<https://doi.org/10.1007/s10648-007-9054-3>
Status: `verified`. Checked: `abstract`.
A review linking expertise reversal to aptitude-treatment interactions and arguing for
instruction tailored to the learner. Qualitative. For effect sizes use Tetzlaff et al. 2025 (B3).
Supports: **reverse cohesion**.

**Chase, W. G., & Simon, H. A. (1973).** Perception in chess. *Cognitive Psychology, 4*(1), 55–81.
<https://doi.org/10.1016/0010-0285(73)90004-2>
and **Gobet, F., & Simon, H. A. (1996).** Templates in chess memory: A mechanism for recalling
several boards. *Cognitive Psychology, 31*(1), 1–40. <https://doi.org/10.1006/cogp.1996.0011>
Status: `verified`. Checked: `metadata`.
The classic chunking evidence: experts recall meaningful positions in larger chunks, and
templates let experts hold more than a fixed chunk count suggests *(not checked against the
text)*. For brainlint this justifies overlay level 3 ("automated chunk"): a mastered cluster of
concepts costs one slot, not several. The size of that saving is an `assumption`.
Supports: mastery-dependent cost.

**Koedinger, K. R., Corbett, A. T., & Perfetti, C. (2012).** The Knowledge-Learning-Instruction
framework: Bridging the science-practice chasm to enhance robust student learning. *Cognitive
Science, 36*(5), 757–798. <https://doi.org/10.1111/j.1551-6709.2012.01245.x>
Status: `verified`. Checked: `abstract`.
A framework that ties instructional principles to the kind of knowledge component being learned.
Brainlint uses the "knowledge component" idea as its concept ID. Generative Students (A9) built
its profiles on KLI.
Supports: overlay design.

### A6. Rhetorical structure and questions under discussion

**Mann, W. C., & Thompson, S. A. (1988).** Rhetorical Structure Theory: Toward a functional theory
of text organization. *Text, 8*(3), 243–281. <https://doi.org/10.1515/text.1.1988.8.3.243>
Status: `verified`. Checked: `metadata` (+ Semantic Scholar summary).
Defines RST relations between a nucleus and its satellites (elaboration, evidence, restatement,
summary and so on). This is the basis for the extraction field `rhetorical_role`: a sentence
that adds no concept but stands in an elaboration, example or restatement relation is not filler.
Supports: **redundant** (exemption by role).

**Roberts, C. (2012).** Information structure in discourse: Towards an integrated formal theory of
pragmatics. *Semantics and Pragmatics, 5*, article 6, 1–69. <https://doi.org/10.3765/sp.5.6>
(Reprint of a 1996 OSU Working Papers in Linguistics paper; an afterword appeared as
<https://doi.org/10.3765/sp.5.7>.)
Status: `verified` (1996/2012 is correct). Checked: `abstract`.
Models discourse as a game whose context holds a stack of questions under discussion that each
utterance addresses. This is the formal basis for "questions opened / closed" in the extraction.
It contains no empirical timing data.
Supports: **unmotivated answer**.

**Ko, W.-J., Chen, T., Huang, Y., Durrett, G., & Li, J. J. (2020).** Inquisitive question
generation for high level text comprehension. *Proceedings of EMNLP 2020*, 6544–6555.
<https://doi.org/10.18653/v1/2020.emnlp-main.530>
Status: `verified`. Checked: `full text` (data, analysis and salience sections).
About 19.8K questions (15,931 train + 1,991 validation + 1,894 test) that readers wrote while reading news one sentence at a time, each tied to a
span. Questions ask for elaboration, causes, definitions and background. Many are never answered
in the article. Crowd raters judged how likely an answer was to appear later (mean salience 3.18
on a 1–5 scale). This is evidence that real readers open questions while reading. That alone
does not prove that every unanswered question is a defect.
Supports: **unmotivated answer** (questions opened).

**Ko, W.-J., Dalton, C., Simmons, M., Fisher, E., Durrett, G., & Li, J. J. (2022).** Discourse
comprehension: A question answering framework to represent sentence connections. *Proceedings of
EMNLP 2022*, 11752–11764. <https://doi.org/10.18653/v1/2022.emnlp-main.806>
Status: `verified` (this is the "DCQA" in the brief). Checked: `full text`.
22,394 questions over 606 news articles. Each sentence after the first is annotated with the
question it answers and the earlier sentence ("anchor") that raised it. Table 2 gives the
anchor-to-answer distance in sentences: in DCQA, 48.8% at 1, 24.2% at 2–4 and 27.0% at 5 or more.
TED-Q (talks) had all links within 5. INQUISITIVE had 54.1% at 5 or more. This is the only
measured distribution found for "how long a question stays open". It argues against closing
questions after 2–5 sentences (see [parameters.md](parameters.md)).
Supports: **unmotivated answer** (open-question lifetime).

### A7. Reader and user modelling

**Rich, E. (1979).** User modeling via stereotypes. *Cognitive Science, 3*(4), 329–354.
<https://doi.org/10.1207/s15516709cog0304_3>
Status: `verified`. Checked: `abstract`.
Proposes stereotypes, bundles of default assumptions triggered by a little information, as a
way to build user models quickly and revise them later. This is the source for the persona's
one-line "stereotype" that seeds the overlay.
Supports: persona design.

**Clark, H. H. (1996).** *Using language.* Cambridge University Press.
<https://doi.org/10.1017/CBO9780511620539>
Status: `verified`. Checked: `metadata`.
Known for treating language use as joint action grounded in common ground *(not checked against
the text)*. For brainlint's concrete given–new mechanism, cite Haviland & Clark 1974 (B2), which
was read in full.

**Carr, B., & Goldstein, I. P. (1977).** *Overlays: A theory of modelling for computer aided
instruction* (AI Memo 406). MIT Artificial Intelligence Laboratory.
<https://hdl.handle.net/1721.1/5772> · <https://hal.science/hal-00702959>
Status: `verified` (MIT handle resolves; HAL record lists both authors and 1977). Checked: `metadata`.
The original overlay model: the student's skills are a subset of an expert model's skills,
first implemented in the WUSOR-II coach (from the HAL record). Brainlint's overlay with levels
0–3 is a graded version of this.
Supports: overlay design.

**Brusilovsky, P., & Millán, E. (2007).** User models for adaptive hypermedia and adaptive
educational systems. In P. Brusilovsky, A. Kobsa & W. Nejdl (Eds.), *The Adaptive Web* (LNCS
4321, pp. 3–53). Springer. <https://doi.org/10.1007/978-3-540-72079-9_1>
Status: `verified`. Checked: `metadata`.
A survey of user-model types: overlay, stereotype, bug/perturbation and Bayesian
*(not checked against the text)*. It is useful background for the persona schema.

**Doignon, J.-P., & Falmagne, J.-C. (1985).** Spaces for the assessment of knowledge.
*International Journal of Man-Machine Studies, 23*(2), 175–196.
<https://doi.org/10.1016/S0020-7373(85)80031-6>
and **Doignon, J.-P., & Falmagne, J.-C. (1999).** *Knowledge spaces.* Springer.
<https://doi.org/10.1007/978-3-642-58625-5>
Status: `verified`. Checked: `metadata` (+ Semantic Scholar summary for 1985).
Knowledge Space Theory represents feasible knowledge states as families of item sets closed
under union, with prerequisite structure. Brainlint can borrow the prerequisite relation, so a
concept is not counted as known unless its prerequisites are. The full theory is more than the
MVP needs.
Supports: **missing bridge** (prerequisite check).

**Brown, J. S., & Burton, R. R. (1978).** Diagnostic models for procedural bugs in basic
mathematical skills. *Cognitive Science, 2*(2), 155–192.
<https://doi.org/10.1207/s15516709cog0202_4>
Status: `verified`. Checked: `abstract`.
Models a student's errors as systematic "bugs" in a procedural network, which explains why the
student errs rather than only marking the error. This is the precedent for representing
misconceptions explicitly in the persona.
Supports: **misconception clash**.

**Chi, M. T. H. (2008).** Three types of conceptual change: Belief revision, mental model
transformation, and categorical shift. In S. Vosniadou (Ed.), *International handbook of research
on conceptual change* (pp. 61–82). Routledge. Book record: <https://doi.org/10.4324/9780203874813>
Status: `verified` (chapter exists; page range from the ASU publication list). Checked: `metadata`
for 2008. The open copy available is the 2nd-edition chapter: Chi, M. T. H. (2013). Two kinds and four
sub-types of misconceived knowledge, ways to change it, and the learning outcomes (pp. 49–70),
<https://education.asu.edu/sites/g/files/litvpz656/files/lcl/ihrcc-vosniadou2013-chapter3-chi_1.pdf>,
checked: `full text` (relevant sections).
The 2013 chapter separates false beliefs (single wrong statements), flawed mental models,
category mistakes and missing schemas. It reports that false beliefs can often be corrected by
explicit or even implicit refutation in the text, while category mistakes resist change.
Brainlint's 2–4 persona misconceptions are false beliefs at the statement level. A "misconception
clash" warning fits when the text relies on the correct statement without refuting the false one.
Supports: **misconception clash**.

### A8. Memory decay and knowledge tracing

**Anderson, J. R., Bothell, D., Byrne, M. D., Douglass, S., Lebiere, C., & Qin, Y. (2004).** An
integrated theory of the mind. *Psychological Review, 111*(4), 1036–1060.
<https://doi.org/10.1037/0033-295X.111.4.1036>
Status: `verified`. Checked: `abstract` (full text unreachable on 2026-12-04: act-r.psy.cmu.edu
did not load in curl or in a browser, CiteSeerX refused the download, and the KiltHub record holds
metadata only).
Overview of ACT-R's modules, including declarative memory, where a chunk's activation governs
retrieval. For the base-level equation and the decay default, see Taatgen, Lebiere & Anderson
(B4), which was read in full.
Supports: **cold reference**.

**Anderson, J. R., & Schooler, L. J. (1991).** Reflections of the environment in memory.
*Psychological Science, 2*(6), 396–408. <https://doi.org/10.1111/j.1467-9280.1991.tb00174.x>
Status: added (origin of the power-law decay in ACT-R). Checked: `abstract`.
The chance that an item will be needed again (in newspaper text, parental speech and email)
follows the same frequency, recency and spacing patterns as human memory. This is the reason to
model concept availability with recency and frequency of mention.
Supports: **cold reference**.

**Pavlik, P. I., & Anderson, J. R. (2005).** Practice and forgetting effects on vocabulary memory:
An activation-based model of the spacing effect. *Cognitive Science, 29*(4), 559–586.
<https://doi.org/10.1207/s15516709cog0000_14>
Status: added. Checked: `abstract` (full text refused by KiltHub, 403).
Each practice adds a trace that decays as a power function of time. The decay rate depends on
activation at the time of practice, so massed repetition adds less. For brainlint, repeating a
concept in consecutive sentences should raise its activation less than spaced reuse does. The
fitted parameter values were not read and are not used.
Supports: **cold reference**, **redundant** (massed repetition).

**Corbett, A. T., & Anderson, J. R. (1995).** Knowledge tracing: Modeling the acquisition of
procedural knowledge. *User Modeling and User-Adapted Interaction, 4*(4), 253–278.
<https://doi.org/10.1007/BF01099821>
Status: `verified`. Checked: `metadata` (+ Semantic Scholar summary).
Bayesian knowledge tracing updates the probability that a skill is known after each observed
attempt. Brainlint observes no reader answers, so BKT applies only later, if QA collects reader
responses.
Supports: later work.

**Settles, B., & Meeder, B. (2016).** A trainable spaced repetition model for language learning.
*Proceedings of ACL 2016*, 1848–1858. <https://doi.org/10.18653/v1/P16-1174>
Status: `verified`. Checked: `abstract`.
Half-life regression predicts recall as an exponential decay whose half-life grows with practice
and is learned from Duolingo data. It needs response data, which brainlint does not have. It is
listed as "Later" in the concept, and that placement is right.
Supports: later work.

### A9. Evaluation methods and LLM-simulated readers

**Min, S., Krishna, K., Lyu, X., Lewis, M., Yih, W., Koh, P. W., Iyyer, M., Zettlemoyer, L., &
Hajishirzi, H. (2023).** FActScore: Fine-grained atomic evaluation of factual precision in long
form text generation. *Proceedings of EMNLP 2023*, 12076–12100.
<https://doi.org/10.18653/v1/2023.emnlp-main.741>
Status: `verified`. Checked: `abstract`.
Splits text into atomic facts and scores each against a knowledge source. For brainlint it is
the model for splitting a sentence into atomic concept and relation claims before counting
elements.
Supports: extraction design.

**Laban, P., Schnabel, T., Bennett, P. N., & Hearst, M. A. (2022).** SummaC: Re-visiting NLI-based
models for inconsistency detection in summarization. *Transactions of the ACL, 10*, 163–177.
<https://doi.org/10.1162/tacl_a_00453>
Status: `verified`. Checked: `abstract`.
NLI works for inconsistency detection once the input is split to sentence granularity. This is
relevant to the later NLI classifier for **misconception clash** (does sentence *s* contradict a
persona's false belief?).
Supports: **misconception clash** (later).

**Dalvi, B., Huang, L., Tandon, N., Yih, W., & Clark, P. (2018).** Tracking state changes in
procedural text: A challenge dataset and models for process paragraph comprehension.
*Proceedings of NAACL 2018*, 1595–1604. <https://doi.org/10.18653/v1/N18-1144>
Status: `verified`. Checked: `abstract`.
ProPara annotates entity states sentence by sentence through process paragraphs. It is a
template for sentence-level state tracking and a possible test set for the state-update layer.

**Henaff, M., Weston, J., Szlam, A., Bordes, A., & LeCun, Y. (2017).** Tracking the world state
with recurrent entity networks. ICLR 2017. <https://arxiv.org/abs/1612.03969>
Status: `verified` (arXiv, first version 2016-12-12). Checked: `metadata`.
A neural model with per-entity memory slots *(not checked against the text)*. Background only.

**Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., & Gonzalez, J. E. (2023).**
MemGPT: Towards LLMs as operating systems. arXiv:2310.08560. <https://arxiv.org/abs/2310.08560>
Status: `verified`. Checked: `metadata`.
An LLM agent that pages information between a small context and external memory *(not checked
against the text)*. It is an analogy for the persona state kept outside the prompt. There is no
reader-model evidence.

**Park, J. S., O'Brien, J., Cai, C. J., Morris, M. R., Liang, P., & Bernstein, M. S. (2023).**
Generative agents: Interactive simulacra of human behavior. *Proceedings of UIST 2023*, 1–22.
<https://doi.org/10.1145/3586183.3606763>
Status: `verified`. Checked: `abstract`.
Agents with a memory stream, reflection and planning produce believable behaviour. Retrieval
scores memories by recency, importance and relevance, which resembles brainlint's activation.
The paper does not test reader comprehension.

**Markel, J. M., Opferman, S. G., Landay, J. A., & Piech, C. (2023).** GPTeach: Interactive TA
training with GPT-based students. *Proceedings of L@S 2023*, 226–236.
<https://doi.org/10.1145/3573051.3593393>
Status: `exists but different content`. Checked: `abstract`.
A teacher-training tool with GPT-simulated students, evaluated with TAs. The abstract makes no
claim that simulated students leak expert knowledge. The concept cites it for that claim, and
the claim needs other sources (B7).

**Lu, X., & Wang, X. (2024).** Generative students: Using LLM-simulated student profiles to
support question item evaluation. *Proceedings of L@S 2024*, 16–27.
<https://doi.org/10.1145/3657604.3662031>
Status: `exists but different content`. Checked: `abstract`.
45 GPT-4 "students" built from KLI knowledge-component profiles (mastered / confused / no
evidence) answered 20 MCQs. Their responses matched their profiles and correlated highly with
real students. That is evidence that profile-conditioned simulation can work for MCQ difficulty,
the **opposite** of the leakage claim in the concept. Its profile structure resembles
brainlint's overlay.

**Käser, T., & Alexandron, G. (2024).** Simulated learners in educational technology: A systematic
literature review and a Turing-like test. *International Journal of Artificial Intelligence in
Education, 34*(2), 545–585. <https://doi.org/10.1007/s40593-023-00337-2>
Status: `verified` (topic) / `exists but different content` (for leakage). Checked: `abstract`.
Reviews 2010–2019 simulated-learner work, mostly before LLMs. Simulated learners usually model
narrow aspects of learning, and almost half the studies give no evidence that the simulation is
valid. It supports concept decision D6 (calibrate against real readers), not the leakage claim.
Supports: D6 / validation.

---

## B. Sources added (the brief missed them)

### B1. Working-memory capacity

**Cowan, N. (2001).** The magical number 4 in short-term memory: A reconsideration of mental
storage capacity. *Behavioral and Brain Sciences, 24*(1), 87–114.
<https://doi.org/10.1017/S0140525X01003922>
Checked: `abstract` (open full text downloaded; the abstract states the boundary conditions used here).
Across many paradigms, the pure capacity limit is about 4 chunks (range roughly 3–5). It shows
up only when people cannot group items into larger chunks or rehearse them. For text this means
the limit applies to **chunks, not words or concepts**: a concept the persona already knows is
one chunk, and an unfamiliar term may take more than one. Using "4 new elements" for a sentence
is an extrapolation and is marked `assumption` in [parameters.md](parameters.md).
Supports: **overload** (load ceiling).

### B2. Given/new and referential cohesion

**Haviland, S. E., & Clark, H. H. (1974).** What's new? Acquiring new information as a process
in comprehension. *Journal of Verbal Learning and Verbal Behavior, 13*(5), 512–521.
<https://doi.org/10.1016/S0022-5371(74)80003-4> (author copy:
<https://web.stanford.edu/~clark/1970s/>). Checked: `full text`.
Target sentences took longer to understand when their given information (for example, a
definite noun phrase) had no direct antecedent in the context sentence and needed a bridging
inference. The difference was roughly 140–180 ms on targets that took about 0.8–1.2 s
(Experiments I–II). A follow-up ruled out simple word repetition as the cause. This is the
primary experimental basis for the **missing bridge** warning.
Supports: **missing bridge**.

**Clark, H. H., & Sengul, C. J. (1979).** In search of referents for nouns and pronouns.
*Memory & Cognition, 7*(1), 35–41. <https://doi.org/10.3758/BF03196932> (author copy:
<https://web.stanford.edu/~clark/1970s/>). Checked: `full text`.
Readers understood a target sentence faster when its referent had been mentioned in the
immediately preceding sentence (by about 360 ms) than two or three sentences back. Two versus
three sentences back hardly differed (about 80 ms, not reliable). Experiments 2–3 located the
privileged position in the last **clause** rather than the last sentence. Availability is
therefore a step (last clause versus earlier), not a smooth curve, at least over a 3-sentence
paragraph.
Supports: **cold reference** (hot window), design note in [parameters.md](parameters.md).

**Crossley, S. A., Kyle, K., & McNamara, D. S. (2016; online 2015).** The tool for the automatic
analysis of text cohesion (TAACO): Automatic assessment of local, global, and text cohesion.
*Behavior Research Methods, 48*(4), 1227–1237. <https://doi.org/10.3758/s13428-015-0651-7>
Checked: `metadata` (+ Semantic Scholar summary).
A free cohesion tool. In its validation, expert judgments of text coherence and quality were predicted by
**global** cohesion indices, while local and overall indices were unrelated or negatively
related. A warning for QA: local overlap alone is a weak proxy for perceived coherence.
Supports: QA baseline.

### B3. Expertise reversal: effect size

**Tetzlaff, L., Simonsmeier, B., Peters, T., & Brod, G. (2025).** A cornerstone of adaptivity: A
meta-analysis of the expertise reversal effect. *Learning and Instruction, 98*, 102142.
<https://doi.org/10.1016/j.learninstruc.2025.102142> (open copy:
<https://www.pedocs.de/volltexte/2026/34113/pdf/Learn_and_Instr_2025_Tetzlaff_u.a._A_cornerstone_of_adaptivity.pdf>). Checked: `full text` (results and discussion).
60 studies, 176 effect sizes, 5,924 participants. Low-prior-knowledge learners gained more from
high-assistance instruction (d = 0.505, 95% CI 0.26–0.75). High-prior-knowledge learners gained
more from low assistance (d = −0.428, 95% CI −0.65 to −0.21). The difference between the groups
was d = 0.97. Heterogeneity was large (I² ≈ 91%). The effect was weaker in language and
humanities, and it is asymmetric: helping novices matters more than withholding help from
experts. This is the best available number for weighting **reverse cohesion** against **missing
bridge**.
Supports: **reverse cohesion**, **missing bridge**.

### B4. Activation decay: the equation and the time unit

**Taatgen, N. A., Lebiere, C., & Anderson, J. R. (2005).** Modeling paradigms in ACT-R. In R. Sun
(Ed.), *Cognition and multi-agent interaction: From cognitive modeling to social simulation*
(pp. 29–52). Cambridge University Press. <https://doi.org/10.1017/CBO9780511610721.003>
(author copy: <https://www.ai.rug.nl/~niels/publications/taatgenLebiereAnderson.pdf>).
Checked: `full text` (declarative memory section).
Gives the base-level learning equation: activation is the log of the sum, over past uses, of the
time since each use raised to −d. It derives the equation from Anderson & Schooler's (1991)
rational analysis, where each presentation's effect decays as a power function and presentations
add up. The authors, one of them ACT-R's originator, state that 0.5 has become the community
default for `d` across many applications. That is the citation for `decay_d = 0.5`. It is a
convention, not a value fitted to text reading.

**Whitehill, J. (2013).** Understanding ACT-R: An outsider's perspective. arXiv:1306.0125.
<https://arxiv.org/abs/1306.0125>. Checked: `full text` (section 4.3).
A secondary tutorial. It states the base-level equation (log of the sum over past uses of
elapsed time to the power −d) and notes that the ACT-R literature defines `d` in several ways:
constant in Anderson 1993, activation-dependent in later work. It does not give 0.5 as a default
(Taatgen et al. above does).

**Brysbaert, M. (2019).** How many words do we read per minute? A review and meta-analysis of
reading rate. *Journal of Memory and Language, 109*, 104047.
<https://doi.org/10.1016/j.jml.2019.104047> (preprint: <https://osf.io/xynwg/>).
Checked: `full text` (abstract, Table 5, ebook section).
Adult silent reading of English non-fiction averages 238 wpm (most adults 175–300). The paper
notes that Russian needs about 20% fewer words than English for the same message, so Russian
wpm should be correspondingly lower. Russian has no row in its per-language table. This is the
conversion from ACT-R seconds to text position (see [parameters.md](parameters.md)).
Supports: **cold reference** (time unit).

### B5. Explanatory text for programmers

**Robillard, M. P. (2009).** What makes APIs hard to learn? Answers from developers. *IEEE
Software, 26*(6), 27–34. <https://doi.org/10.1109/MS.2009.193>
Checked: `abstract`.
A study of obstacles that professional Microsoft developers met when learning APIs. The abstract
concludes that, even for well-documented APIs, developers need better ways to find the
information they need. The specific obstacle categories are in the body, which was not read.

**Meng, M., Steinhardt, S., & Schubert, A. (2019).** How developers use API documentation: An
observation study. *Communication Design Quarterly, 7*(2), 40–49.
<https://doi.org/10.1145/3358931.3358937>
Checked: `abstract`.
An exploratory observation of developers solving tasks with a simple new API. Activities and
documentation use differed between developers, and the authors derive guidelines that
accommodate those differences.

**Aghajani, E., Nagy, C., Vega-Márquez, O. L., Linares-Vásquez, M., Moreno, L., Bavota, G., &
Lanza, M. (2019).** Software documentation issues unveiled. *Proceedings of ICSE 2019*,
1199–1210. <https://doi.org/10.1109/ICSE.2019.00122>
Checked: `abstract`.
A taxonomy built from 878 documentation-related artifacts (mailing lists, Stack Overflow, issues,
pull requests).

Finding: **no study was found that measures sentence-level comprehension difficulty of
explanatory text for programmers.** The software-engineering literature covers documentation
*issues* and *usage*, not step size within a tutorial. Any programmer-specific threshold is an
`assumption`, and QA's annotated texts are the only route to one.

### B6. Russian-language work

**Solnyshkina, M., Andreeva, M., & Mekeko, N. (2026).** The effect of text cohesion on text
comprehension. *Journal of Language and Education, 12*(2), 145–157.
<https://doi.org/10.17323/jle.2026.41162>. Checked: `abstract`.
65 Russian fifth-graders matched on background knowledge read a 211-word textbook excerpt, either
the original or a version revised for cohesion with the same propositions (more word overlap,
anaphora, connectives, split sentences). Recall rose from 30.1% to 40.6% of propositions, for
main ideas and details alike. Cloze gains were not significant. It is, by the authors' account,
the first experimental test of cohesion effects on comprehension in Russian, and it supports
applying the **missing bridge** logic to Russian (D3). The readers were children, not adults.

**Solnyshkina, M. I., Solovyev, V. D., & Ebzeeva, Y. N. (2024).** Approaches and tools for Russian
text linguistic profiling. *Russian Language Studies, 22*(4), 501–517.
<https://doi.org/10.22363/2618-8163-2024-22-4-501-517>. Checked: `abstract`.
Describes RuLingva, which predicts the audience of Russian educational texts from readability,
lexical diversity, abstractness, frequency and **terminological density**. Terminological
density is the closest existing Russian measure to brainlint's "new concepts per sentence".

**Laposhina, A. N., & Lebedeva, M. Yu. (2021).** Textometr: An online tool for automated
complexity level assessment of texts for Russian language learners. *Russian Language Studies,
19*(3), 331–345. <https://doi.org/10.22363/2618-8163-2021-19-3-331-345>. Checked: `abstract`.
Regression on over 800 RFL textbook texts to a CEFR level. It targets L2 learners, so its use
here is limited to QA corpus selection.

**Corlățescu, D., Ruseti, Ș., & Dascalu, M. (2022).** ReaderBench: Multilevel analysis of Russian
text characteristics. *Russian Journal of Linguistics, 26*(2), 342–370.
<https://doi.org/10.22363/2687-0088-30145>. Checked: `abstract`.
An open-source framework with complexity and cohesion indices for Russian, combined with BERT.
It is a possible offline baseline for Russian QA, in the same role as Coh-Metrix for English.

### B7. LLM-simulated learners leak knowledge (the actual sources)

**Liu, N., Sonkar, S., Wang, Z., Woodhead, S., & Baraniuk, R. G. (2023).** Novice learner and
expert tutor: Evaluating math reasoning abilities of large language models with misconceptions.
arXiv:2310.02439. <https://arxiv.org/abs/2310.02439>. Checked: `abstract`.
LLMs answered grade-school maths correctly but struggled to produce the specific wrong answer
that a stated misconception implies.

**Do, H., Sonkar, S., & Sachan, M. (2026).** Simulating students or sycophantic problem solving?
On misconception faithfulness of LLM simulators. arXiv:2605.12748.
<https://arxiv.org/abs/2605.12748>. Checked: `abstract`.
Across seven LLMs (4B–120B), simulated students dropped their assigned misconception just as
often under irrelevant feedback as under feedback aimed at it. They behaved like problem solvers
who abandon the role at any correction.

**Xu, Z., Beigman Klebanov, B., & Mikeska, J. N. (2026).** Too smart for its own good? Cognitive
fidelity and competence leakage in LLM simulations of young learners. arXiv:2611.34042.
<https://arxiv.org/abs/2611.34042>. Checked: `abstract`.
In 3,339 simulated-learner utterances, over-competence ("competence leakage") was the main
misalignment. It recurred more in multi-turn than in isolated questioning. More capable models
leaked less, while more reasoning effort did not help.

Together these support concept decision D1 (do not ask the model to play the beginner) far better
than GPTeach or Generative Students do. They are preprints (2023 and 2026, not yet peer reviewed
as far as checked).

---

## C. Mechanism → strongest source

| Warning | Strongest source | What it actually showed | Evidence strength for brainlint |
|---|---|---|---|
| **overload** (too many new elements) | Chen, Kalyuga & Sweller 2015; Cowan 2001 | Guidance helps novices on high-interactivity material, and the advantage fades with expertise (geometry and trigonometry experiments). Pure WM capacity is about 4 chunks when chunking is blocked. | Moderate for the mechanism, weak for a sentence-level threshold. Neither study used prose read sentence by sentence. |
| **missing bridge** (given info without antecedent) | Haviland & Clark 1974; McNamara et al. 1996; Solnyshkina et al. 2026 (ru) | A missing direct antecedent slows comprehension by about 140–180 ms. Coherent text helps low-knowledge readers. A cohesion revision raised recall by about a third in Russian. | Strong (direct reading experiments, en + ru). |
| **cold reference** (concept not active) | Clark & Sengul 1979; Anderson & Schooler 1991; Taatgen, Lebiere & Anderson 2005 | Referents in the last clause are much more available than earlier ones, with little difference between 2 and 3 sentences back. Need-probability and memory both decay with recency. | Strong for the 1-clause hot window. Weak for any longer-range "cold after N" value. |
| **redundant** / filler | Noetel et al. 2021 (coherence principle); Kalyuga et al. 2003 | Removing extraneous material helps learning (meta-meta-analysis, mostly multimedia). Redundant support can hurt experts. | Weak for prose filler. Skulmowski & Xu warn that some "redundant" elements help. Keep it role-gated. |
| **reverse cohesion** (expert bored) | McNamara et al. 1996; Tetzlaff et al. 2025 | High-knowledge readers learned more (situation model) from less coherent text. Meta-analytic d = −0.43 for assistance given to experts, versus +0.51 for novices. | Moderate. The effect is real but smaller than the novice effect and weaker in language and humanities. Severity should be lower than for missing bridge. |
| **misconception clash** | Chi 2013 (2008); Brown & Burton 1978 | False beliefs are often fixed by explicit or implicit refutation, and category mistakes resist change. Errors stem from systematic "bugs". | Theory and classroom evidence. No study detects clashes automatically in text. NLI (SummaC) is a later option. |
| **unmotivated answer** (answer before the question is raised) | Roberts 2012 (theory); Ko et al. 2020, 2022 (corpus) | Discourse is organized by implicit questions. Readers do raise questions while reading, and answers come 1 to 5+ sentences later. | Weak. No comprehension experiment shows that unmotivated answers impair understanding. It should be an `info`-level hint until QA data exists. |

## D. Gaps and follow-ups

1. **No sentence-level calibration data for adult explanatory prose.** None of the
   overload-threshold sources measured readers going sentence by sentence through a tutorial.
   Thresholds stay `assumption` until QA annotates real texts (decision D6).
2. **ACT-R `d = 0.5` is a convention.** It is sourced (Taatgen, Lebiere & Anderson 2005), but it
   was never fitted to reading. Pavlik & Anderson's (2005) activation-dependent decay values were
   not read (no open copy).
3. **No programmer-specific comprehension studies** at the sentence level were found.
4. **Russian reading rate** has no measured value in Brysbaert 2019. The derived value is an
   `assumption`.
5. Paywalled and unread: Kintsch & van Dijk 1978 (buffer size), Chi 2008 (2013 used instead),
   the books (Kintsch 1998, Gernsbacher 1990, Clark 1996, Kamp & Reyle 1993, Mayer 2020).

---

## E. Detection methods and the limits of LLM judges (added for #430)

Issue: [#430](https://github.com/kmmbvnr/brainlint/issues/430). Sections A–D cover the reading
mechanisms behind each warning. This section collects work on **how to detect** each problem
automatically, and on the known limits of LLM judges and LLM-simulated readers. Those limits
bear directly on the current `decider: luna` design.

**Lower check level for this section.** These sources were found by web search on 2026-12-07.
Only the search-result excerpts were read, so the check level is `search excerpt`, which is
below `abstract`. Authors are listed only where the record showed them; otherwise the entry gives
the venue or arXiv ID. No entry here is evidence yet. Before a source is cited in a decision,
verify it with the protocol at the top of this file.

Several sources are 2025–2026 arXiv preprints without peer review.

### E1. Undefined term (LOD003)

**Guo, Y., Chang, J. C., Antoniak, M., Bransom, E., Cohen, T., Wang, L. L., & August, T. (2024).**
Personalized jargon identification for enhanced interdisciplinary communication. *Proceedings of
NAACL 2024*, 4535–4550. <https://doi.org/10.18653/v1/2024.naacl-long.255>
Status: unverified. Checked: `search excerpt`.

- **What it is.** It frames jargon detection per reader rather than per corpus, with more than
  10K term-familiarity annotations from 11 CS researchers on terms from 100 abstracts.
- **What it found.** Familiarity depended on the reader's background. A profile built from the
  reader's own publications predicted best, and zero-shot prompting was a strong baseline.
- **For brainlint.** It is the closest published task to LOD003 with a persona overlay. Its
  annotations are an external, non-brainlint test set for term familiarity (English, CS only).
  Code: `github.com/talaugust/PersonalizedJargon`.

A 2025 follow-up fine-tunes a per-reader LoRA on the same data (arXiv:2505.16227).

**Head, A., Lo, K., Kang, D., et al. (2021).** Augmenting scientific papers with just-in-time,
position-sensitive definitions of terms and symbols (ScholarPhi). *CHI 2021*.
<https://arxiv.org/abs/2009.14237>
Status: unverified. Checked: `search excerpt`.

- **What it is.** It shows the reader the most recent definition of a term **before the current
  position**.
- **What it found.** A lab study with 27 researchers found that readers answered term-dependent
  questions faster.
- **For brainlint.** This is the deterministic "nearest earlier definition" lookup. It speaks to
  the `introduced_in_context` false positives: 39% of golden FPs in #390, and the same-sentence
  share in #397 Step 0. It does not cover same-sentence glosses.

### E2. Missing bridge and implicit questions (LOD002, QUD)

**Wu, Y., Sheffield, W., Mahowald, K., & Li, J. J. (2023).** Elaborative simplification as
implicit questions under discussion. *EMNLP 2023*. <https://aclanthology.org/2023.emnlp-main.336>
Status: unverified. Checked: `search excerpt`.

- **What it is.** It treats an added explanation as the answer to an implicit reader question.
  ElabQUD has 1.3K elaborations from Newsela with their implicit questions.
- **What it found.** Generating the question first, then the elaboration, improved quality.
  End-to-end models produced elaborations that drifted from the context.
- **For brainlint.** It suggests a two-step LOD002: name the reader's unanswered question, then
  judge whether the text answers it in time.

**Wu, Y., et al. (2023).** QUDeval: The evaluation of questions under discussion discourse parsing.
*EMNLP 2023*. <https://aclanthology.org/2023.emnlp-main.325>
Status: unverified. Checked: `search excerpt`.

- **What it found.** Modern LLMs still find it hard to satisfy all QUD constraints, and automatic
  metrics approximated parser quality poorly.
- **Related work.** The same group's QSalience asks which inquisitive questions are worth
  answering. That is a candidate criterion for when a missing bridge matters. It was seen only
  through a secondary mention and is not resolved.
- **For brainlint.** It is a caution for QUD002 and QUD003.

**C2-Faith (2026).** arXiv:2603.05167. <https://arxiv.org/pdf/2603.05167>
Status: unverified. Checked: `search excerpt`.

- **What it is.** A test of whether LLM judges detect deleted intermediate inferences in verified
  reasoning chains, and whether they can locate them.
- **What it found.** All judges detected better than they located.
- **For brainlint.** This matches LOD002's gap between overlap and exact line on D9 (1/3
  overlaps, 0/3 exact in #419).

**StepGap (2026).** arXiv:2605.24733. <https://arxiv.org/pdf/2605.24733>
Status: unverified. Checked: `search excerpt`.
A hybrid NLI and LLM checker for step-level evidence gaps, with a "missing bridge" label. It
argues that question-level F1 rewards checkers that flag every step, so only step-level F1 tells
them apart. The same argument applies to scoring brainlint by document (`docs_hit`).

**CaT-Bench (2024).** Causal and temporal step dependencies in plans.
<https://par.nsf.gov/servlets/purl/10563011>
Status: unverified. Checked: `search excerpt`.
LLMs judged step dependencies close to chance. This is a caution for any "does sentence B depend
on A?" verifier, including #401 and #426.

### E3. Misconception clash (MIS001)

**Kendeou, P., & O'Brien, E. J. (2014)**, the Knowledge Revision Components (KReC) framework.
Recent review: *Educational Psychology Review* (2024),
<https://link.springer.com/article/10.1007/s10648-024-09885-y>
Status: unverified. Checked: `search excerpt`.

- **What it is.** Revision requires coactivation of the old belief and the new information,
  their integration, and the new information winning the competition for activation. A
  refutation text states the misconception, marks it as false, and gives the explanation.
- **For brainlint.** These are three checkable parts of an MIS001 "addressed" judgment. They
  agree with the bare-denial versus mechanism distinction from #274: a bare "this is not so"
  does not integrate anything.
- **Related work.** KReC-MD extends the framework to multiple documents.

### E4. Lost reference and cold concept (REF001, MEM001)

**Accessibility theory (Ariel) and corpus tests.**
- Review table: <https://pmc.ncbi.nlm.nih.gov/articles/PMC4467536/table/T5>.
- Schiborr (2017), spoken English:
  <https://www.uni-muenster.de/imperia/md/content/Sprachwissenschaft/6_isslac3-abstract_schiborr.pdf>.
- Vonk, Hustinx & Simons (1992), *Language and Cognitive Processes*:
  <https://pure.mpg.de/pubman/item/item_1695298_1/component/file_1695297/Vonk_Lang_%26_Cogn_Process_1992.pdf>.

Status: unverified. Checked: `search excerpt`.

- **What they found.** A more explicit referring expression is needed as distance to the
  antecedent grows. Corpus data mostly support only a two-way split: pronoun or zero versus
  lexical NP. An episode boundary lowers accessibility beyond raw distance.
- **For brainlint.** This suggests a deterministic REF001/MEM001 trigger: a pronoun or "this X"
  after a paragraph or section boundary, or at long distance from its antecedent. It complements
  the 1-clause hot window in section C.

**Tzeng, Y., van den Broek, P., Kendeou, P., & Lee, C. (2005).** The computational implementation
of the landscape model. *Behavior Research Methods*. <https://doi.org/10.3758/BF03192695>
Also: Yeari & van den Broek (2016), <https://doi.org/10.3758/s13428-016-0749-6>.
Status: unverified. Checked: `search excerpt`.

- **What it is.** Concept activation rises and falls across reading cycles. The reading purpose
  sets the standard of coherence, which changes what stays available. The 2016 version
  simulated bridging inferences and recall.
- **For brainlint.** It is the closest computational reading model to the activation-and-goal
  reader state (D13, D22). Its equations have not been read.

### E5. Redundancy and deletion-safe shortening (RED001, `brainlint shorten`)

**Durrett, G., Berg-Kirkpatrick, T., & Klein, D. (2016).** Learning-based single-document
summarization with compression and anaphoricity constraints. *ACL 2016*.
<https://arxiv.org/abs/1603.08887>
Status: unverified. Checked: `search excerpt`.

- **What it is.** For every pronoun kept in the output, the antecedent is kept too, or the
  pronoun is rewritten as a full mention.
- **For brainlint.** It adds a third outcome to a cut, beside accept and refuse: **accept with
  rewrite**. Relevant to #426.

**Clarke, J., & Lapata, M. (2007, 2010).** Discourse constraints for document compression.
<https://aclanthology.org/J10-3005>
Status: unverified. Checked: `search excerpt`.
Centering and lexical-chain constraints inside an ILP compressor beat a discourse-agnostic
baseline. It is a structural alternative to asking an LLM whether a cut is safe.

**Trienes, J., et al. (2024).** InfoLossQA. arXiv:2401.16475.
<https://arxiv.org/abs/2401.16475>
Status: unverified. Checked: `search excerpt`.

- **What it is.** It measures information lost in LLM simplifications with QA pairs: 1,000 pairs
  from 104 simplified medical abstracts.
- **What it found.** Models struggled to identify the loss themselves.
- **For brainlint.** It is the published form of the reader-question coverage metric from #401,
  and an argument for an external verifier.

### E6. Faithfulness of retellings (unsupported additions)

**Zha, Y., Yang, Y., Li, R., & Hu, Z. (2023).** AlignScore: Evaluating factual consistency with a
unified alignment function. *ACL 2023*. <https://aclanthology.org/2023.acl-long.634>
Status: unverified. Checked: `search excerpt`.

- **What it is.** A 355M-parameter alignment model trained on about 4.7M examples. It matched or
  beat GPT-4-based metrics.
- **For brainlint.** It is a candidate **local, deterministic, offline** support check for
  retellings (#401 Pilot 2, arm B2), and it could run in CI.

**INFUSE (2024).** Fine-grained NLI-based faithfulness evaluation for diverse summarisation tasks.
arXiv:2402.17630. <https://arxiv.org/abs/2402.17630>
Status: unverified. Checked: `search excerpt`.
It retrieves a minimal supporting context for each summary sentence, instead of pairing sentence
with sentence. This addresses SummaC's limit with cross-sentence support.

**Caution:** "Do automatic factuality metrics measure factuality?" arXiv:2411.16638,
<https://arxiv.org/abs/2411.16638>. Status: unverified. Checked: `search excerpt`.
SummaC, UniEval and AlignScore were overly sensitive to benign edits.

### E7. Audience adaptation and LLM-simulated readers

**ELI-Why (2025).** arXiv:2506.14200. <https://arxiv.org/abs/2506.14200>
Status: unverified. Checked: `search excerpt`.

- **What it is.** 13.4K "why" questions explained at elementary, high-school and graduate level.
- **What it found.** GPT-4 explanations matched the intended level about 50% of the time, against
  79% for lay human explanations. Prompting for the audience alone was not enough.

**Qiu, Rudzicz & Zhu (2024).** Scenarios and approaches for situated natural language
explanations. arXiv:2406.05035. <https://arxiv.org/abs/2406.05035>
Status: unverified. Checked: `search excerpt`.
100 explananda, each with three audiences and human reference explanations. It is a possible
test set for persona-conditioned judgments.

**Curse of knowledge in LLMs.**

- **Difficulty prediction.** More than 20 LLMs agreed only moderately with human difficulty
  ratings of exam questions, and role-playing weaker students barely changed the result.
  - Source: secondary coverage only,
    <https://the-decoder.com/the-curse-of-knowledge-means-smarter-ai-models-arent-better-at-understanding-human-learning-gaps/>.
  - The primary paper was not found. Status: unresolved.
- **Role-play leaks knowledge.** Role-playing characters used content they could not have known,
  in arXiv:2610.17327, <https://arxiv.org/abs/2610.17327>.
- **Simulated novices are too coherent.** LLM "think-aloud" novices were overly coherent,
  verbose and confident, in arXiv:2602.01015, <https://arxiv.org/abs/2602.01015>.

These extend B7. Together they support D1 and D6: keep the reader as an explicit knowledge
state, and calibrate against real readers rather than against LLM adjudicators alone. They are
relevant to #424.

### E8. Judge biases and run-to-run instability (Stage 3, #412, #423)

**Yes/no bias.**
- Braun (2025), "Acquiescence bias in large language models", arXiv:2509.08480,
  <https://arxiv.org/abs/2509.08480>.
- Lu et al. (2025), binary versus continuous judgments, arXiv:2504.19445,
  <https://arxiv.org/abs/2504.19445>.

Status: unverified. Checked: `search excerpt`.

- **What they found.** The direction and size of the bias depend on the model and the prompt.
  The search summary also attributes "removable by calibration" to a third, unresolved paper.
- **For brainlint.** It fits #383. The variant C input in #410 (rule only, no quote) is in effect
  a per-predicate prior and could serve as a calibration offset. Relevant to #425.

**Judge non-determinism.**
- "Necessary but not sufficient: temperature control and reproducibility in LLM-as-judge",
  arXiv:2606.26185, <https://huggingface.co/papers/2606.26185>.
- AACL 2026 long paper 207, <https://aclanthology.org/2026.aacl-long.207.pdf>.

Status: unverified. Checked: `search excerpt`.

- **What they found.** Temperature 0, and even forced greedy decoding, did not make judges
  reproducible across providers. The AACL paper proposes agreement across repeated queries as a
  calibration-free confidence signal.
- **For brainlint.** Relevant to #423. Show a warning only when it is stable across k calls, and
  report the agreement as its confidence. Do not expect arm C (deterministic decoding) to be
  enough.

### E9. Follow-ups

1. **Verify first,** because they would change a decision:
   - AlignScore (offline support check);
   - Durrett et al. 2016 (accept with rewrite);
   - the AACL 2026 repeated-query confidence paper;
   - Guo et al. 2024 (external LOD003 data).
2. **Locate the primary sources** of the curse-of-knowledge difficulty study and of QSalience.
3. **Candidate experiments, not yet scoped:**
   - LOD003 familiarity scored on the Guo et al. annotations (English, CS) as an outside check
     on overlay-conditioned judgments;
   - an AlignScore or INFUSE support check against the B2 LLM check on the #401 Pilot 2
     retellings;
   - a deterministic boundary-plus-distance REF001 trigger, measured against Stage 1 REF001
     recall on the #401 Feynman ablations;
   - a KReC three-part MIS001 "addressed" check.
