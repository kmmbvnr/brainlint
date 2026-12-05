# Does grouping the same words for different readers improve definition advice?

**Neither change recovered a first useful edit.** On 24 independently judged English and Russian readings, all four offline variants stayed silent. Silence was appropriate on 16 readings. On the other eight the novice needed help at line 2. Four needed an actionable definition, two needed a causal connection, and two needed a way to select or orient the correct object. The comparison gives no reason to ship either change.

## What the four arms actually saw

The 12 passages each had a novice profile, an expert profile and a goal. QA supplied prose profiles and original texts. The panel contained no recorded live extractions, concept IDs, explicit mastery levels or annotated source spans for the runner. To keep the study offline, the experiment supplied a deterministic lexical extraction to the shipped CLI at `0048f30`. Baseline consequently measures the ordinary decision and rendering code with that surrogate. It cannot estimate how the production extractor would handle these passages. The [frozen protocol](protocol.md) and [runner](run.py) predate the panel run.

| Arm | Supplied phrase/entity binding | Eligibility for author advice | Correct first action or silence | Required edits found | Unnecessary edits |
|---|---|---|---:|---:|---:|
| Baseline | Shared word spans and explicitly quoted names | Shipped rule | 16/24 | 0/8 | 0 |
| Binding only | Prefer the longest quoted phrase or literal phrase also present in this reader's prior | Shipped rule | 16/24 | 0/8 | 0 |
| Eligibility only | Shared baseline extraction | Also admit a grounded use explicitly marked unfamiliar by the profile grammar | 16/24 | 0/8 | 0 |
| Both | Reader-dependent phrase binding | Extended eligibility | 16/24 | 0/8 | 0 |

The runner used the same reader configuration and message templates for every arm of a reading. It kept surrounding rules enabled. The surrogate supports literal spans and a narrow explicit-definition pattern. It supplies no implicit premises, pronoun resolutions or missing operations. The binding switch can change what words name one object. The eligibility switch can admit a previously rejected use to LOD003. Neither switch generates an operational distinction or resolves an omitted argument.

## Why the arms tied

Across 72 sentence presentations the shared tagger supplied **390 used references and four introduced references**. These counts include both readers. Reader-dependent grouping changed the extraction on **1/24 readings** and the displayed advice on **0/24**. The two profiles produced different groupings in just **1/12 passages**. The eligibility switch had no opportunity on these inputs: the frozen grammar derived some positive knowledge strings from 21/24 profiles but derived an explicit negative string from **0/24**. Six readings had any literal overlap between positive strings and supplied references. A positive overlap is an implementation event, not an independently verified item of professional knowledge.

Two disjoint mechanical controls checked that both switches could affect a decision. An English and a Russian instruction used an original two-word instrument name. Each profile explicitly disclaimed knowledge using syntax accepted by the grammar. Baseline and binding-only produced zero warnings in the two controls. Eligibility-only requested a definition of the adjective in both. Enabling binding as well located the complete two-word name in both. These positive controls were written after the panel output lock, excluded from all primary denominators and never used for tuning. They establish that a literal disclaimer can activate the experiment. They do not establish that readers generally describe missing knowledge this way.

## Which editorial needs survived

- **Unfamiliar technical labels:** 0/2 needed explanations. **Familiar words with a specialized meaning:** 0/2 needed distinctions. Recognition of the surface word would have been insufficient to perform the action.
- **Causal links:** 0/2. **Operational selection or orientation:** 0/2. In an elliptical instruction, expanding an omitted verb can still leave the reader unable to choose the correct object. A generic request to define a word would not supply that criterion.
- **Appropriate silence:** 16/16, including 4/4 ordinary-word controls and 4/4 already-explained controls across the two readers. Across all cases the novice scored 4/12 and the expert 12/12. Each language scored 8/12. There were zero false definition requests, zero unnecessary later edits and zero emitted spans; precision and emitted-span accuracy are undefined. The expert result is compatible with a system that always stays quiet.

The immediate limitation is observability. The profile grammar found no explicit unfamiliar item and the lexical surrogate could not represent four required relations or operations. Changing ranking cannot distinguish those needs on these outputs. A more informative comparison would first verify, on disjoint cases, that both candidate bindings and prior evidence reach the decision stage. It would then score whether the author suggestion actually supplies the necessary distinction. This study establishes no production improvement over the existing full pipeline.

## Reproduction and independence

QA froze the original panel and an independent scoring key before generation. The protocol was published at `65cf1e5` and the runner at `f1ef7d8`. The runner permuted the four arm labels independently for each reading. QA locked 96 complete judgments before the assignment was released. Input SHA-256 `50bae072a1d34f91c557ad9968bc28a182c78638fbc77a2d84c09683d508e93e`, masked output `6f0102c2b6eb3f7423d91070d5018bf8be3b8defd95abd9cb359fb681ed635ab`, locked scores `cffc8f2a3fa2fbfae077fec09ee31335d7e1ef0da59eebdace0bf278f2181147`. The arm assignment is random on rerun. With the original input available locally, use the following command from the repository root. Use separate private directories for cards and assignment.

```sh
uv run python docs/research/term-boundaries/run.py "$LOCAL_PANEL" "$CARDS_DIR" "$PRIVATE_DIR"
```

QA authored the original CC0-1.0 panel with Codex (GPT-6 family) on 2026-12-05. Reconstructed prompt: write short English and Russian workshop instructions for a new worker and an experienced local worker. Vary novel names, everyday and local meanings, prior explanations, and missing causal or procedural cues. Lock the first needed edit and harmful extras before viewing outputs. The two mechanical controls are original research fixtures by Codex (GPT-6 family), same date, CC0-1.0. Their prompt was to exercise both switches with a disjoint two-word name explicitly marked unfamiliar in each language. The panel, mappings and per-case judgments stay local. No API requests, data transfers to external services or production edits were made. Spend was **$0**. QA measured author advice for simulated reader profiles; there were no human participant outcomes. [QA freeze](https://github.com/kmmbvnr/brainlint/issues/285#issuecomment-7431076053) · [Independent scores](https://github.com/kmmbvnr/brainlint/issues/285#issuecomment-7431168836)
