# Protocol: Per-reader relation ledger vs current state and single predicate (#271)

Research-only offline study following #265. No production code changes, no fixture-specific behavior, zero paid API calls, and zero human participant outreach.

## Compared arms

1. **Ordinary CLI (`ordinary_cli`)**: Current Brainlint pipeline (`brainlint.linter.lint`) run offline with supplied extractions (reported with both shipped defaults and opt-in experimental rules `RED001`/`QUD002` so redundancy and question-closure effects stay visible).
2. **Single predicate (`single_predicate`)**: A flat reader ledger storing asserted propositions/keywords without structured participants, direction, polarity, condition, value/unit, partial-sentence survival, or relocation-safety checks. Tests whether a structured relation ledger actually adds editorial value over a flat predicate check.
3. **Per-reader relation ledger (`relation_ledger`)**: Separates the **common text record** (every stated text relation, source span, and author open question) from each reader's **personal relation ledger**:
   - Entry fields: `predicate`, `participants` (ordered tuple), `direction`, `polarity`, `condition`, `value_unit`, `status` (`accepted`, `blocked`, `repaired`, `contradicted`, `unverified`), `source_span` (`sentence_id`, `quote`), `repair_evidence` (`sentence_id`, `quote`, `relocation_safe`).
   - Only an `accepted` (or prior-supported) relation matching predicate, participants, direction, polarity, condition, and value/unit can license a subsequent inference.
   - Partial understanding is local: unrelated asserted facts in the same sentence enter the reader's accepted ledger even when a separate inference in that sentence is blocked.
   - Earlier prefix decisions stay immutable; downstream inferences depending on an already-blocked gap avoid emitting duplicate warnings while tracking downstream wrong connections separately.
   - Repair link verification is graded separately from relocation safety (#296/#302): a later explanation inside an ordered procedure, framing sequence, or protected block verifies the link without authorizing moving the sentence.
   - Author questions and per-reader needs are tracked separately (#278): a runnable command can satisfy a practical `how` goal while leaving an explanatory `why` goal unresolved.
   - `RED001` checks whether a sentence adds a **new directed relation** among already-known concepts (`level >= 2`) before flagging low-load redundancy.

## Panel structure (separate known regressions vs fresh held-out families)

- **Known regressions (8 readings across 4 families, EN & RU)**:
  1. `#289` Ferry crossing (EN & RU): valid 1-hour repair vs wrong-value 6-hour repair (same subject, mismatched duration/unit).
  2. `#296`/`#302` Relocation safety (EN & RU): valid later repair inside an ordered procedure / framing-question block (link valid, move unsafe).
  3. `#278` Question ownership (EN & RU): runnable command answers practical `how` reader, leaves explanatory `why` reader open; exact prior vs other-task prior.
  4. `#329` J230/J587 local alias & argument order (EN & RU): fixed question + candidate command, flipping earlier local alias mapping or documented argument order; missing mapping -> insufficient; late mapping -> immutable earlier decision + later repair only.
- **Fresh held-out paired families (16 readings across 6 families, EN & RU)**:
  5. Identical vocabulary, reversed direction (`A -> B` vs `B -> A`, EN & RU).
  6. Identical vocabulary, changed owner / condition / polarity (EN & RU).
  7. Independent fact beside a blocked inference (local partial understanding + no duplicate downstream warning, EN & RU).
  8. Genuine counterexample refuting an earlier premise instead of repairing it (EN & RU).
  9. Fresh opaque local identifiers (`kx-7`/`mr-4` and RU `бк-7`/`мр-4`) + unrelated mapping + wrong operation controls, scoring exact earlier span citations.
  10. `RED001` on a new relation among already-known words vs genuine paraphrase, plus quiet clear EN/RU controls.

## Metrics (reported separately for known regressions and held-out families)

- First actionable edit accuracy (exact location + action type, or warranted silence).
- Downstream wrong connections (inferences falsely licensed by mismatched owner, direction, condition, polarity, value/unit, or blocked premise).
- Repair link correctness AND safe-to-relocate judgment (scored separately).
- Exact earlier span citation accuracy on opaque-mapping and alias decisions.
- `RED001` false alarms on new relations among known words.
- Duplicate downstream warnings on already-blocked gaps.
- Cost (USD 0.00 — offline deterministic comparison).

## Human validation design (exploratory, zero outreach)

Cross-references the delivered blinded reader-pilot protocol in `qa/reader-pilot/` (#282, PR #287): 5–10 consenting novice and experienced readers across 3–4 unfamiliar articles, collecting first rereading/difficulty location, reason, optional later repair, and mechanism retell before showing any tool warnings. Records agreement, unflagged difficulties, and false alarms. Human participant count is 0; no recruitment or invented participant data.
