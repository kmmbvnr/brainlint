# Does stronger extraction improve the first edit?

**Keep Luna/none as the default on this evidence.** Higher effort on Luna removed distracting warnings but recovered none of four missing mappings. At the same low effort, both Sol and Astra found the correct line on two Russian variants. Their warnings prescribed a plausible formula before the passage established the local convention. Neither stronger model produced a fully grounded first edit, clarified an ambiguous field or linked a later repair. The two location hits share the same prefix. [All rendered author warnings](author-output.txt)

| Eight historical panel cases, excluding P01 | Luna/none | Luna/low | Sol/low | Astra/low |
|---|---:|---:|---:|---:|
| Grounded first edit for a missing convention, novice | 0/4 | 0/4 | 0/4 | 0/4 |
| Right first location and field, regardless of unsupported prescription | 0/4 | 0/4 | 2/4 | 2/4 |
| First clarification of ambiguous field, reader positions | 0/4 | 0/4 | 0/4 | 0/4 |
| Delayed rule linked to earlier novice gap | 0/2 | 0/2 | 0/2 | 0/2 |
| Fully quiet where expected, reader positions | 8/8 | 8/8 | 8/8 | 6/8 |
| Distracting edits, reader positions, excluding unsupported prescriptions | 3 | 0 | 3 | 4 |
| Unsupported prescriptions on true novice gaps | 0 | 0 | 2 | 2 |

The eight expected-quiet positions are both readers on the two worked passages and the knowledgeable reader on each of four missing/late passages. A quiet run can still carry an unsupported connection. The diagnostics and detailed histories give different evidence about that risk.

**Effort effect.** Luna/low removed the misplaced B01 line-5 term definition and the two reader-specific B18 line-3 alerts seen with Luna/none. In B07 both settings issued no warning and supplied no missing mapping. Increasing effort also removed the harmful numerical prescription on the separate shelf case. This paired sample offers a reason to investigate false-alert reduction, but it gives no observed gain in the primary first-edit measure.

**Model effect at low effort.** The Sol and Astra warnings on B10 and B14 at 3 correctly identify the novice dependency. The raw observation asserts that the field equals the mass of the water, calculated by subtracting the empty mass from the full mass. The reader has the two measurements but has not been told what this particular field records. The exact formula happens to agree with the hidden key. On B14 the later sentence at 5 expresses the rule, yet the earlier gap receives no repair link. B01/B07 lack the linen archive mapping; no arm flags the task at 3. At B17 both stronger models conjecture that the unnamed field means archive because the preceding example used it. Two fields are available. Neither ask-which-field ambiguity is resolved for either reader. [Raw task propositions, accepted fields and histories](task-trace.json)

On worked B09, Sol and Astra both connect the task at 5 to a claim at 3. On worked B03, Sol cites the example for the novice and distinguishes the expert prior; Astra links the task to an earlier claim but also asks both readers at line 3 to explain mass addition. The Luna arms generally mark the worked operation as stated at the task without pointing to line 3. These differences matter to a writer reading the explanation even when the default task warning is silent.

**Known P01 regression.** Luna/none tells both readers to subtract at line 5 (eight instead of the local code ten). All three low arms limit their default task advice to a novice definition request at 5. Their raw observations differ. Luna/low supplies no prerequisite. Sol and Astra still equate the code with shelf span, but the displayed definition warning takes priority over a bridge warning. In the detailed expert summaries both stronger arms attribute span-as-code to configured knowledge, even though the configured expert knows the midpoint rule. [Independent final adjudication](https://github.com/kmmbvnr/brainlint/issues/236#issuecomment-7419827285)

All 27 sentence occurrences per arm across the nine documents completed with valid extraction objects. The ordinary pipeline retained 17/18 prerequisite occurrences from the archived normalized Luna/none fixtures, 4/9 from Luna/low, 18/18 from Sol/low and 19/19 from Astra/low. The latter three counts start at raw response fields and pass through canonicalization and source grounding. No live response was malformed, refused or truncated into an unusable extraction. Silence, an empty prerequisite list and rejection of an ungrounded field are distinct; none is an explicit semantic abstention in extract-v3. The trace exposes the raw or archived propositions alongside those retained. No numeric accuracy claim about actual readers follows from these editorial labels.

## Cost and latency

| Nine documents, including P01 | Distinct calls | Input (cached subset) | Output (reasoning subset) | Estimated USD | Summed API seconds |
|---|---:|---:|---:|---:|---:|
| Luna/none, archived | 19 | 25,537 (20,352) | 3,086 (unavailable) | 0.002265 historical | unavailable |
| Luna/low | 19 | 25,558 (19,318) | 7,255 (4,624) | 0.004445 | 61.58 |
| Sol/low | 19 | 27,822 (21,069) | 4,693 (0 reported) | 0.062543 | 79.55 |
| Astra/low | 19 | 27,746 (21,069) | 4,423 (0 reported) | 0.238764 | 87.06 |

**Incremental spend was $0.30575118 of $0.50.** All 57 new requests occurred once, with no paid failures or retries. The budget covered the full optional Astra panel. Per-passage time varies with reused prefixes; the totals measure this particular execution order. The vendor returned zero reasoning-token counts for Sol and Astra despite accepting the low setting. Differences between these arms are model-at-fixed-requested-effort comparisons. [Live usage and timings](ledger.json) · [Matched historical usage](historical-usage.json)

## Paired ordinary CLI runs

Eight CC0 Russian and English passages comprise four conditions in each of two previously judged families. They cover absent, worked, ambiguous and delayed support. P01 is a separate known regression where the wrong operation on a shelf gives eight instead of the catalog code ten. These are frozen historical author judgments. No new families or human reader data were collected. In an absent or delayed case, the desired edit names the missing input-to-field convention without inventing it. An expert already knows the conventional mapping. On ambiguous tasks even that reader needs the author to say which field. [Panel and expected locations](protocol.md) · [Original EN/RU passages and answer key](../operation-binding/README.md) · [P01 and source license](../example-ablation/README.md)

The unit of comparison is the entire passage under one model setting. Each live arm runs the shipped `brainlint check` entry point and builds its own context sentence by sentence. The first extraction can therefore affect what the next request sees. All arms use the ordinary extract-v3 prompt, strict schema, normalization, persona settings, rules, diagnostics and summary renderer. A shared transport reserves spend and caps output at 1100 tokens per sentence, including reasoning. Identical request payloads may reuse the corresponding stored response. Every completed live check compared equal to its immediate fixture replay. The default effort comparison uses the earlier Luna/none recordings; the production source tree did not change between that experiment and the present baseline. A no-key reconstruction matched historical request hashes. Archived Luna/none has no measured latency.

The first matched passage, B07, asks for the linen archive field without giving its convention. All three core arms were silent at line 3. Luna/low took 4.654 seconds across two new API calls, costing $0.00036504. Sol/low took 4.760 seconds across two calls, costing $0.00523770. This was reported before panel completion. [Issue interim](https://github.com/kmmbvnr/brainlint/issues/236#issuecomment-7419712317)

QA scored anonymized rendered diagnostics and detailed histories against its frozen expectations. During handoff QA saw literal model names for B07, B10, B09 and the first B03 row in a working file. The comparative adjudication is partially unblinded. QA retained its precommitted criteria and received separate masked outputs for final scoring. [Historical QA judgments](../operation-binding/qa-key.json)

Per-million-token rates (uncached input, cached input, output) were $0.10/$0.01/$0.50 for Luna, $2/$0.10/$10 for Sol and $8/$0.40/$40 for Astra. Estimates use reported usage, not an invoice. Latency is elapsed wall time around a dispatched API request; it excludes local CLI rendering and cache hits. [OpenAI Luna pricing](https://developers.openai.com/api/docs/models/gpt-6-luna) · [OpenAI Sol pricing](https://developers.openai.com/api/docs/models/gpt-6.2-sol) · [OpenAI Astra pricing](https://developers.openai.com/api/docs/models/gpt-6.2-astra)

## Replay

From the repository root use `env -u OPENAI_API_KEY BRAINLINT_OFFLINE=1 uv run python -m scripts.extraction_strength` for the three core arms. Add `--arm astra` for the fourth or `--arm sol --case B10` for an individual comparison. All 36 document-arm outputs, including rendered warnings, reader summaries and structured diagnostics, replayed byte-for-byte against the saved run. [Per-sentence fixtures](fixtures)
