"""Experimental reader-verified shortening (#401, #426).

An LLM (or explicit enumeration) proposes candidate sentence cuts, and a comparative
whole-passage per-persona verifier checks each cut before accepting it:

- The verifier receives the full original text (with sentence IDs), the shortened
  candidate text after removal, the removed sentence, and the reader profile/goal.
- It runs k = 2 independent checks asking whether deleting the sentence is safe for
  this reader without breaking any later sentence or losing a caveat or needed fact,
  and refuses the cut on ANY unsafe verdict.

Never modifies the user's input file in place; returns shortened text plus a complete
accepted/refused cut log with blocking sentence and reason per persona.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

from brainlint.diagnostics import LineIndex
from brainlint.llm import Usage, make_openai_client
from brainlint.models import Persona, Section, Sentence
from brainlint.sources import SourceText, make_source
from brainlint.splitter import split_source

if TYPE_CHECKING:
    from brainlint.config import Config

_WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")

COMPARATIVE_VERIFY_SYSTEM = (
    "You are a strict comparative reading verifier checking whether deleting one sentence "
    "(removed_sentence) from an explanatory text is safe for the given reader.\n"
    "You can see the full original text (and numbered sentence list), the shortened candidate "
    "text after removal, removed_sentence, and the target reader's profile and goal.\n"
    "Answer whether it is SAFE to delete removed_sentence without breaking any later sentence "
    "or losing essential meaning for this reader.\n"
    "Return safe=false if ANY of the following holds:\n"
    "1. (dependency) Deleting removed_sentence leaves a later sentence dangling, ambiguous, "
    "unmotivated, or missing a referent, definition, motivating question, contrast, sequential "
    "step, or concrete number/source it relies on.\n"
    "2. (caveat) removed_sentence hedges, limits, attributes, qualifies, or corrects a claim "
    "that still remains in the shortened text, so removing it would make the remaining claim "
    "overstated, unattributed, or misleading.\n"
    "3. (needed_fact) removed_sentence carries a concrete fact, quantitative rule, source or "
    "provenance citation, condition, lookup entry, example, or actionable step that this reader "
    "needs for their goal and that the remaining text does not state.\n"
    "Return safe=true (kind='none', blocking_sentence_id='') ONLY when deleting removed_sentence "
    "is completely harmless — empty filler, throat-clearing, redundant paraphrase already covered "
    "by the remaining text, or an optional aside this reader can lose without missing a needed "
    "link, caveat, or fact.\n"
    "If safe=false, set blocking_sentence_id to the ID of the later sentence that breaks (or "
    "the ID of removed_sentence itself when the loss is a caveat or standalone needed fact), "
    "and write a concise one-sentence reason in the document language."
)

COMPARATIVE_VERIFY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["safe", "blocking_sentence_id", "kind", "reason"],
    "properties": {
        "safe": {"type": "boolean"},
        "blocking_sentence_id": {"type": "string"},
        "kind": {
            "type": "string",
            "enum": ["dependency", "caveat", "needed_fact", "none"],
        },
        "reason": {"type": "string"},
    },
}

PROPOSER_SYSTEM = (
    "You propose candidate sentences to delete when shortening an explanatory text for a "
    "specific reader. Propose ONLY sentences that look like filler, framing, redundant "
    "paraphrase, or optional asides for this reader — NEVER propose deleting core definitions, "
    "required steps, key numbers, citations, caveats, or antecedents that later sentences need. "
    "Return candidate sentence IDs ordered from safest-to-cut first. If nothing should be cut, "
    "return an empty list."
)

PROPOSER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["candidates"],
    "properties": {
        "candidates": {"type": "array", "items": {"type": "string"}},
    },
}


@dataclass(frozen=True)
class CutVerdict:
    allowed: bool
    blocked_by: str | None = None
    block_layer: str | None = None
    block_kind: str | None = None
    reason: str = ""
    usd: float = 0.0


@dataclass(frozen=True)
class CutRecord:
    sentence_id: str
    line: int
    text: str
    accepted: bool
    blocked_by: str | None = None
    block_layer: str | None = None
    block_kind: str | None = None
    reason: str = ""


@dataclass
class ShortenResult:
    path: str
    persona_id: str
    original_text: str
    shortened_text: str
    original_words: int
    shortened_words: int
    reduction_pct: float
    accepted_cuts: list[CutRecord] = field(default_factory=list)
    refused_cuts: list[CutRecord] = field(default_factory=list)
    dropped_headings: list[str] = field(default_factory=list)
    usd: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "persona_id": self.persona_id,
            "original_words": self.original_words,
            "shortened_words": self.shortened_words,
            "reduction_pct": self.reduction_pct,
            "shortened_text": self.shortened_text,
            "accepted_cuts": [asdict(c) for c in self.accepted_cuts],
            "refused_cuts": [asdict(c) for c in self.refused_cuts],
            "dropped_headings": list(self.dropped_headings),
            "estimated_cost_usd": round(self.usd, 6),
        }


def _tokens(text: str) -> list[str]:
    return [m.group(0).casefold() for m in _WORD_RE.finditer(text)]


def remove_sentences_from_text(
    source_text: str,
    sentences: list[Sentence],
    cut_indices: set[int],
    sections: list[Section],
) -> tuple[str, list[str]]:
    """Remove selected sentence spans cleanly and drop headings of emptied sections."""
    spans: list[tuple[int, int]] = []
    for idx in sorted(cut_indices):
        lo, hi = sentences[idx].span
        # Consume trailing horizontal spaces so inline removals stay clean.
        while hi < len(source_text) and source_text[hi] in (" ", "\t"):
            hi += 1
        spans.append((lo, hi))

    # Drop headings of sections that have zero remaining sentences (#401 Pilot 2 Finding 2).
    remaining_by_sec: dict[int, int] = {}
    for i, s in enumerate(sentences):
        if i not in cut_indices:
            remaining_by_sec[s.section] = remaining_by_sec.get(s.section, 0) + 1
    dropped_headings: list[str] = []
    for sec in sections:
        if sec.span is None or sec.id == 0:
            continue
        if remaining_by_sec.get(sec.id, 0) == 0:
            h_lo, h_hi = sec.span
            # Expand to full heading line (including leading `# ` markers).
            line_lo = source_text.rfind("\n", 0, h_lo) + 1
            line_hi = source_text.find("\n", h_hi)
            line_hi = len(source_text) if line_hi == -1 else line_hi + 1
            spans.append((line_lo, line_hi))
            if sec.title:
                dropped_headings.append(sec.title)

    # Merge overlapping spans and excise.
    spans.sort()
    merged: list[tuple[int, int]] = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))

    parts: list[str] = []
    pos = 0
    for lo, hi in merged:
        parts.append(source_text[pos:lo])
        pos = hi
    parts.append(source_text[pos:])
    cleaned = "".join(parts)
    # Normalize blank lines left behind by removed standalone sentences/headings.
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    cleaned = cleaned.strip() + ("\n" if source_text.endswith("\n") and cleaned.strip() else "")
    return cleaned, dropped_headings


def _call_structured(
    client: Any,
    model: str,
    system: str,
    payload: dict[str, Any],
    schema_name: str,
    schema: dict[str, Any],
    usage: Usage,
    *,
    reasoning_effort: str = "low",
) -> dict[str, Any]:
    resp = client.responses.create(
        model=model,
        reasoning={"effort": reasoning_effort},
        max_output_tokens=500,
        store=False,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "strict": True,
                "schema": schema,
            }
        },
    )
    u = getattr(resp, "usage", None)
    if u is not None:
        in_tok = int(getattr(u, "input_tokens", 0) or 0)
        cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
        out_tok = int(getattr(u, "output_tokens", 0) or 0)
        usage.add(
            {
                "input_tokens": in_tok,
                "cached_input_tokens": cached,
                "output_tokens": out_tok,
            }
        )
    return json.loads(resp.output_text)


class ShortenVerifier:
    """Comparative whole-passage per-persona cut verifier (k checks, refuse on any NO)."""

    def __init__(
        self,
        config: Config,
        *,
        client: Any = None,
        k: int = 2,
        max_workers: int = 4,
    ) -> None:
        if k < 1:
            raise ValueError("k must be >= 1")
        self.config = config
        self.client = client or make_openai_client(config.llm)
        self.model = str(config.llm["model"])
        self.pricing = config.llm["pricing"]
        self.k = k
        self.max_workers = max_workers

    def verify_cut(
        self,
        source_text: str,
        sentences: list[Sentence],
        sections: list[Section],
        cut_idx: int,
        persona: Persona,
        *,
        lang: str | None = None,
    ) -> CutVerdict:
        language = lang or self.config.lang
        cut_sent = sentences[cut_idx]
        shortened_text, _ = remove_sentences_from_text(source_text, sentences, {cut_idx}, sections)

        usage = Usage(model=self.model, pricing=self.pricing)
        payload = {
            "language": language,
            "reader": {
                "id": persona.id,
                "stereotype": persona.stereotype,
                "goal": persona.goal,
            },
            "original_text": source_text,
            "original_sentences": [{"id": s.id, "text": s.text} for s in sentences],
            "shortened_text": shortened_text,
            "removed_sentence": f"{cut_sent.id}: {cut_sent.text}",
        }

        def _check_once(_i: int) -> dict[str, Any]:
            return _call_structured(
                self.client,
                self.model,
                COMPARATIVE_VERIFY_SYSTEM,
                payload,
                "shorten_comparative_check",
                COMPARATIVE_VERIFY_SCHEMA,
                usage,
            )

        if self.k == 1:
            runs = [_check_once(0)]
        else:
            with ThreadPoolExecutor(max_workers=min(self.max_workers, self.k)) as pool:
                runs = list(pool.map(_check_once, range(self.k)))

        usd_val = float(usage.estimated_cost_usd or 0.0)
        valid_ids = {s.id for s in sentences}
        unsafe_runs = [r for r in runs if not bool(r.get("safe"))]
        if unsafe_runs:
            first = unsafe_runs[0]
            blk_id = str(first.get("blocking_sentence_id") or "").strip()
            if blk_id not in valid_ids:
                blk_id = cut_sent.id
            kind = str(first.get("kind") or "dependency")
            if kind == "none":
                kind = "dependency"
            reason = str(first.get("reason") or "").strip()
            return CutVerdict(
                allowed=False,
                blocked_by=blk_id,
                block_layer="comparative",
                block_kind=kind,
                reason=reason,
                usd=usd_val,
            )

        return CutVerdict(
            allowed=True,
            reason=(
                str(runs[0].get("reason") or "").strip()
                or (
                    f"Удаление {cut_sent.id} безопасно для {persona.id}."
                    if language == "ru"
                    else f"Deleting {cut_sent.id} is safe for {persona.id}."
                )
            ),
            usd=usd_val,
        )


def propose_cuts(
    source_text: str,
    sentences: list[Sentence],
    persona: Persona,
    config: Config,
    *,
    client: Any = None,
) -> tuple[list[str], float]:
    """Ask the LLM to propose candidate sentence IDs to consider cutting for this persona."""
    cli = client or make_openai_client(config.llm)
    usage = Usage(model=str(config.llm["model"]), pricing=config.llm["pricing"])
    payload = {
        "language": config.lang,
        "reader": {
            "id": persona.id,
            "stereotype": persona.stereotype,
            "goal": persona.goal,
        },
        "sentences": [{"id": s.id, "text": s.text} for s in sentences],
    }
    data = _call_structured(
        cli,
        str(config.llm["model"]),
        PROPOSER_SYSTEM,
        payload,
        "shorten_propose_cuts",
        PROPOSER_SCHEMA,
        usage,
    )
    valid_ids = {s.id for s in sentences}
    seen: set[str] = set()
    ordered: list[str] = []
    for sid in data.get("candidates") or []:
        if sid in valid_ids and sid not in seen:
            seen.add(sid)
            ordered.append(sid)
    usd = float(usage.estimated_cost_usd or 0.0)
    return ordered, usd


def shorten_document(
    source: SourceText,
    config: Config,
    *,
    persona_id: str | None = None,
    candidates: list[str] | None = None,
    enumerate_all: bool = False,
    k: int = 2,
    client: Any = None,
) -> list[ShortenResult]:
    """Produce reader-verified shortened versions + cut logs per persona (greedy re-verify)."""
    personas = list(config.require_personas().personas)
    if persona_id is not None:
        personas = [p for p in personas if p.id == persona_id]
        if not personas:
            raise ValueError(f"unknown persona {persona_id!r}")

    cli = client or make_openai_client(config.llm)
    verifier = ShortenVerifier(config, client=cli, k=k)
    _init_sections, init_sentences = split_source(source)
    init_lidx = LineIndex(source.text)
    orig_words = len(_tokens(source.text))
    orig_lines = {s.id: init_lidx.position(s.span[0])[0] for s in init_sentences}
    orig_texts = {s.id: s.text for s in init_sentences}

    results: list[ShortenResult] = []
    for persona in personas:
        total_usd = 0.0
        if candidates is not None:
            cand_texts = [orig_texts[sid] for sid in candidates if sid in orig_texts]
            cand_meta = [
                (sid, orig_lines[sid], orig_texts[sid]) for sid in candidates if sid in orig_texts
            ]
        elif enumerate_all:
            cand_texts = [s.text for s in init_sentences]
            cand_meta = [(s.id, orig_lines[s.id], s.text) for s in init_sentences]
        else:
            proposed, p_usd = propose_cuts(source.text, init_sentences, persona, config, client=cli)
            total_usd += p_usd
            cand_texts = [orig_texts[sid] for sid in proposed]
            cand_meta = [(sid, orig_lines[sid], orig_texts[sid]) for sid in proposed]

        current_text = source.text
        accepted: list[CutRecord] = []
        refused: list[CutRecord] = []
        all_dropped_headings: list[str] = []

        for (orig_sid, orig_line, target_text), _ in zip(cand_meta, cand_texts, strict=True):
            cur_source = make_source(source.path, current_text, source.kind)
            cur_sections, cur_sentences = split_source(cur_source)
            if len(cur_sentences) <= 1:
                break
            match_idx = next(
                (i for i, s in enumerate(cur_sentences) if s.text == target_text), None
            )
            if match_idx is None:
                continue
            verdict = verifier.verify_cut(
                current_text, cur_sentences, cur_sections, match_idx, persona
            )
            total_usd += verdict.usd
            if verdict.allowed:
                current_text, dropped = remove_sentences_from_text(
                    current_text, cur_sentences, {match_idx}, cur_sections
                )
                all_dropped_headings.extend(dropped)
                accepted.append(
                    CutRecord(
                        sentence_id=orig_sid,
                        line=orig_line,
                        text=target_text,
                        accepted=True,
                        reason=verdict.reason,
                    )
                )
            else:
                refused.append(
                    CutRecord(
                        sentence_id=orig_sid,
                        line=orig_line,
                        text=target_text,
                        accepted=False,
                        blocked_by=verdict.blocked_by,
                        block_layer=verdict.block_layer,
                        block_kind=verdict.block_kind,
                        reason=verdict.reason,
                    )
                )

        short_words = len(_tokens(current_text))
        red_pct = round(100.0 * (orig_words - short_words) / orig_words, 1) if orig_words else 0.0
        results.append(
            ShortenResult(
                path=source.path,
                persona_id=persona.id,
                original_text=source.text,
                shortened_text=current_text,
                original_words=orig_words,
                shortened_words=short_words,
                reduction_pct=red_pct,
                accepted_cuts=accepted,
                refused_cuts=refused,
                dropped_headings=all_dropped_headings,
                usd=round(total_usd, 6),
            )
        )
    return results


def format_shorten_text(results: list[ShortenResult]) -> str:
    blocks: list[str] = []
    for r in results:
        lines = [
            f"=== {r.path} [{r.persona_id}] "
            f"({r.original_words} -> {r.shortened_words} words, -{r.reduction_pct}%) ===",
            "",
            r.shortened_text.rstrip("\n"),
            "",
            f"--- Cut log ({len(r.accepted_cuts)} accepted, {len(r.refused_cuts)} refused) ---",
        ]
        for c in r.accepted_cuts:
            lines.append(f"  [ACCEPT] {c.sentence_id} (L{c.line}): {c.reason}")
        for c in r.refused_cuts:
            blk = f"blocked by {c.blocked_by} ({c.block_layer}/{c.block_kind})"
            lines.append(f"  [REFUSE] {c.sentence_id} (L{c.line}) {blk}: {c.reason}")
        if r.dropped_headings:
            lines.append(f"  [HEADINGS DROPPED] {', '.join(r.dropped_headings)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def format_shorten_json(results: list[ShortenResult]) -> str:
    return json.dumps([r.to_dict() for r in results], ensure_ascii=False, indent=2) + "\n"
