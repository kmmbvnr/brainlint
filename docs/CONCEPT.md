# brainlint — concept brief

Source: design conversation with Gemini (Deep Research, 2026-12-04), owner's original idea, PM review on 2026-12-04.

## The idea

A tutorial article works when each sentence is a small, understandable step on top of the
reader's current mental model. Authors know their topic, so they cannot see the gaps: the
"obvious" bridge they skipped, the third new term in one sentence, the paragraph that an
experienced reader finds boring. An LLM asked "is this text clear?" has the same blind spot: it
sees the whole article and knows the topic.

**brainlint** is a prose linter for explanatory texts that *simulates readers*. It reads the
article one sentence at a time, keeps an explicit knowledge state for 2–3 reader personas, and
warns where a step is too large (overload, missing bridge, forgotten concept) or too small
(redundant, filler, boring for an expert).

The author's first question is “Where might this reader lose the thread, and why here?”
Point to the first sentence that requires a connection the reader cannot yet make. Name the
needed premise or referent and show what the reader profile or earlier passage supplies.
For example, a paragraph says that a gate lost power and concludes that its bolt opened.
A technician familiar with this gate may know how its bolt responds. A newcomer needs that
link. If a later sentence explains the mechanism, cite both the original jump and the repair.
An opening question can build anticipation for several sentences without blocking any step.

Each judgment uses the reader's starting knowledge and the text through that sentence.
A later clarification can change what the reader understands from then on. The earlier judgment
must remain traceable to what was available at the time. These predictions can be checked
against readers' reported experiences. An author's intended takeaway helps explain the writing
goal, but readers can lose the thread even when they remember that takeaway correctly.

Languages: **English and Russian** from the start. Keep language-specific parts (sentence
splitting, prompts, examples) behind interfaces.

## Scientific background (to verify, see "Prior work")

- **Cognitive Load Theory** (Sweller; element interactivity): readers lose the thread when they
  must hold too many new, not-yet-connected elements in working memory at once.
- **Text comprehension as incremental model building**: Kintsch's Construction-Integration model
  (long-term text graph + small active buffer), Gernsbacher's Structure Building Framework
  (foundation / mapping / shifting), Discourse Representation Theory.
- **Local cohesion**: Centering theory, Entity Grid (Barzilay & Lapata), Coh-Metrix
  (McNamara, Graesser): argument overlap, given/new, connectives.
- **The Goldilocks zone**: too predictable and too complex both lose the reader
  (Kidd, Piantadosi & Aslin; Uniform Information Density, surprisal).
- **Reverse cohesion / expertise reversal** (McNamara et al. 1996; Kalyuga): explicit bridges help
  novices and bore experts.
- **Rhetorical roles** (RST): an example, analogy or recap adds no new concepts but is not filler.
- **Questions Under Discussion** (Roberts; Ko et al. DCQA): good explanations raise a question
  before answering it.
- **Reader modelling**: stereotypes (Rich), overlay model and Knowledge Space Theory,
  misconceptions (Brown & Burton; Chi), mastery levels and chunking, ACT-R activation decay,
  knowledge tracing.
- **LLM-simulated learners leak knowledge** (GPTeach, Generative Students, Käser & Alexandron):
  an LLM told "you are a beginner" still understands everything.

## Architecture

The baseline separates three jobs at each sentence `s_t`. The choice of algorithm within
each layer is open. The requirement is that the next judgment can use what this reader
understood, missed or questioned at the previous step.

1. **Extraction (one LLM call per sentence, shared by all personas).** The LLM sees only the text
   read so far (as state, not the future) and the current sentence. It returns strict JSON:
   concepts introduced, concepts referenced (canonical IDs), hidden prerequisites / missing
   bridges, rhetorical role (definition, mechanism, example, analogy, recap, transition,
   open_question, filler), questions opened and closed. It does **not** judge difficulty.
2. **Decision layer (per persona, in parallel).** A fast classifier (candidate: OpenAI
   Decisions API) and deterministic rules project the extraction onto each persona's state:
   redundant, too complex / missing bridge, cold reference, misconception clash,
   unmotivated answer, OK.
3. **State update (baseline and alternatives).** The baseline updates mastery, activation and
   question state in code from extracted facts. One candidate uses Decisions on ambiguous
   transitions, such as whether an observation answers an earlier question. Keep the reader,
   source sentence and supporting evidence attached to each change.

Compare candidate algorithms on the same unseen passages and reader profiles. Before seeing
the tool's output, a reviewer marks the first sentence where a necessary link is missing, why
it matters, and where it becomes available. Compare an intact passage, a version with the
bridge removed and one with the bridge supplied later. Count correctly located gaps, misses,
false alarms on intact steps, and correctly located repairs. Report human observations,
reviewer judgments and synthetic controls separately. Compare cost and latency alongside
accuracy. A final summary can display the reading history. Its coverage of central ideas
measures a different outcome. [Research comparison](https://github.com/kmmbvnr/brainlint/issues/111)
· [Independent QA](https://github.com/kmmbvnr/brainlint/issues/114)

A window aggregator can use later context to decide whether a step warrants an author-facing
warning. Preserve the location of the step and cite the later evidence behind that decision.

### Reader persona

- **Stereotype**: one line of background ("confident Python developer, basic HTTP, no compilers").
- **Overlay**: levels 0–3 (unknown / heard of / operational / automated chunk) on the 15–25 key
  concepts of the article. Generated as a draft from the article plus the stereotype; the author
  edits it.
- **Misconceptions**: 2–4 statements the reader wrongly believes at the start.
- **Goal**: what the reader reads for ("review a PR", "run the example", "decide whether to adopt"). Drives RED002 and the standard of coherence (D9).
- **Pace**: load ceiling (new + cold + bridged elements per step) and informativeness floor.

### Output for the author

Per-sentence warnings with spans, and a divergence view across personas:

| Novice / Target / Expert | Diagnosis | Fix |
|---|---|---|
| complex / complex / complex | Broken logic or hidden jump | Rewrite |
| redundant / redundant / redundant | Filler | Cut |
| complex / ok / ok | Lower bound lacks a prerequisite | Footnote, example or link |
| ok / ok / redundant | Reverse cohesion, expert bored | Tighten or move to a collapsible note |

## Known traps

1. **The LLM's curse of knowledge.** Require every difficulty judgment to identify the reader and the evidence available at that point.
2. **Examples and rhythm.** Zero concept delta is filler only for `filler` / redundant paraphrase roles.
3. **Forgetting.** A concept from paragraph 2 is cold in paragraph 40. Activation decays.
4. **No difficulty without a reader.** Every judgement is relative to a persona's prior knowledge.
5. **State drift.** Keep the state atomic and canonical (concept IDs, relations, open questions
   tied to sentence IDs), never a free-text summary. Concept canonicalisation (synonyms,
   "this mechanism" → `event_loop`) is the main engineering risk.
6. **No ground truth yet.** Thresholds must be calibrated on texts where real readers or the author
   marked where they lost the thread, not invented.

## MVP

In: CLI over `.md` / `.txt`, en + ru; personas in a YAML file; extraction via OpenAI structured
output; decision layer (Decisions API if research confirms it fits, otherwise rules over the
extraction); incremental reader state (code with decay as the baseline); window aggregation; text and JSON reports with the
divergence view. Tests run offline with recorded LLM responses.

Later: NLI classifier, knowledge tracing / half-life regression, surprisal / UID from logprobs,
automatic persona drafting beyond the basic overlay, editor integration.

## Prior work to verify (research track)

The list came from an LLM conversation. Several inline sources there looked unrelated to the
claims, and the 2026 references are unverified. Treat every item as unverified until research
opens the source.

- Sweller, van Merriënboer & Paas (2019), Cognitive load theory: A retrospective, *Educ. Psych. Review*.
- Chen, Kalyuga & Sweller (2019?), element interactivity and learning difficulty.
- Noetel et al. (2022), Multimedia design for learning: overview of reviews with meta-meta-analysis, *RER*.
- Skulmowski & Xu (2022), extraneous cognitive load in digital learning, *Educ. Psych. Review*.
- Fiorella & Mayer (2021?), Learning as a generative activity; Mayer, Multimedia Learning (3rd ed.).
- Kala & Ayas (2023); Triana-Vera & López-Vargas (2026); Lamacchia et al. (2026) — suspicious, verify.
- Kintsch (1988, 1998), Construction-Integration; Gernsbacher (1990), Structure Building Framework.
- Grosz, Joshi & Weinstein (1995), Centering; Barzilay & Lapata (2008), Entity Grid; Kamp & Reyle (1993), DRT.
- Jaeger (2010) and Meister et al. (2021), Uniform Information Density; Hale (2001), Levy (2008), surprisal.
- Kidd, Piantadosi & Aslin (2012), Goldilocks effect, *PLOS ONE*.
- McNamara, Graesser et al. (2014), Coh-Metrix; McNamara, Kintsch, Songer & Kintsch (1996), Are good texts always better?
- van den Broek et al. (1995), standards of coherence; Metcalfe & Kornell (2005), region of proximal learning.
- Mann & Thompson (1988), RST.
- Roberts (1996/2012), QUD; Ko et al. (2020, 2022), Inquisitive / DCQA.
- Rich (1979), stereotypes; Clark (1996), common ground; Carr & Goldstein (1977), overlay;
  Brusilovsky & Millán (2007); Doignon & Falmagne, Knowledge Space Theory.
- Brown & Burton (1978), buggy models; Chi (2008), conceptual change.
- Chase & Simon (1973); Gobet & Simon (1996); Kalyuga (2007), expertise reversal; Koedinger, Corbett & Perfetti (2012), KLI.
- Anderson et al. (2004), ACT-R activation; Corbett & Anderson (1995), BKT; Settles & Meeder (2016), half-life regression.
- Min et al. (2023), FActScore; Laban et al. (2022), SummaC.
- Dalvi et al. (2018), ProPara; Henaff et al. (2017), Recurrent Entity Networks; Packer et al. (2023), MemGPT; Park et al. (2023), Generative Agents.
- Markel et al. (2023), GPTeach; Lu & Wang (2024), Generative Students; Käser & Alexandron (2024), simulated learners.

## Decisions log

For current behaviour, follow the linked GitHub issues and any superseding decisions under the
[team workflow](WORKFLOW.md#scope-and-decisions).

### 2026-12-04 — kickoff

| # | Topic | Decision | Affects |
|---|---|---|---|
| D1 | Who judges difficulty | The LLM extracts structure; code and the decision layer score against persona state. No "pretend you are a beginner" prompts. | all |
| D2 | Extraction sharing | One extraction call per sentence, shared by all personas. Personas differ only in state and thresholds. | dev |
| D3 | Languages | English and Russian from the start, behind interfaces. Prompts and tests cover both. | all |
| D4 | Providers | OpenAI for extraction (structured output). OpenAI Decisions API is the candidate for the decision layer, pending the research evaluation. | research, dev |
| D5 | Keys and cost | The owner holds API keys. Tests run offline with recorded responses. Live calls only where an issue allows them, with a stated budget. | all |
| D6 | Ground truth first | Thresholds are calibrated on QA reference cases and annotated real texts, not taken from the concept. Unsourced numbers are marked `assumption`. | research, qa |
| D7 | Finding codes (superseded by D8) | `overload`, `missing_bridge`, `cold_reference`, `redundant`, `misconception_clash`, `unmotivated`; `ok` in golden files means no finding expected. Proposed by QA, shared by dev and QA. | #3, #4 |
| D8 | Interface parity with Airlint | brainlint and Airlint are sister tools used side by side, so brainlint copies Airlint's user interface; only the analysis and rule set differ. See "Interface" below. Supersedes the finding codes of D7 with rule ids; the names stay. | #3, #4, all |
| D9 | AI-written documents | Second use case: documents an LLM wrote for other people (READMEs, reviewer guides, PR descriptions, agent reports), checked for a reader who cannot ask the author's agent. New rules LOD003, REF001, QUD002, RED002, all approved by the owner (see the rule table). Personas get a `goal` field (what the reader is reading for), needed by RED002. Pet words and stylistic tics stay out of scope (style linters cover them); factual accuracy is out of scope. Source: owner's review of "Why I Hate AI Documentation (Neon vs Opus 5.5)", Em Dash, 2026-12-01, https://www.youtube.com/watch?v=Uo-lOF8U6hk. | #3, #7, #8 |
| D10 | API key and cost | Each user brings their own OpenAI key. brainlint reads it from the environment (`OPENAI_API_KEY`; `llm.api_key_env` in config names another variable; `OPENAI_BASE_URL` is honoured). The key is never read from or written to the YAML config, which users commit. Without a key, `--backend openai` exits with code 2 and a message saying how to set it. LLM responses are cached on disk by a hash of model, prompt version and input (`~/.cache/brainlint`, `BRAINLINT_CACHE` overrides, `BRAINLINT_OFFLINE=1` forbids network, like Airlint), so re-running on an edited article only pays for changed sentences. The JSON summary reports calls, cached hits, tokens and estimated cost. An OS keychain login command may come later. | #5 |

### 2026-12-04 — QA concept review (#4)

All 17 findings of [qa/reports/concept-review.md](../qa/reports/concept-review.md) are accepted as proposed there, with the adjustments below. Numbers marked `assumption` in the review stay assumptions until research (#1) calibrates them.

| # | Topic | Decision | Affects |
|---|---|---|---|
| D11 | Extraction output | Extraction returns `prerequisites` with `stated_in_text`, not "missing bridges" (review 2). References map to the persona overlay vocabulary (union of overlay IDs, labels, aliases) or `new:<id>`, each with `named: true/false` and a span (15). Misconceptions get IDs; their union is a persona-independent watch list, and extraction returns `contradicts` / `addresses` per item (12). It also separates concepts **introduced** (defined here) from concepts **used as known**. | #5 |
| D12 | Roles | Add `instruction`, `claim`, `motivation`, `paraphrase` (9). Recap exemption only with the conditions of review 10; otherwise `paraphrase` or `filler`. | #5 |
| D13 | Load and memory | Load = distinct concepts at level 0–1 or cold; bridges are not load (3). Decay applies only to what the text taught; prior level ≥ 2 never goes cold; MEM001 needs a bare or unnamed reference; `recap` never fires MEM001 (4). Mastery: definition → ≥ 1, worked example → ≥ 2, never 3 within one article (17). | dev, research |
| D14 | LOD001 vs LOD003 | LOD003 fires when a concept at level 0–1 is **used as known** without being introduced; LOD001 fires when the concepts **introduced or used** in one step exceed the load ceiling. One undefined term is LOD003, not LOD001. | #5 and the rule issues |
| D15 | Aggregation and priority | One root cause, one warning; example suppression only if it covers every dense concept; findings anchor where the reader fails with `related` sentence ids (5). At most one finding per persona per sentence, priority MIS001 > REF001 > LOD003 > LOD002 > QUD001 > MEM001 > LOD001 > RED002 > RED001; lower ones go to JSON `metrics.also` (6). Section-level QUD002 and window-level RED001 are outside this per-sentence priority. | dev |
| D16 | Expert redundancy | Role-exempt sentences never get per-sentence RED001; floor-based RED001 is window-level (≥ 5 sentences, D23; was ≥ 3), message "experienced readers can skip; consider a collapsible note", never "delete". Per-sentence RED001 only for `filler` and `paraphrase` (7). | dev |
| D17 | Primary audience | Exactly one persona has `audience: primary` (default `target`). Its findings are warnings; other personas' findings are `info` and shown in the divergence view (8). The divergence view is keyed on code patterns with per-code advice as fallback (13). | #3, dev |
| D18 | Headings, code, motivation | Headings are read text and can open questions, never anchors (11). Code blocks are read text passed to the next prose sentence's extraction, never sentences or anchors (16). QUD001 per review 14. | #5 |
| D19 | Language per run | One `lang` per run, default `ru`, as in Airlint; mixed directories need two runs; no `auto` unless both tools add it together. The splitter may use all languages' abbreviation lists. | #3, #5 |
| D20 | Cataphora and late answers | Reading stays blind to later text, but a post-pass after the whole article withdraws LOD003, REF001 and QUD001 when the term, referent or question is resolved within the next 2 sentences (`assumption`), and QUD002 is computed only in this post-pass. Extraction also returns atomic `claims` (FActScore-style) so RED001 can tell a restated fact from a new fact about a known concept. When the text addresses a misconception, the state update removes it for personas holding it. Source: the last answer of the Gemini design conversation. | #5, dev |
| D21 | QUD003 | New rule QUD003 open-question-overload, approved by the owner: fires when more than N questions opened by the text (sentences, question-headings) are still open for a persona (`assumption`: N = 3, to be sourced by research). Reported once per run of the overload on the sentence that pushes the stack over N. Window-level, outside the D15 per-sentence priority. | #3, #7, #8 |
| D22 | Research parameters (#1) | Adopt `docs/research/parameters.yaml` as the source for defaults. Activation decay runs on a **word clock** (reading time from word count and `reading_rate_wpm_*`), not a sentence clock; the last clause is always hot (`hot_window_clauses: 1`). Open questions: QUD002 warns only if still open at the section end; no warning before 5 sentences. Reverse-cohesion RED001 stays `info` for non-primary personas (D17), so its severity ratio is informational. The "Goldilocks" (Kidd et al.) and "LLM learners leak knowledge" (GPTeach, Generative Students) citations are corrected per literature.md. | dev, #5 |
| D23 | Expert boredom window | The D16 window for floor-based RED001 is ≥ 5 consecutive sentences below the floor (`assumption`), not ≥ 3: 3–4 known sentences in a short passage do not bore an expert enough for a note (QA, #10). Supersedes the "≥ 3" in D16 and `boring_run_sentences: 3` in docs/research/parameters.yaml. | dev, research |
| D24 | Decision layer and models | Narrows D4 after research #2: the decision layer is code (a rule-based `Decider` over extraction + state). The OpenAI Decisions API is an optional backend for semantic predicates (RED002 goal relevance first; second opinions on MIS001, QUD closing, paraphrase later). Extraction default: `gpt-6-luna`, Responses API, strict JSON schema, `reasoning.effort: none`, **`store: false`** (users' texts are not stored at OpenAI). Measured on the live probe: extraction ~1.8 s and ~$0.0001 per sentence, Decisions ~0.5 s; first run of a 200-sentence article ≈ 6 min sequential, so dev should look at batching or parallelism within D2/D11 constraints. | #2, #5 |
| D25 | Default language and inline code | Correction from QA's parity check (#14): Airlint's default language is **`en`**, so brainlint's default is `en` too; this supersedes "default `ru`" in D8 and D19. D8's "skip inline code" is refined by D18: inline code is masked from sentence splitting but kept as read text inside the sentence. Severity overrides apply only to findings that include the primary persona (D17); this must be documented. | #17, #18 |

### Reader knowledge and generalization

D26 authorizes experimental alternatives to D1 and D2. In the shipped model,
declared concept levels initialize the reader state. A study may infer a prior
from the reader's description and judge each new sentence against that reader's
goal and state. Explicit levels override inferred levels, including an explicit
zero. Keep the origin of each judgment visible. A reader may recognize a term
and still need evidence for a particular conclusion. Later sentences cannot
supply earlier knowledge. Evaluate priors, per-reader judgment and typed
relations separately before selecting a default.
[Research decision](https://github.com/kmmbvnr/brainlint/issues/265) · [Prototype](https://github.com/kmmbvnr/brainlint/issues/268)

D27 prohibits tuning production behavior to individual passages. A repair link,
for example, needs evidence that a later statement supplies the earlier missing
premise with the same participants and direction. Changing a fixture's nouns
must preserve that judgment, while reversing the relation can change it. When
evidence is insufficient the model can leave the gap unresolved.
[Implementation audit](https://github.com/kmmbvnr/brainlint/issues/269)

D28 supersedes D1, D2 and D24 for the decision layer: Brainlint's primary default
decider (`decider: luna`) is a three-stage iterative per-reader engine combining
cheap OpenAI Decisions API classification with prefix-blind `gpt-6-luna` judgment.
Stage 1 screens each sentence strictly prefix-blind (`s_1..s_t`, zero output tokens)
against the reader's stereotype, goal, explicit `overlay` (hard-enforcing explicit
`0` unknowns and `>= 2` knowns) and active misconceptions. Stage 2 invokes
`gpt-6-luna` (`reasoning.effort: low`, `store: false`) only on screened candidates
with host-bound sentence IDs and verbatim quote verification in the current sentence
or immediately preceding code block. Stage 3 runs a calibrated Decisions API
precision and bounded cataphora lookahead gate (`s_{t+1..t+2}` + following code)
to withdraw nitpicks, already-covered items, immediate cataphora and refusals.
The legacy deterministic rule engine remains selectable via `decider: code` (or
`--decider code`) for offline compatibility and benchmarking.
[Decision & benchmark](https://github.com/kmmbvnr/brainlint/issues/356) · [Study](research/iterative-luna-decisions/README.md)

### Interface (D8)

Mirror [Airlint](https://github.com/kmmbvnr/airlint/blob/main/docs/guide.md) unless a line below says otherwise.

- **Package**: Python ≥ 3.12, hatchling, `uv`, same ruff config (line length 100, same rule selection and ignores), pytest. MIT license. Module layout as Airlint: `cli.py`, `config.py`, `defaults.yaml`, `diagnostics.py`, `report.py`, `sources.py`, `linter.py`, `models.py`, `rules/registry.py`. Copy and adapt Airlint's `sources.py`, `diagnostics.py`, `report.py` and the config loader (same owner, MIT); do not depend on the `airlint` package.
- **CLI**: `brainlint check PATH... [--format text|json] [--config FILE] [--lang ru|en] [--explain] [--stdin-format text|md] [--backend openai|replay]`. `PATH` is a file, a directory (recursive `.txt`/`.md`, same skip list) or `-`. Default language `en`, like Airlint (D25). Exit codes `0` no findings, `1` findings, `2` error.
- **Markdown handling** as Airlint: skip code blocks, inline code, HTML comments, YAML front matter; offsets, lines and columns refer to the original file.
- **Text output**: `path:line:col: RULE message`, one finding per line.
- **JSON output**: `{"version", "diagnostics": [{rule_id, severity, message, path, start, end, line, column, end_line, end_column, metrics}], "texts": [{path, summary}]}`. Offsets are code points, BOM removed, lines and columns 1-based.
- **Personas in findings**: one diagnostic per rule and span. The affected personas go in `metrics.personas` (list of ids) and are named in the message, e.g. `LOD001 Three new concepts at once for novice, target: …`. The divergence matrix goes in `texts[].summary.personas`.
- **`--explain`**: prints a per-sentence load timeline before the findings, one column per persona (the analogue of Airlint's breath timeline).
- **Config**: `src/brainlint/defaults.yaml` holds every threshold; `--config FILE` is merged over it; `rules: {ID: {enabled, severity, params}}`; unknown keys and rule ids are errors; CLI flags override the file. Brainlint adds `personas:` (the persona set) and `llm:` (provider, models) keys.
- **Python API**: `brainlint.check_text(text, lang=..., config=...) -> list[Diagnostic]`, `brainlint.analyze_text(...)` returning the per-sentence, per-persona state trace, `brainlint.load_config(...)`, `brainlint.rules.REGISTRY` with `implemented` flags.
- **Rule ids** (family + number, like AIR/RHY/ART):

| Id | Name | What it flags |
|---|---|---|
| LOD001 | overload | Too many new or not-yet-integrated elements in one step |
| LOD002 | missing-bridge | A step that needs an unstated prerequisite or inference |
| MEM001 | cold-reference | A concept reused after it went cold, without a reminder |
| RED001 | redundant | Adds nothing for this persona: filler, repeat, or over-explained for an expert |
| MIS001 | misconception-clash | Contradicts the persona's misconception without addressing it |
| QUD001 | unmotivated | Answers a question the reader does not have yet |
| LOD003 | undefined-term | Uses a term the persona does not know as if it were known (D9) |
| REF001 | dangling-reference | Refers to something the text never introduced: "these things", "the earlier renames" (D9) |
| QUD002 | unanswered-question | Raises a question the text never answers by the end of the section (D9) |
| RED002 | off-goal | Content irrelevant to the persona's reading goal (D9) |
| QUD003 | open-question-overload | More open questions pending than the reader can hold; the reader loses the goal (D21) |
