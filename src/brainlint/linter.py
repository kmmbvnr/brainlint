"""Run the reader pipeline and the enabled rules over one text."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from brainlint.backends import BackendError, Decider, Extractor, build_backends, build_decider
from brainlint.config import Config, RuleConfig
from brainlint.diagnostics import Diagnostic, LineIndex, Severity
from brainlint.divergence import advice
from brainlint.experiment import ExperimentState
from brainlint.models import PersonaSet, Section, Sentence
from brainlint.outcomes import reader_outcomes
from brainlint.pipeline import SentenceStep, run
from brainlint.procedure import ProcedureHistory
from brainlint.reader_decider import LunaDecider
from brainlint.resolution import notices
from brainlint.rules import REGISTRY, Rule, all_rules
from brainlint.rules.decider import RuleDecider
from brainlint.rules.messages import message as reader_message
from brainlint.rules.messages import replay_message
from brainlint.rules.paired_edits import edit_message, paired_edit
from brainlint.rules.postpass import finalize
from brainlint.sources import SourceText
from brainlint.splitter import split_source


@dataclass(slots=True)
class Analysis:
    """The per-sentence, per-persona trace of one text."""

    path: str
    lang: str
    backend: str
    personas: PersonaSet
    sections: list[Section]
    steps: list[SentenceStep]
    usage: dict[str, Any] | None = None
    """LLM calls, cache hits, tokens and estimated cost, when a live backend ran."""

    reader_outcomes: list[dict] = field(default_factory=list)
    decider: str = "code"
    notices: list[Diagnostic] = field(default_factory=list)

    @property
    def sentences(self) -> list[Sentence]:
        return [step.sentence for step in self.steps]

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "lang": self.lang,
            "backend": self.backend,
            "decider": self.decider,
            "personas": self.personas.ids,
            "primary": self.personas.primary.id,
            "reader_outcomes": self.reader_outcomes,
            "sections": [s.model_dump(mode="json") for s in self.sections],
            "sentences": [
                {
                    **step.sentence.model_dump(mode="json"),
                    "extraction": step.extraction.model_dump(mode="json"),
                    "personas": {
                        p.persona_id: {
                            "load": p.load,
                            "reading_events": list(p.reading_events),
                            "load_ceiling": p.load_ceiling,
                            "withdrawn": p.decision.withdrawn,
                            "signals": [s.model_dump() for s in p.decision.signals],
                        }
                        for p in step.personas
                    },
                }
                for step in self.steps
            ],
        }


def analyze(
    source: SourceText,
    config: Config,
    extractor: Extractor | None = None,
    decider: Decider | None = None,
    *,
    profile_priors=None,
) -> Analysis:
    if profile_priors is not None and config.backend != "replay":
        raise BackendError("profile priors require the replay backend")
    personas = config.require_personas()
    if extractor is None:
        need_extraction = config.decider != "luna" or config.backend != "openai"
        extractor, built = build_backends(
            config, source=source.path, need_extraction=need_extraction
        )
        decider = decider or built
    elif decider is None:
        decider = build_decider(config, extractor=extractor)
    if profile_priors is not None and not isinstance(decider, RuleDecider):
        raise BackendError("profile priors need recorded extractions without frozen decisions")
    sections, sentences = split_source(source)
    histories = {p.id: ProcedureHistory() for p in personas.personas}
    experiments = {p.id: ExperimentState() for p in personas.personas}
    final_states = {}
    steps = list(
        run(
            sentences,
            personas,
            extractor,
            decider,
            config.lang,
            memory=config.memory,
            final_states=final_states,
            profile_priors=profile_priors,
            histories=histories,
            experiments=experiments,
            sections=sections,
            code_blocks=source.code_blocks,
            text=source.text,
        )
    )
    pauses = []
    if isinstance(decider, RuleDecider):
        finalize(steps, config, decider)
    elif isinstance(decider, LunaDecider):
        if config.llm["resolution_notices"]:
            records = {}
            decider.goal.gate_records = records
            try:
                decider.finalize(steps, config, code_blocks=source.code_blocks, text=source.text)
            finally:
                decider.goal.gate_records = None
            pauses = list(notices(steps, config, decider, records, source))
        else:
            decider.finalize(steps, config, code_blocks=source.code_blocks, text=source.text)
    usage = getattr(extractor, "usage", None)
    summary = usage.to_dict() if usage is not None else None
    decider_usage = getattr(decider, "usage", None)
    if decider_usage is not None:
        du = decider_usage.to_dict()
        summary = dict(summary or {})
        for key in ("calls", "cache_hits", "input_tokens", "cached_input_tokens", "output_tokens"):
            summary[key] = summary.get(key, 0) + du[key]
        amounts = (summary.get("estimated_cost_usd", 0), du["estimated_cost_usd"])
        summary["estimated_cost_usd"] = round(sum(amounts), 6) if None not in amounts else None
        summary["reader_decisions"] = du
    goal = getattr(decider, "goal", None)
    if goal is not None:
        decisions = goal.summary()
        summary = dict(summary or {})
        for key in ("calls", "cache_hits", "input_tokens", "cached_input_tokens", "output_tokens"):
            summary[key] = summary.get(key, 0) + decisions[key]
        amounts = (summary.get("estimated_cost_usd", 0), decisions["estimated_cost_usd"])
        summary["estimated_cost_usd"] = round(sum(amounts), 6) if None not in amounts else None
        summary["decisions"] = decisions
    index = LineIndex(source.text)
    if isinstance(decider, LunaDecider):
        outcomes = decider.reader_outcomes(personas, steps, sections, index)
    else:
        outcomes = reader_outcomes(
            personas, final_states, steps, sections, index, histories, experiments
        )
    if profile_priors is not None:
        for row in outcomes:
            row["profile_priors"] = {
                "arm": profile_priors.arm,
                "events": final_states[row["reader"]].trace,
            }
    return Analysis(
        notices=pauses,
        path=source.path,
        lang=config.lang,
        backend=config.backend,
        personas=personas,
        sections=sections,
        steps=steps,
        usage=summary,
        reader_outcomes=outcomes,
        decider="luna" if isinstance(decider, LunaDecider) else "code",
    )


@dataclass(slots=True)
class LintContext:
    """What a rule sees: the text, its settings, the analysis and a shared summary."""

    source: SourceText
    config: Config
    analysis: Analysis
    index: LineIndex
    summary: dict[str, Any]
    rule: Rule | None = None
    rule_config: RuleConfig | None = None

    @property
    def text(self) -> str:
        return self.source.lint_text

    @property
    def params(self) -> dict[str, Any]:
        return self.rule_config.params if self.rule_config else {}

    def diagnostic(
        self,
        start: int,
        end: int,
        message: str,
        metrics: dict[str, Any] | None = None,
        personas: list[str] | None = None,
    ) -> Diagnostic:
        """Build a diagnostic for the current rule; line/column are computed here.

        Severity is the rule's when the primary persona is affected (or no persona is named),
        otherwise ``info`` (D17).
        """
        if self.rule is None or self.rule_config is None:
            raise RuntimeError("LintContext.diagnostic() called outside a rule check")
        severity = self.rule_config.severity or self.rule.default_severity
        metrics = dict(metrics or {})
        if personas is not None:
            metrics["personas"] = personas
            if self.analysis.personas.primary.id not in personas:
                severity = Severity.INFO
        line, column = self.index.position(start)
        end_line, end_column = self.index.position(end)
        return Diagnostic(
            rule_id=self.rule.id,
            severity=severity,
            message=message,
            path=self.source.path,
            start=start,
            end=end,
            line=line,
            column=column,
            end_line=end_line,
            end_column=end_column,
            metrics=metrics,
        )


def _signal_diagnostics(ctx: LintContext) -> list[Diagnostic]:
    """One diagnostic per rule and sentence from the decision layer's signals.

    The affected personas are merged into ``metrics.personas`` and named in the message.
    """
    order = ctx.analysis.personas.ids
    repair_sources = {
        (reader.persona_id, event["earlier"], event["premise"].rstrip(".")): event["sentence"]
        for step in ctx.analysis.steps
        for reader in step.personas
        for event in reader.reading_events
        if event["kind"] == "repair"
    }
    diagnostics = []
    steps_by_id = {s.sentence.id: s for s in ctx.analysis.steps}
    profiles = {p.id: p for p in ctx.analysis.personas.personas}
    for step in ctx.analysis.steps:
        groups = {}
        for reader in step.personas:
            for signal in reader.decision.signals:
                key = signal.rule_id, signal.span or step.sentence.span, signal.variant
                groups.setdefault(key, {}).setdefault(reader.persona_id, []).append(signal)
        additions = {}
        for reader in step.personas:
            for signal in reader.decision.signals:
                extra = paired_edit(
                    step,
                    reader,
                    signal,
                    profiles[reader.persona_id],
                    steps_by_id,
                    repair_sources,
                )
                if not extra:
                    continue
                rule, quote, detail, source = extra
                group_key = (rule, signal.span or step.sentence.span, "")
                existing = groups.get(group_key, {})
                # Share the same move across audiences when another reader already
                # has it as their primary action at this location.
                if rule == "LOD002" and any(
                    other.quote == quote
                    and other.detail == detail
                    and repair_sources.get((rid, step.sentence.id, detail)) == source
                    for rid, signals in existing.items()
                    for other in signals
                ):
                    reason = next(s for s in reader.decision.candidates if s.rule_id == rule)
                    existing[reader.persona_id] = [reason]
                else:
                    key = signal.rule_id, signal.span or step.sentence.span, signal.variant
                    additions.setdefault(key, {}).setdefault(extra, []).append(reader.persona_id)
        for (rule_id, span, variant), group in groups.items():
            if rule_id not in REGISTRY:
                raise ValueError(f"{step.sentence.id}: unknown rule id {rule_id}")
            ctx.rule, ctx.rule_config = REGISTRY[rule_id], ctx.config.rule(rule_id)
            if not ctx.rule_config.enabled:
                continue
            notes = {reader: signals[0].note for reader, signals in group.items()}
            personas = sorted(notes, key=order.index)
            details = list(dict.fromkeys(note for note in notes.values() if note))
            message = replay_message(ctx.config.lang, ctx.rule, personas)
            if details:
                message += ": " + "; ".join(details)
            also = {
                p.persona_id: p.decision.also
                for p in step.personas
                if p.persona_id in notes and p.decision.also
            }
            metrics = {"sentence": step.sentence.id, "notes": notes}
            if rule_id == "LOD002":
                links = {
                    p.persona_id: [e for e in p.reading_events if e["kind"] == "gap"]
                    for p in step.personas
                    if p.persona_id in group
                }
                if any(links.values()):
                    metrics["reader_links"] = links
            if variant:
                metrics["variant"] = variant
            if also and not variant and rule_id not in ("QUD002", "QUD003"):
                metrics["also"] = also
            audiences = {}
            evidence = {}
            related = []
            for reader, signals in group.items():
                for signal in signals:
                    if not signal.quote:
                        continue
                    item = {
                        "quote": signal.quote,
                        "detail": signal.detail,
                        "related": signal.related,
                    }
                    if signal.note:
                        item["edit"] = signal.note
                    if signal.object_id:
                        item["object_id"] = signal.object_id
                    if signal.concepts:
                        item["concepts"] = signal.concepts
                    if signal.count:
                        item["count"] = signal.count
                    evidence.setdefault(reader, []).append(item)
                    repaired_at = None
                    if rule_id == "LOD002" and not variant:
                        repair_id = repair_sources.get((reader, step.sentence.id, signal.detail))
                        if repair_id:
                            repair = steps_by_id[repair_id].sentence
                            repaired_at = ctx.index.position(repair.span[0])[0]
                            item["repair_line"] = repaired_at
                    key = (
                        signal.quote,
                        signal.detail,
                        tuple(signal.related),
                        signal.count,
                        repaired_at,
                        signal.note,
                    )
                    audience = audiences.setdefault(key, [])
                    if reader not in audience:
                        audience.append(reader)
                    related.extend(signal.related)
            if related:
                metrics["related"] = list(dict.fromkeys(related))
            if evidence:
                metrics["evidence"] = evidence
                parts = []
                for (quote, detail, refs, count, repair_line, edit), readers in audiences.items():
                    if edit:
                        ru = ctx.config.lang == "ru"
                        conj = " и " if ru else " and "
                        aud = (
                            ", ".join(readers[:-1]) + conj + readers[-1]
                            if len(readers) > 1
                            else readers[0]
                        )
                        q_fmt = f"«{quote}»" if ru else f"“{quote}”"
                        prefix = (
                            f"Для читателей {aud}, {q_fmt}: "
                            if ru
                            else f"For {aud} readers, {q_fmt}: "
                        )
                        edit_lbl = " Правка: " if ru else " Edit: "
                        parts.append(f"{prefix}{detail}{edit_lbl}{edit}")
                    else:
                        parts.append(
                            reader_message(
                                ctx.config.lang,
                                variant or rule_id,
                                readers,
                                quote,
                                detail,
                                refs,
                                count,
                                repair_line,
                            )
                        )
                message = " ".join(parts)
            companion_audiences = additions.get((rule_id, span, variant), {})
            if companion_audiences:
                edits = []
                for (rule, quote, detail, source_id), ids in companion_audiences.items():
                    source = steps_by_id[source_id].sentence if source_id else None
                    line = ctx.index.position(source.span[0])[0] if source else None
                    action = edit_message(ctx.config.lang, rule, ids, quote, detail, line)
                    edits.append(
                        dict(
                            rule=rule,
                            readers=ids,
                            quote=quote,
                            detail=detail,
                            source_line=line,
                            source_span=source.span if source else None,
                            message=action,
                        )
                    )
                    message += " " + action
                metrics["additional_edits"] = edits
            diagnostics.append(
                ctx.diagnostic(
                    *span,
                    message,
                    metrics,
                    personas=personas,
                )
            )
    ctx.rule = ctx.rule_config = None
    return diagnostics


def divergence(
    analysis: Analysis, index: LineIndex, diagnostics: list[Diagnostic]
) -> dict[str, Any]:
    """The divergence matrix: rule ids per persona for every sentence with a signal."""
    ids = analysis.personas.ids
    counts = dict.fromkeys(ids, 0)
    matrix = []
    by_sentence = {}
    final_findings = {}
    for d in diagnostics:
        anchor = d.metrics.get("sentence")
        if anchor is None:
            anchor = next(
                (
                    s.sentence.id
                    for s in analysis.steps
                    if s.sentence.span[0] <= d.start < s.sentence.span[1]
                ),
                None,
            )
        if anchor is None:
            continue
        rules = by_sentence.setdefault(anchor, {p: [] for p in ids})
        final_findings.setdefault(anchor, []).append(d)
        for reader in d.metrics.get("personas", ids):
            counts[reader] += 1
            if d.rule_id not in rules[reader]:
                rules[reader].append(d.rule_id)
    for step in analysis.steps:
        rules = by_sentence.get(step.sentence.id)
        if not rules:
            continue
        line, column = index.position(step.sentence.span[0])
        matrix.append(
            {
                "sentence": step.sentence.id,
                "start": step.sentence.span[0],
                "end": step.sentence.span[1],
                "line": line,
                "column": column,
                "rules": rules,
                "advice": advice(
                    final_findings[step.sentence.id], analysis.personas, analysis.lang
                ),
            }
        )
    return {
        "ids": ids,
        "primary": analysis.personas.primary.id,
        "counts": counts,
        "matrix": matrix,
    }


@dataclass(slots=True)
class LintResult:
    path: str
    diagnostics: list[Diagnostic]
    summary: dict[str, Any] = field(default_factory=dict)
    analysis: Analysis | None = None
    source_text: str = ""


def lint(
    source: SourceText,
    config: Config,
    extractor: Extractor | None = None,
    decider: Decider | None = None,
    *,
    profile_priors=None,
) -> LintResult:
    analysis = analyze(source, config, extractor, decider, profile_priors=profile_priors)
    index = LineIndex(source.text)
    ctx = LintContext(source=source, config=config, analysis=analysis, index=index, summary={})
    diagnostics = _signal_diagnostics(ctx)
    for rule in all_rules():
        rule_config = config.rule(rule.id)
        if not rule_config.enabled or rule.check is None:
            continue
        ctx.rule, ctx.rule_config = rule, rule_config
        diagnostics.extend(rule.check(ctx))
    diagnostics.sort(key=lambda d: (d.start, d.end, d.rule_id))
    summary = {
        "lang": config.lang,
        "backend": config.backend,
        "sentences": len(analysis.steps),
        "sections": len(analysis.sections) - 1,
        "reader_outcomes": analysis.reader_outcomes,
        "personas": divergence(analysis, index, diagnostics),
        **({"llm": analysis.usage} if analysis.usage is not None else {}),
        **ctx.summary,
    }
    if analysis.notices:
        diagnostics.extend(analysis.notices)
        diagnostics.sort(key=lambda d: (d.start, d.end, d.rule_id))
    return LintResult(
        path=source.path,
        diagnostics=diagnostics,
        summary=summary,
        analysis=analysis,
        source_text=source.text,
    )
