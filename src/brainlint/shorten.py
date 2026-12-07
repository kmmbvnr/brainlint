"""Experimental reader-verified shortening (#401).

An LLM (or explicit enumeration) proposes candidate sentence cuts, and a layered
per-persona verifier checks each cut before accepting it:

- Layer 1 (deterministic, no LLM): marks later sentences in the same section (and the
  first two sentences of the following section) that contain an anaphor/demonstrative
  or reuse a content word whose only earlier occurrence was in the removed sentence.
- Layer 2a (comparative dependency check, k >= 2 consensus): asks whether each marked
  later sentence relies on something only the removed sentence provided (referent,
  definition, motivating question, contrast, step, number, or source).
- Layer 2b (caveat & self-value check, k >= 2 consensus): asks whether the removed
  sentence hedges, limits, attributes, or corrects a claim that remains, or carries a
  concrete fact, source, condition, lookup entry, example, or step needed for the
  reader's goal that the remaining text does not state.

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

# General closed-class anaphors, demonstratives, and back-reference cues (EN + RU).
_ANAPHOR_CUES: dict[str, frozenset[str]] = {
    "en": frozenset(
        {
            "it",
            "its",
            "itself",
            "they",
            "them",
            "their",
            "theirs",
            "this",
            "these",
            "those",
            "that",
            "such",
            "above",
            "former",
            "latter",
            "same",
            "thereby",
            "therefore",
            "thus",
            "hence",
            "otherwise",
            "instead",
        }
    ),
    "ru": frozenset(
        {
            "он",
            "она",
            "оно",
            "они",
            "его",
            "её",
            "ее",
            "их",
            "ему",
            "ей",
            "им",
            "ним",
            "ней",
            "ними",
            "этот",
            "эта",
            "это",
            "эти",
            "этого",
            "этой",
            "этих",
            "этим",
            "эту",
            "такой",
            "такая",
            "такое",
            "такие",
            "такого",
            "таких",
            "таким",
            "тот",
            "та",
            "то",
            "те",
            "того",
            "той",
            "тех",
            "выше",
            "указанный",
            "указанная",
            "указанное",
            "указанные",
            "указанного",
            "указанной",
            "указанных",
            "данный",
            "данная",
            "данное",
            "данные",
            "поэтому",
            "иначе",
            "также",
            "напротив",
            "однако",
        }
    ),
}

_STOPWORDS: dict[str, frozenset[str]] = {
    "en": frozenset(
        {
            "with",
            "from",
            "that",
            "this",
            "they",
            "them",
            "their",
            "have",
            "been",
            "were",
            "will",
            "would",
            "could",
            "should",
            "into",
            "onto",
            "over",
            "under",
            "when",
            "where",
            "which",
            "while",
            "what",
            "about",
            "after",
            "before",
            "between",
            "through",
            "during",
            "without",
            "within",
            "because",
            "only",
            "also",
            "more",
            "most",
            "very",
            "just",
            "than",
            "then",
            "each",
            "every",
            "some",
            "other",
            "does",
            "make",
            "made",
        }
    ),
    "ru": frozenset(
        {
            "быть",
            "есть",
            "было",
            "были",
            "будет",
            "если",
            "чтобы",
            "когда",
            "того",
            "этого",
            "этой",
            "этих",
            "через",
            "после",
            "перед",
            "между",
            "более",
            "очень",
            "только",
            "также",
            "может",
            "можно",
            "нужно",
            "надо",
            "всех",
            "этом",
            "свои",
            "свой",
            "своей",
            "своих",
            "который",
            "которая",
            "которое",
            "которые",
            "которого",
            "которой",
            "которых",
            "просто",
            "всегда",
            "почти",
            "потом",
            "затем",
        }
    ),
}

DEPENDENCY_SYSTEM = (
    "You are a strict comparative reading verifier checking whether deleting one sentence "
    "(removed_sentence) breaks a specific later sentence (target_sentence) for the given reader.\n"
    "You can see the original text, the shortened text after removal, removed_sentence, and "
    "target_sentence.\n"
    "Ask ONE narrow question: Does target_sentence rely on something that ONLY removed_sentence "
    "provided — a referent, a definition, the motivating question it answers, a contrast, a "
    "prerequisite step, or a concrete number/source it uses?\n"
    "Return relies=true ONLY when removing removed_sentence leaves target_sentence broken, "
    "dangling, ambiguous, or missing a prerequisite link for this reader. "
    "Write a concise one-sentence reason in the document language."
)

DEPENDENCY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["relies", "what", "reason"],
    "properties": {
        "relies": {"type": "boolean"},
        "what": {
            "type": "string",
            "enum": [
                "referent",
                "definition",
                "question",
                "contrast",
                "step",
                "number_or_source",
                "none",
            ],
        },
        "reason": {"type": "string"},
    },
}

CAVEAT_VALUE_SYSTEM = (
    "You are a strict comparative reading verifier checking whether deleting one sentence "
    "(removed_sentence) loses essential meaning even if no single later sentence explicitly "
    "points back to it.\n"
    "You can see the original text, the shortened text after removal, removed_sentence, and "
    "the target reader's profile and goal.\n"
    "Return blocks=true if EITHER:\n"
    "1. (caveat) removed_sentence hedges, limits, attributes, qualifies, or corrects a claim "
    "that still remains in the shortened text (removing it would make the remaining claim "
    "overstated, unattributed, or misleading); OR\n"
    "2. (needed_fact) removed_sentence carries a concrete fact, value, source/citation, "
    "condition, lookup entry, example, or actionable step that this reader needs for their "
    "goal and that the remaining text does NOT state.\n"
    "Return blocks=false (kind='none') if removed_sentence is empty filler, pure throat-clearing, "
    "redundant paraphrase already covered by the remaining text, or an optional aside this reader "
    "can lose without missing a needed fact or qualification.\n"
    "Write a concise one-sentence reason in the document language."
)

CAVEAT_VALUE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["blocks", "kind", "reason"],
    "properties": {
        "blocks": {"type": "boolean"},
        "kind": {"type": "string", "enum": ["caveat", "needed_fact", "none"]},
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
    marked_sentences: list[str] = field(default_factory=list)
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


def _content_stems(text: str, lang: str) -> set[str]:
    stops = _STOPWORDS.get(lang, _STOPWORDS["en"])
    cues = _ANAPHOR_CUES.get(lang, _ANAPHOR_CUES["en"])
    out: set[str] = set()
    for tok in _tokens(text):
        if len(tok) < 4 or tok in stops or tok in cues or tok.isdigit():
            continue
        # 5-char prefix handles basic EN/RU inflectional morphology without passage wordlists.
        out.add(tok[:5] if len(tok) >= 6 else tok)
    return out


def mark_dependent_candidates(
    sentences: list[Sentence], cut_idx: int, lang: str
) -> list[tuple[Sentence, list[str]]]:
    """Layer 1 deterministic pre-filter: mark later sentences with anaphor or lexical-chain link."""
    cut_sent = sentences[cut_idx]
    cues = _ANAPHOR_CUES.get(lang, _ANAPHOR_CUES["en"])
    earlier_stems: set[str] = set()
    for s in sentences[:cut_idx]:
        earlier_stems.update(_content_stems(s.text, lang))
    unique_cut_stems = _content_stems(cut_sent.text, lang) - earlier_stems

    # Check all remaining sentences in the same section + up to 2 sentences in the next section.
    scope: list[Sentence] = []
    next_sec_count = 0
    for s in sentences[cut_idx + 1 :]:
        if s.section == cut_sent.section:
            scope.append(s)
        elif s.section == cut_sent.section + 1 and next_sec_count < 2:
            scope.append(s)
            next_sec_count += 1
        elif s.section > cut_sent.section + 1:
            break

    marked: list[tuple[Sentence, list[str]]] = []
    for target in scope:
        tags: list[str] = []
        toks = set(_tokens(target.text))
        if toks & cues:
            tags.append("anaphor")
        if unique_cut_stems and (_content_stems(target.text, lang) & unique_cut_stems):
            tags.append("lexical_chain")
        if tags:
            marked.append((target, tags))
    return marked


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
    """Layered per-persona cut verifier (Layer 1 pre-filter + Layer 2a/2b k-consensus)."""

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
        marked = mark_dependent_candidates(sentences, cut_idx, language)
        marked_ids = [s.id for s, _ in marked]
        usage = Usage(model=self.model, pricing=self.pricing)

        reader_ctx = {
            "id": persona.id,
            "stereotype": persona.stereotype,
            "goal": persona.goal,
        }

        # Layer 2a: comparative dependency check on every Layer-1-marked later sentence (k runs).
        for target_sent, _tags in marked:
            payload = {
                "language": language,
                "reader": reader_ctx,
                "original_text": source_text,
                "shortened_text": shortened_text,
                "removed_sentence": f"{cut_sent.id}: {cut_sent.text}",
                "target_sentence": f"{target_sent.id}: {target_sent.text}",
            }

            def _dep_once(_i: int, p: dict[str, Any] = payload) -> dict[str, Any]:
                return _call_structured(
                    self.client,
                    self.model,
                    DEPENDENCY_SYSTEM,
                    p,
                    "shorten_dependency_check",
                    DEPENDENCY_SCHEMA,
                    usage,
                )

            if self.k == 1:
                runs = [_dep_once(0)]
            else:
                with ThreadPoolExecutor(max_workers=min(self.max_workers, self.k)) as pool:
                    runs = list(pool.map(_dep_once, range(self.k)))
            if all(bool(r.get("relies")) for r in runs):
                what = str(runs[0].get("what") or "dependency")
                reason = str(runs[0].get("reason") or "").strip()
                return CutVerdict(
                    allowed=False,
                    blocked_by=target_sent.id,
                    block_layer="layer2a_dependency",
                    block_kind=what,
                    reason=reason,
                    marked_sentences=marked_ids,
                    usd=float(usage.estimated_cost_usd or 0.0),
                )

        # Layer 2b: caveat / qualification / goal-needed-fact check on removed_sentence (k runs).
        caveat_payload = {
            "language": language,
            "reader": reader_ctx,
            "original_text": source_text,
            "shortened_text": shortened_text,
            "removed_sentence": f"{cut_sent.id}: {cut_sent.text}",
        }

        def _cav_once(_i: int) -> dict[str, Any]:
            return _call_structured(
                self.client,
                self.model,
                CAVEAT_VALUE_SYSTEM,
                caveat_payload,
                "shorten_caveat_value_check",
                CAVEAT_VALUE_SCHEMA,
                usage,
            )

        if self.k == 1:
            c_runs = [_cav_once(0)]
        else:
            with ThreadPoolExecutor(max_workers=min(self.max_workers, self.k)) as pool:
                c_runs = list(pool.map(_cav_once, range(self.k)))

        usd_val = float(usage.estimated_cost_usd or 0.0)
        if all(bool(r.get("blocks")) for r in c_runs):
            kind = str(c_runs[0].get("kind") or "caveat")
            reason = str(c_runs[0].get("reason") or "").strip()
            return CutVerdict(
                allowed=False,
                blocked_by=cut_sent.id,
                block_layer="layer2b_caveat_or_value",
                block_kind=kind,
                reason=reason,
                marked_sentences=marked_ids,
                usd=usd_val,
            )

        return CutVerdict(
            allowed=True,
            reason=(
                f"Ни одно последующее предложение не зависит от {cut_sent.id}, и удаление "
                f"не теряет оговорок или нужных фактов для {persona.id}."
                if language == "ru"
                else f"No later sentence relies on {cut_sent.id}, and removing it drops no "
                f"caveats or needed facts for {persona.id}."
            ),
            marked_sentences=marked_ids,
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
