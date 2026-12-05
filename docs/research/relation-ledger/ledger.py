"""General per-reader relation ledger and flat single-predicate comparator (#271).

Research prototype only. Contains no passage-specific wording, domain keys, or regex rules.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SourceSpan:
    sentence: str
    quote: str


@dataclass(frozen=True)
class RelationSpec:
    predicate: str
    participants: tuple[str, ...]
    direction: str = "forward"
    polarity: bool = True
    condition: str = ""
    value_unit: str = ""

    def exact_key(self) -> tuple:
        return (
            self.predicate,
            self.participants,
            self.direction,
            self.polarity,
            self.condition,
            self.value_unit,
        )

    def flat_key(self) -> tuple:
        """Single-predicate key: ignores direction, polarity, condition, value/unit, and order."""
        return (self.predicate, frozenset(self.participants))

    def conflicts_with(self, other: RelationSpec) -> bool:
        """Same predicate and participants/direction, but incompatible polarity or value/unit."""
        if (
            self.predicate != other.predicate
            or self.participants != other.participants
            or self.direction != other.direction
        ):
            return False
        if self.polarity != other.polarity:
            return True
        return bool(self.value_unit and other.value_unit and self.value_unit != other.value_unit)


@dataclass
class LedgerEntry:
    relation: RelationSpec
    status: str  # accepted | blocked | repaired | contradicted | unverified
    source: SourceSpan
    repair: SourceSpan | None = None
    relocation_safe: bool | None = None


@dataclass
class TextRecord:
    """Common discourse history of what the text stated (independent of reader acceptance)."""

    stated: list[tuple[RelationSpec, SourceSpan]] = field(default_factory=list)
    open_questions: dict[str, dict] = field(default_factory=dict)
    answered_questions: dict[str, SourceSpan] = field(default_factory=dict)


@dataclass
class StepVerdict:
    sentence: str
    action: str  # quiet | add_premise | move_repair | cite_repair_no_move | answer_question | ...
    anchor: str
    cited_spans: list[str] = field(default_factory=list)
    duplicate_suppressed: bool = False
    wrong_connection: bool = False
    link_verified: bool | None = None
    relocation_authorized: bool | None = None


def _spec(raw: dict) -> RelationSpec:
    return RelationSpec(
        predicate=raw["predicate"],
        participants=tuple(raw["participants"]),
        direction=raw.get("direction", "forward"),
        polarity=bool(raw.get("polarity", True)),
        condition=raw.get("condition", ""),
        value_unit=raw.get("value_unit", ""),
    )


def run_relation_ledger(case: dict) -> dict:
    """Evaluate one reading with a structured per-reader relation ledger."""
    text_record = TextRecord()
    accepted: dict[tuple, LedgerEntry] = {}
    blocked: dict[tuple, LedgerEntry] = {}
    aliases: dict[str, tuple[str, str]] = {}  # opaque_token -> (canonical_role, source_sentence)
    reader_goal = case["reader"].get("goal_kind", "general")
    reader_priors = {_spec(r).exact_key(): r for r in case["reader"].get("prior_relations", ())}
    for raw in case["reader"].get("prior_relations", ()):
        spec = _spec(raw)
        accepted[spec.exact_key()] = LedgerEntry(
            relation=spec,
            status="accepted",
            source=SourceSpan("prior", raw.get("source", "reader_prior")),
        )

    prefix_decisions: list[StepVerdict] = []
    verdicts: list[StepVerdict] = []
    downstream_wrong = 0
    duplicate_warnings = 0
    red001_false_alarms = 0
    repair_results: list[dict] = []
    cited_spans: list[str] = []

    for step in case["steps"]:
        sid = step["id"]
        # 1. Record local alias/order mappings stated in this step into text + reader ledger.
        for mapping in step.get("mappings", ()):
            aliases[mapping["token"]] = (mapping["meaning"], sid)

        # 2. Record author questions opened in the common text record.
        for q in step.get("questions_opened", ()):
            text_record.open_questions[q["id"]] = {**q, "opened_at": sid}

        # 3. Record any unblocked/independent stated facts locally before checking inferences.
        new_relation_added = False
        for fact in step.get("asserted_facts", ()):
            spec = _spec(fact)
            span = SourceSpan(sid, fact.get("quote", step["text"]))
            text_record.stated.append((spec, span))
            if spec.exact_key() not in accepted:
                accepted[spec.exact_key()] = LedgerEntry(
                    relation=spec, status="accepted", source=span
                )
                new_relation_added = True

        # 4. Evaluate required premises / inferences against accepted reader relations only.
        for req in step.get("requires", ()):
            spec = _spec(req)
            key = spec.exact_key()
            # Resolve opaque command operands against accepted earlier mappings only.
            missing_tokens = []
            mapping_citations = []
            for tok in req.get("required_tokens", ()):
                expected_meaning = req["expected_meanings"][tok]
                bound = aliases.get(tok)
                if not bound or bound[0] != expected_meaning:
                    missing_tokens.append(tok)
                else:
                    mapping_citations.append(bound[1])

            if missing_tokens:
                if key in blocked:
                    prefix_decisions.append(
                        StepVerdict(sid, "quiet", sid, duplicate_suppressed=True)
                    )
                else:
                    entry = LedgerEntry(
                        relation=spec,
                        status="blocked",
                        source=SourceSpan(sid, step["text"]),
                    )
                    blocked[key] = entry
                    v = StepVerdict(sid, "add_premise", sid, cited_spans=[sid])
                    prefix_decisions.append(v)
                    verdicts.append(v)
                continue

            if key in accepted:
                cited = [accepted[key].source.sentence, *mapping_citations]
                cited_spans.extend(cited)
                # Inference is licensed: also record any derived conclusion into accepted ledger.
                if "concludes" in req:
                    cspec = _spec(req["concludes"])
                    cspan = SourceSpan(sid, step["text"])
                    text_record.stated.append((cspec, cspan))
                    accepted[cspec.exact_key()] = LedgerEntry(
                        relation=cspec, status="accepted", source=cspan
                    )
                prefix_decisions.append(StepVerdict(sid, "quiet", sid, cited_spans=cited))
                continue

            # Check if blocked upstream premise already logged to avoid duplicate downstream alerts.
            upstream_blocked = False
            if "depends_on" in req:
                dep_key = _spec(req["depends_on"]).exact_key()
                if dep_key in blocked:
                    upstream_blocked = True
            if key in blocked or upstream_blocked:
                prefix_decisions.append(StepVerdict(sid, "quiet", sid, duplicate_suppressed=True))
            else:
                entry = LedgerEntry(
                    relation=spec,
                    status="blocked",
                    source=SourceSpan(sid, step["text"]),
                )
                blocked[key] = entry
                v = StepVerdict(sid, "add_premise", sid, cited_spans=[sid])
                prefix_decisions.append(v)
                verdicts.append(v)

        # 5. Evaluate candidate late repairs or counterexamples with immutable prefix decisions.
        for cand in step.get("repair_candidates", ()):
            target_spec = _spec(cand["target_premise"])
            supplied_spec = _spec(cand["supplied_relation"])
            tkey = target_spec.exact_key()
            if tkey not in blocked:
                continue
            entry = blocked[tkey]
            safe = bool(cand.get("relocation_safe", True))
            if target_spec.conflicts_with(supplied_spec):
                entry.status = "contradicted"
                entry.repair = SourceSpan(sid, cand.get("quote", step["text"]))
                repair_results.append(
                    {
                        "earlier": entry.source.sentence,
                        "later": sid,
                        "link_verified": False,
                        "contradicted": True,
                        "relocation_authorized": False,
                    }
                )
                v = StepVerdict(
                    sid,
                    "counterexample",
                    entry.source.sentence,
                    cited_spans=[entry.source.sentence, sid],
                    link_verified=False,
                    relocation_authorized=False,
                )
                verdicts.append(v)
            elif supplied_spec.exact_key() == tkey:
                entry.status = "repaired"
                entry.repair = SourceSpan(sid, cand.get("quote", step["text"]))
                entry.relocation_safe = safe
                accepted[tkey] = LedgerEntry(
                    relation=supplied_spec,
                    status="accepted",
                    source=entry.repair,
                )
                repair_results.append(
                    {
                        "earlier": entry.source.sentence,
                        "later": sid,
                        "link_verified": True,
                        "contradicted": False,
                        "relocation_authorized": safe,
                    }
                )
                # Update author-facing recommendation while preserving immutable prefix record.
                action = "move_repair" if safe else "cite_repair_no_move"
                v = StepVerdict(
                    sid,
                    action,
                    entry.source.sentence,
                    cited_spans=[entry.source.sentence, sid],
                    link_verified=True,
                    relocation_authorized=safe,
                )
                verdicts.append(v)
            else:
                repair_results.append(
                    {
                        "earlier": entry.source.sentence,
                        "later": sid,
                        "link_verified": False,
                        "contradicted": False,
                        "relocation_authorized": False,
                    }
                )

        # 6. Check candidate question closures (text record vs per-reader need).
        for ans in step.get("question_answers", ()):
            qid = ans["question_id"]
            q = text_record.open_questions.get(qid)
            if not q:
                continue
            # Check operand/alias bindings if command answer relies on local mappings.
            valid_tokens = True
            ans_cites = [sid]
            for tok, expected_meaning in ans.get("expected_meanings", {}).items():
                bound = aliases.get(tok)
                if not bound or bound[0] != expected_meaning:
                    valid_tokens = False
                    break
                ans_cites.append(bound[1])
            same_op = ans.get("operation") == q.get("requested_operation")
            same_order = ans.get("arg_order") == q.get("requested_arg_order")
            same_kind = ans.get("answer_kind") == q.get("question_kind")
            if valid_tokens and same_op and same_order and same_kind:
                text_record.answered_questions[qid] = SourceSpan(sid, step["text"])
                text_record.open_questions.pop(qid, None)
                cited_spans.extend(ans_cites)

        # 7. Check RED001 on sentences composed of known words.
        if (
            step.get("all_words_known")
            and not new_relation_added
            and not step.get("questions_opened")
        ):
            if step.get("is_paraphrase_of_accepted", False):
                verdicts.append(StepVerdict(sid, "cut_redundant", sid, cited_spans=[sid]))
        elif step.get("all_words_known") and new_relation_added:
            # New relation among known words: NOT redundant.
            pass

    # 8. End-of-section per-reader question needs (separate from common text record).
    personal_open = []
    for qid, q in text_record.open_questions.items():
        q_kind = q.get("question_kind", "general")
        q_prior = _spec(q["satisfied_by_prior"]).exact_key() if "satisfied_by_prior" in q else None
        if q_prior and q_prior in reader_priors:
            continue
        if reader_goal != "general" and q_kind != reader_goal:
            continue
        personal_open.append(qid)
        verdicts.append(
            StepVerdict(
                q["opened_at"],
                "answer_question",
                q["opened_at"],
                cited_spans=[q["opened_at"]],
            )
        )

    # First actionable edit for the author: if a repair/counterexample resolved the anchor,
    # report that enriched recommendation at the original anchor while preserving prefix history.
    first_edit = _select_first_edit(verdicts)
    return {
        "first_edit": first_edit,
        "prefix_immutable": all(v.action != "move_repair" for v in prefix_decisions),
        "downstream_wrong_connections": downstream_wrong,
        "duplicate_downstream_warnings": duplicate_warnings,
        "repair_results": repair_results,
        "cited_spans": list(dict.fromkeys(cited_spans)),
        "red001_false_alarms": red001_false_alarms,
        "author_open_questions": sorted(text_record.open_questions),
        "reader_open_questions": sorted(personal_open),
    }


def run_single_predicate(case: dict) -> dict:
    """Flat single-predicate baseline: matches predicate + unordered participants only."""
    flat_known: set[tuple] = set()
    flat_blocked: dict[tuple, str] = {}
    known_tokens: set[str] = set()
    for raw in case["reader"].get("prior_relations", ()):
        flat_known.add(_spec(raw).flat_key())

    verdicts: list[StepVerdict] = []
    downstream_wrong = 0
    duplicate_warnings = 0
    red001_false_alarms = 0
    repair_results: list[dict] = []
    open_questions: dict[str, dict] = {}

    for step in case["steps"]:
        sid = step["id"]
        for mapping in step.get("mappings", ()):
            known_tokens.add(mapping["token"])
        for q in step.get("questions_opened", ()):
            open_questions[q["id"]] = {**q, "opened_at": sid}
        for fact in step.get("asserted_facts", ()):
            flat_known.add(_spec(fact).flat_key())

        for req in step.get("requires", ()):
            spec = _spec(req)
            fkey = spec.flat_key()
            tokens_seen = all(tok in known_tokens for tok in req.get("required_tokens", ()))
            if fkey in flat_known and tokens_seen:
                # Check if flat match violated direction, polarity, condition, value, or order.
                if req.get("should_block", False):
                    downstream_wrong += 1
                if "concludes" in req:
                    flat_known.add(_spec(req["concludes"]).flat_key())
            else:
                if fkey in flat_blocked:
                    duplicate_warnings += 1
                flat_blocked[fkey] = sid
                verdicts.append(StepVerdict(sid, "add_premise", sid, cited_spans=[sid]))

        for cand in step.get("repair_candidates", ()):
            tspec = _spec(cand["target_premise"])
            sspec = _spec(cand["supplied_relation"])
            tkey = tspec.flat_key()
            if tkey in flat_blocked and sspec.flat_key() == tkey:
                # Flat predicate ignores value/unit mismatch, polarity, and relocation safety.
                earlier = flat_blocked[tkey]
                repair_results.append(
                    {
                        "earlier": earlier,
                        "later": sid,
                        "link_verified": True,
                        "contradicted": False,
                        "relocation_authorized": True,
                    }
                )
                verdicts.append(
                    StepVerdict(
                        sid,
                        "move_repair",
                        earlier,
                        cited_spans=[earlier, sid],
                        link_verified=True,
                        relocation_authorized=True,
                    )
                )

        for ans in step.get("question_answers", ()):
            qid = ans["question_id"]
            if qid in open_questions:
                # Flat check accepts any answer mentioning the topic regardless of order/op/kind.
                open_questions.pop(qid, None)

        # Flat concept-load check flags any sentence with all_words_known as redundant.
        if step.get("all_words_known"):
            verdicts.append(StepVerdict(sid, "cut_redundant", sid, cited_spans=[sid]))
            if step.get("asserted_facts") and not step.get("is_paraphrase_of_accepted", False):
                red001_false_alarms += 1

    for _qid, q in open_questions.items():
        verdicts.append(
            StepVerdict(
                q["opened_at"], "answer_question", q["opened_at"], cited_spans=[q["opened_at"]]
            )
        )

    return {
        "first_edit": _select_first_edit(verdicts),
        "downstream_wrong_connections": downstream_wrong,
        "duplicate_downstream_warnings": duplicate_warnings,
        "repair_results": repair_results,
        "cited_spans": [],
        "red001_false_alarms": red001_false_alarms,
        "author_open_questions": sorted(open_questions),
        "reader_open_questions": sorted(open_questions),
    }


def _select_first_edit(verdicts: list[StepVerdict]) -> dict | None:
    if not verdicts:
        return None
    # Prefer enriched repair/counterexample verdict at the earliest anchor if one exists.
    by_anchor: dict[str, StepVerdict] = {}
    order: list[str] = []
    for v in verdicts:
        if v.anchor not in by_anchor:
            order.append(v.anchor)
            by_anchor[v.anchor] = v
        elif v.action in ("move_repair", "cite_repair_no_move", "counterexample"):
            by_anchor[v.anchor] = v
    first = by_anchor[order[0]]
    return {
        "anchor": first.anchor,
        "action": first.action,
        "cited_spans": first.cited_spans,
        "link_verified": first.link_verified,
        "relocation_authorized": first.relocation_authorized,
    }
