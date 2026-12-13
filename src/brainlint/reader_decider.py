"""Iterative per-reader Decisions API + gpt-6-luna decision layer (D28).

Replaces the deterministic code decider as Brainlint's default decision engine while
retaining ``decider: code`` as a selectable fallback. Strictly prefix-blind during
reading (Stages 1 & 2) with bounded cataphora lookahead (Stage 3).
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from typing import TYPE_CHECKING, Any

from brainlint.backends import BackendError, ExtractionContext
from brainlint.canonical import match_key
from brainlint.goals import MODEL as DECISIONS_MODEL
from brainlint.goals import DecisionsBackend
from brainlint.llm import ResponseCache, Usage, cache_dir, offline
from brainlint.models import (
    Decision,
    Extraction,
    Persona,
    ReaderState,
    Sentence,
    Signal,
)
from brainlint.rules.decider import PRIORITY

if TYPE_CHECKING:
    from brainlint.config import Config

DECISION_PROMPT_VERSION = "decide-v7"
LANGUAGE_NAMES = {"en": "English", "ru": "Russian"}
MAX_PREFIX_CHARS = 12000
STAGE3_PREFIX_CHARS = 6000
MISCONCEPTION_SCREEN_THRESHOLD = 0.45
LOD002_SCREEN_THRESHOLD = 0.50
MAX_WORKERS = 4

RULE_DESCRIPTIONS = {
    "MIS001": (
        "the sentence contradicts or clashes with an active reader misconception "
        "without explicitly addressing or correcting it"
    ),
    "REF001": "a back-reference points to something never introduced for this reader",
    "LOD003": (
        "an unfamiliar technical term, symbol, or concept is used as known "
        "without being defined or explained"
    ),
    "LOD002": (
        "a conclusion, causal link, or instruction skips a prerequisite or connecting step "
        "this reader cannot supply"
    ),
    "QUD001": (
        "a detailed mechanism is introduced before the reader knows what problem or question "
        "it serves"
    ),
    "MEM001": "an earlier taught concept is recalled after a long gap without enough reminder",
    "LOD001": (
        "too many unfamiliar concepts are packed into one sentence for this reader's load ceiling"
    ),
    "RED001": "pure filler or repetition that adds no new information for this reader",
    "RED002": "material off the reader's stated goal",
}

STAGE1_PREDICATES = {
    "MIS001": (
        "Does current_sentence (or code_before right before it) contradict or clash with any "
        "item in active_misconceptions without explicitly naming, refuting, or correcting that "
        "misconception?"
    ),
    "REF001": (
        "Does current_sentence contain a back-reference to an entity, step, or claim that "
        "was never introduced in earlier_prefix?"
    ),
    "LOD003": (
        "Does current_sentence rely on a technical term, symbol, or domain concept that this "
        "reader has not mastered (respecting explicit_unknown, explicit_heard_of_only which means "
        "only heard the name and still cannot define or apply it, and explicit_known, and "
        "excluding terms already explained in earlier_prefix or taught_so_far) without defining "
        "it inline?"
    ),
    "LOD002": (
        "Does current_sentence make a causal claim, conclusion, or instruction that skips a "
        "necessary connecting premise, mechanism, or disambiguation that this reader cannot "
        "supply from earlier_prefix or their background?"
    ),
    "QUD001": (
        "Does current_sentence jump into a mechanism before the reader knows why it matters "
        "or what question it answers?"
    ),
    "MEM001": (
        "Does current_sentence rely on a concept taught much earlier without sufficient "
        "reminder for this reader?"
    ),
    "LOD001": (
        "Does current_sentence introduce or combine too many unfamiliar concepts at once "
        "for this reader's load_ceiling?"
    ),
    "RED001": (
        "Is current_sentence empty filler or pure repetition that adds nothing new for this reader?"
    ),
    "RED002": "Does current_sentence serve no practical purpose for this reader's stated goal?",
}

STAGE1_STUMBLE = (
    "Would this specific reader genuinely stumble, misunderstand, or be unable to follow "
    "current_sentence without an author edit right here (ignoring minor stylistic preferences)?"
)

STAGE2_SYSTEM = (
    "You simulate one specific reader reading a text strictly in order, sentence by sentence.\n"
    "You can see ONLY the reader's profile, explicit knowledge overrides, active misconceptions,\n"
    "taught concepts so far, earlier sentences, and the current sentence. "
    "You cannot see later sentences.\n\n"
    "Rules:\n"
    "- Respect explicit_known: concepts listed there are ALREADY KNOWN by this reader "
    "— never flag them as undefined or missing.\n"
    "- Respect explicit_unknown and explicit_heard_of_only: explicit_unknown means unknown "
    "(level 0) and explicit_heard_of_only means the reader has only heard the name (level 1). "
    "Both override the reader's stereotype: flag LOD003 when an unfamiliar or heard-of-only "
    "technical term is essential to follow the step and is not explained.\n"
    "- Respect active_misconceptions: active_misconceptions ALWAYS hold for this reader "
    "regardless of their stereotype. If current_sentence OR code_before right before it "
    "conflicts with an active misconception without explicitly naming and correcting it, "
    "flag MIS001 (MIS001 takes priority over LOD003 and LOD002 when both apply).\n"
    "- Respect what earlier sentences or the current sentence itself already explain — either "
    "through an explicit definition or by stating what the term is, what it does, or how it works "
    "concretely enough for this reader to follow the step toward their goal. Do NOT treat a bare "
    "mention inside an instruction or warning as an explanation: when a term is used bare without "
    "stating what it is or how it works and this reader has explicit_unknown or "
    "explicit_heard_of_only (or needs to understand the term to carry out the step), still flag "
    "LOD003.\n"
    '- Return rule="none" unless this specific reader faces a concrete issue covered by '
    "enabled_rules (a comprehension barrier, dangling back-reference, or—when enabled—material "
    "clearly off their stated goal or pure empty filler). Do not invent stylistic nitpicks or "
    "ask for detail an expert already knows.\n"
    "- When returning a finding, quote MUST be an exact verbatim substring of "
    "current_sentence (or code_before if referencing code).\n"
    "- For LOD003, the edit MUST directly explain or gloss the exact quoted term itself "
    "(in plain words for this reader, without introducing new undefined jargon) where it stands "
    "or immediately before it, keeping the term when the reader needs it to follow the step. "
    "Never route around the quoted term by explaining only a neighboring symbol or formula. "
    "Recommend removing or replacing the term ONLY when the reader does not need the term "
    "itself to follow the step, and state why it can be replaced.\n"
    "- Write reason and smallest concrete author edit in the document language."
)

STAGE3_PREDICATES = {
    "genuine_blocker": (
        "Given this specific reader's stereotype, goal, explicit_known, explicit_heard_of_only "
        "(only heard the name — still needs explanation), explicit_unknown, and "
        "active_misconceptions (which override generic stereotype assumptions), is "
        "candidate_finding a genuine comprehension barrier where the reader would be confused, "
        "misled, or blocked — rather than a minor stylistic nitpick, an unnecessary request "
        "for extra background, or something already clear to this reader?"
    ),
    "not_already_covered": (
        "Is the flagged term or missing connecting premise genuinely absent from "
        "earlier_context, current_sentence itself, and what this reader already knows "
        "(respecting explicit_known, while treating explicit_unknown and explicit_heard_of_only "
        "as NOT yet mastered)?"
    ),
    "not_resolved_immediately": (
        "Even after reading immediate_next_sentences (the next 1–2 sentences right after "
        "current_sentence, plus any following code block), does the flagged problem remain "
        "unresolved (i.e. NOT immediately defined, bridged, or clarified right after)?"
    ),
    "edit_logically_sound": (
        "For this LOD002 missing-bridge finding, is the proposed reason and edit logically "
        "sound and accurate — i.e., does it identify a real missing connecting premise rather "
        "than asking the author to justify a factually wrong claim or supplying a non-sequitur?"
    ),
    "edit_resolves_term": (
        "For this LOD003 undefined-term finding, does the proposed edit directly resolve the "
        "stated reason by defining or glossing the exact quoted term itself in plain words "
        "(keeping it when needed), or—if the term is unnecessary for this reader—clearly "
        "replacing it with a plain alternative and stating why, rather than routing around it "
        "to explain a different nearby term or symbol?"
    ),
    "edit_consistent_with_text": (
        "For this LOD003 undefined-term finding, is the proposed edit factually consistent "
        "with earlier_context and current_sentence — i.e., it does NOT contradict, reverse, "
        "or distort any fact, scope, or limitation stated in the text?"
    ),
}

STAGE3_MISCONCEPTION_PREDICATES = {
    "genuine_blocker": STAGE3_PREDICATES["genuine_blocker"],
    "not_already_addressed": (
        "Given that this reader explicitly holds active_misconceptions, does earlier_context "
        "and current_sentence leave the conflicted misconception UNADDRESSED — i.e., the text "
        "or code contradicts or surprises the reader WITHOUT explicitly naming, explaining, or "
        "correcting why that belief is wrong?"
    ),
    "not_resolved_immediately": STAGE3_PREDICATES["not_resolved_immediately"],
}

STAGE3_RED001_PREDICATES = {
    "adds_no_information": (
        "Does current_sentence state no fact, value, identifier, source, condition, step, or "
        "example that this reader cannot already get from earlier_context or the current section?"
    ),
    "deletion_loses_nothing": (
        "If current_sentence were removed, would this reader lose nothing they need, including "
        "what later sentences in section_after_sentence refer back to?"
    ),
}

STAGE3_RED002_PREDICATES = {
    "off_goal": (
        "Given this specific reader's stereotype and stated goal, is current_sentence clearly "
        "irrelevant or off-goal material that distracts from their task — rather than useful "
        "context, setup, or a brief helpful aside?"
    ),
}

QUD_PREDICATES = {
    "question_needs_answer": (
        "Given this specific reader's stereotype, goal, and explicit knowledge, is this a "
        "substantive open question that this reader genuinely needs answered in this section "
        "(rather than a rhetorical question, a question this reader already knows the answer to, "
        "or a topic explicitly deferred to a later section)?"
    ),
    "unanswered_in_section": (
        "Reading section_after_question (all remaining sentences and code blocks in this section "
        "after the question), is this question genuinely left unanswered by the end of the section?"
    ),
}

QUD_NEED_THRESHOLD = 0.55
QUD_UNANSWERED_THRESHOLD = 0.65


def _stage2_schema(
    enabled_rules: list[str], misconception_ids: list[str] | None = None
) -> dict[str, Any]:
    mis_item: dict[str, Any] = {"type": "string"}
    if misconception_ids:
        mis_item["enum"] = sorted(misconception_ids)
    return {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "rule",
            "quote",
            "reason",
            "edit",
            "taught_terms",
            "addressed_misconceptions",
        ],
        "properties": {
            "rule": {"type": "string", "enum": ["none", *enabled_rules]},
            "quote": {"type": "string"},
            "reason": {"type": "string"},
            "edit": {"type": "string"},
            "taught_terms": {"type": "array", "items": {"type": "string"}},
            "addressed_misconceptions": {"type": "array", "items": mis_item},
        },
    }


def _format_prefix(sentences: tuple[Sentence, ...] | list[Sentence], max_chars: int) -> list[str]:
    lines = [f"{s.id}: {s.text}" for s in sentences]
    total = sum(len(line) + 1 for line in lines)
    if total <= max_chars:
        return lines
    kept: list[str] = []
    used = 0
    for line in reversed(lines):
        if used + len(line) + 1 > max_chars:
            break
        kept.append(line)
        used += len(line) + 1
    kept.reverse()
    return kept


def _concept_names(cid: str, vocabulary: dict[str, Any]) -> tuple[str, list[str]]:
    concept = vocabulary.get(cid)
    if concept is None:
        return cid, [cid]
    label = concept.label or cid
    aliases = list(concept.aliases)
    display = f"{label} ({', '.join(aliases)})" if aliases else label
    return display, [cid, label, *aliases]


def _overlay_partitions(
    persona: Persona, vocabulary: dict[str, Any]
) -> tuple[list[str], list[str], list[str], set[str], list[tuple[str, list[str]]]]:
    known: list[str] = []
    familiar: list[str] = []
    unknown: list[str] = []
    known_keys: set[str] = set()
    unknown_terms: list[tuple[str, list[str]]] = []
    for cid, level in sorted(persona.overlay.items()):
        display, names = _concept_names(cid, vocabulary)
        if level >= 2:
            known.append(display)
            for name in names:
                key = match_key(name)
                if key:
                    known_keys.add(key)
        elif level == 1:
            familiar.append(display)
        else:
            unknown.append(display)
            unknown_terms.append((cid, [n for n in names if n]))
    return known, familiar, unknown, known_keys, unknown_terms


def _quote_is_explicit_known(quote: str, known_keys: set[str]) -> bool:
    qk = match_key(quote)
    if not qk:
        return False
    if qk in known_keys:
        return True
    return any(len(k) >= 4 and (qk == k or f" {k} " in f" {qk} ") for k in known_keys)


def _sentence_mentions_unknown(
    sentence: Sentence,
    unknown_terms: list[tuple[str, list[str]]],
    taught_terms: list[str],
) -> bool:
    haystack = f" {match_key(sentence.text)} "
    taught_keys = {match_key(t) for t in taught_terms if match_key(t)}
    for _cid, names in unknown_terms:
        for name in names:
            key = match_key(name)
            if not key or key in taught_keys:
                continue
            if f" {key} " in haystack:
                return True
            if re.search(rf"\b{re.escape(name)}\b", sentence.text, re.IGNORECASE):
                return True
    return False


def _code_before_map(
    steps: list[Any], code_blocks: tuple[tuple[int, int], ...], text: str
) -> dict[str, list[str]]:
    before: dict[str, list[str]] = {}
    if not code_blocks or not steps:
        return before
    prev_end = 0
    for step in steps:
        sent = step.sentence
        blocks = [text[a:b] for a, b in code_blocks if a >= prev_end and b <= sent.span[0]]
        if blocks:
            before[sent.id] = blocks
        prev_end = sent.span[1]
    return before


def _code_after_map(
    steps: list[Any], code_blocks: tuple[tuple[int, int], ...], text: str
) -> dict[str, list[str]]:
    after: dict[str, list[str]] = {}
    if not code_blocks or not steps:
        return after
    starts = [b[0] for b in code_blocks]
    for i, step in enumerate(steps):
        sent = step.sentence
        next_start = steps[i + 1].sentence.span[0] if i + 1 < len(steps) else len(text) + 1
        lo = bisect_left(starts, sent.span[1])
        hi = bisect_left(starts, next_start)
        if lo < hi:
            after[sent.id] = [text[b[0] : b[1]] for b in code_blocks[lo:hi]]
    return after


class LunaDecider:
    """Three-stage iterative decider: Decisions screen -> Luna judge -> Decisions gate."""

    def __init__(
        self,
        config: Config,
        *,
        client: Any = None,
        goal: DecisionsBackend | None = None,
        recordings: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        self.config = config
        self.client = client
        self.goal = goal or DecisionsBackend(
            config.llm["pricing"],
            client=client,
            vote_k=int(config.llm.get("decisions_vote_k", 1)),
        )
        self.recordings = recordings
        self.cache = ResponseCache(cache_dir() / "reader_decisions")
        self.model = str(config.llm["model"])
        self.reasoning_effort = config.llm.get("decision_reasoning_effort", "low")
        self.stage2_vote_k = max(1, int(config.llm.get("stage2_vote_k", 1)))
        self.store = bool(config.llm.get("store", False))
        self.screen_threshold = float(config.llm.get("decision_screen_threshold", 0.70))
        self.gate_blocker = float(config.llm.get("decision_gate_blocker", 0.30))
        self.gate_covered = float(config.llm.get("decision_gate_covered", 0.50))
        self.gate_resolved = float(config.llm.get("decision_gate_resolved", 0.50))
        self.gate_sound = float(config.llm.get("decision_gate_sound", 0.50))
        self.usage = Usage(model=self.model, pricing=config.llm["pricing"])
        self.responses: dict[str, dict[str, Any]] = {}
        self.replayed = 0
        self.abstentions = 0
        self._lock = threading.Lock()

        self.vocabulary = config.require_personas().concepts
        ordered_rules = (*PRIORITY, "RED002")
        self.enabled_rules = tuple(
            r for r in ordered_rules if r in config.rules and config.rule(r).enabled
        )

        # Per-document reading state (reset on first sentence or fresh instance)
        self._context: ExtractionContext | None = None
        self._seen_sentences: list[Sentence] = []
        self._taught: dict[str, list[str]] = {}
        self._taught_records: dict[str, list[dict[str, Any]]] = {}
        self._misconceptions: dict[str, dict[str, str]] = {}
        self._addressed_records: dict[str, list[dict[str, Any]]] = {}
        self._stumbles: dict[str, list[dict[str, str]]] = {}
        self._open_questions_final: dict[str, list[dict[str, Any]]] = {}
        self._reported_lod003: dict[str, set[str]] = {}
        self._last_section: dict[str, int | None] = {}

    def prepare_step(self, sentence: Sentence, context: ExtractionContext) -> None:
        self._context = context

    def _active_misconceptions(self, persona: Persona) -> dict[str, str]:
        if persona.id not in self._misconceptions:
            self._misconceptions[persona.id] = {m.id: m.text for m in persona.misconceptions}
        return self._misconceptions[persona.id]

    def _record_usage(self, response: Any) -> None:
        u = getattr(response, "usage", None)
        if u is None:
            return
        details = getattr(u, "input_tokens_details", None)
        entry = {
            "input_tokens": int(getattr(u, "input_tokens", 0) or 0),
            "cached_input_tokens": int(getattr(details, "cached_tokens", 0) or 0),
            "output_tokens": int(getattr(u, "output_tokens", 0) or 0),
        }
        with self._lock:
            self.usage.add(entry)

    def _call_stage2(
        self,
        payload: dict[str, Any],
        active_rules: list[str],
        lang: str,
        misconception_ids: list[str],
    ) -> dict[str, Any] | None:
        schema = _stage2_schema(active_rules, misconception_ids)
        lang_name = LANGUAGE_NAMES.get(lang, lang)
        system_prompt = (
            f"{STAGE2_SYSTEM}\n"
            f"IMPORTANT: Write `reason` and `edit` strictly in {lang_name}. "
            "Never switch to another language."
        )
        user_content = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        cache_payload = {
            "prompt_version": DECISION_PROMPT_VERSION,
            "model": self.model,
            "reasoning_effort": self.reasoning_effort,
            "system": system_prompt,
            "schema": schema,
            "user": user_content,
        }
        key = hashlib.sha256(
            json.dumps(cache_payload, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()
        cache_key = key if self.stage2_vote_k == 1 else f"{key}:v{self.stage2_vote_k}"

        if self.recordings is not None:
            if key not in self.recordings:
                raise BackendError(
                    "no recorded reader decision for this step (re-record with --record)"
                )
            data = self.recordings[key]
            with self._lock:
                self.replayed += 1
                self.responses[key] = data
            return data

        cached = self.cache.get(cache_key)
        if cached is not None:
            with self._lock:
                self.usage.cache_hits += 1
                self.responses[key] = cached
            return cached

        if offline() or self.client is None:
            raise BackendError(
                "no cached reader decision for this step while BRAINLINT_OFFLINE=1 is set "
                "(use --backend replay --fixtures ... or run online once to populate the cache)"
            )

        params: dict[str, Any] = {
            "model": self.model,
            "store": self.store,
            "max_output_tokens": 1000,
            "input": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "iterative_reader_step",
                    "strict": True,
                    "schema": schema,
                }
            },
        }
        if self.reasoning_effort is not None:
            params["reasoning"] = {"effort": self.reasoning_effort}

        def _call_once(_idx: int = 0) -> dict[str, Any] | None:
            # Retry once on malformed JSON or refusal; abstain cleanly rather than aborting.
            for _attempt in range(2):
                try:
                    response = self.client.responses.create(**params)
                except Exception as exc:
                    raise BackendError(
                        f"OpenAI reader decision request failed: {type(exc).__name__}"
                    ) from exc
                self._record_usage(response)
                raw_text = getattr(response, "output_text", None) or ""
                try:
                    parsed = json.loads(raw_text)
                except ValueError:
                    continue
                if isinstance(parsed, dict) and "rule" in parsed:
                    return parsed
            return None

        if self.stage2_vote_k == 1:
            data = _call_once(0)
        else:
            with ThreadPoolExecutor(max_workers=self.stage2_vote_k) as pool:
                votes = [
                    r for r in pool.map(_call_once, range(self.stage2_vote_k)) if r is not None
                ]
            if not votes:
                data = None
            else:
                rule_counts: dict[str, int] = {}
                for v in votes:
                    r = str(v.get("rule", "none"))
                    rule_counts[r] = rule_counts.get(r, 0) + 1
                winner, top_count = max(rule_counts.items(), key=lambda kv: kv[1])
                if top_count > len(votes) / 2:
                    data = next(v for v in votes if str(v.get("rule", "none")) == winner)
                else:
                    # Ties resolve to "none" (#423 Arm B), keeping majority state updates.
                    taught_counts: dict[str, int] = {}
                    addr_counts: dict[str, int] = {}
                    for v in votes:
                        for c in set(v.get("taught_terms") or []):
                            taught_counts[c] = taught_counts.get(c, 0) + 1
                        for m in set(v.get("addressed_misconceptions") or []):
                            addr_counts[m] = addr_counts.get(m, 0) + 1
                    half = len(votes) / 2
                    data = {
                        "rule": "none",
                        "quote": "",
                        "reason": "",
                        "edit": "",
                        "taught_terms": [c for c, n in taught_counts.items() if n > half],
                        "addressed_misconceptions": [m for m, n in addr_counts.items() if n > half],
                    }

        if data is None:
            with self._lock:
                self.abstentions += 1
            return None

        self.cache.put(cache_key, data)
        with self._lock:
            self.responses[key] = data
        return data

    def decide_batch(
        self,
        sentence: Sentence,
        extraction: Extraction,
        personas: tuple[Persona, ...] | list[Persona],
        states: dict[str, ReaderState],
    ) -> dict[str, Decision]:
        """Evaluate all personas for one sentence concurrently in deterministic order."""
        if len(personas) <= 1:
            return {p.id: self.decide(sentence, extraction, p, states[p.id]) for p in personas}
        # Pre-initialize per-persona buckets before spawning worker threads.
        for p in personas:
            self._taught.setdefault(p.id, [])
            self._stumbles.setdefault(p.id, [])
            self._reported_lod003.setdefault(p.id, set())
            self._active_misconceptions(p)
        workers = min(MAX_WORKERS, len(personas))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [
                (p.id, pool.submit(self.decide, sentence, extraction, p, states[p.id]))
                for p in personas
            ]
            return {pid: fut.result() for pid, fut in futures}

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        if self._last_section.get(persona.id) != sentence.section:
            self._reported_lod003[persona.id] = set()
            self._last_section[persona.id] = sentence.section

        taught = self._taught.setdefault(persona.id, [])
        taught_records = self._taught_records.setdefault(persona.id, [])
        addressed_records = self._addressed_records.setdefault(persona.id, [])
        stumbles = self._stumbles.setdefault(persona.id, [])

        known, familiar, unknown, known_keys, unknown_terms = _overlay_partitions(
            persona, self.vocabulary
        )
        misconceptions = self._active_misconceptions(persona)
        active_rules = [r for r in self.enabled_rules if r != "MIS001" or bool(misconceptions)]
        if not active_rules:
            return Decision()

        # Prefix-only context: NEVER includes future sentences.
        if self._context is not None:
            earlier_sentences = self._context.read_so_far
            heading = self._context.heading or ""
            code_before = list(self._context.code)
            lang = self._context.language
            table_row = self._context.table_row if "|" in self._context.table_row else ""
        else:
            earlier_sentences = tuple(s for s in self._seen_sentences if s.id != sentence.id)
            heading = ""
            code_before = []
            lang = self.config.lang
            table_row = ""
            with self._lock:
                if not self._seen_sentences or self._seen_sentences[-1].id != sentence.id:
                    self._seen_sentences.append(sentence)

        earlier_prefix = _format_prefix(earlier_sentences, MAX_PREFIX_CHARS)
        reader_ctx = {
            "stereotype": persona.stereotype,
            "goal": persona.goal,
            "explicit_known": known,
            "explicit_heard_of_only": familiar,
            "explicit_unknown": unknown,
            "active_misconceptions": [
                {"id": mid, "belief": text} for mid, text in misconceptions.items()
            ],
        }

        # ---- Stage 1: Cheap zero-output-token Decisions API screen ----
        s1_input = {
            "language": lang,
            "reader": reader_ctx,
            "section_heading": heading,
            "taught_so_far": taught[-40:],
            "recent_stumbles": stumbles[-8:],
            "earlier_prefix": earlier_prefix,
            "code_before": code_before,
            "current_sentence": sentence.text,
        }
        if table_row:
            s1_input["table_row"] = table_row
        questions = [
            {"type": "predicate", "name": r, "instructions": STAGE1_PREDICATES[r]}
            for r in active_rules
            if r in STAGE1_PREDICATES
        ]
        questions.append({"type": "predicate", "name": "stumble", "instructions": STAGE1_STUMBLE})
        s1_body = {
            "model": DECISIONS_MODEL,
            "input": json.dumps(s1_input, ensure_ascii=False, sort_keys=True),
            "questions": questions,
        }
        names = [q["name"] for q in questions]
        s1_probs = self.goal.answers(
            s1_body, names, f"stage1 screen for {sentence.id}, {persona.id}"
        )

        rule_max = max(
            (p for k, p in s1_probs.items() if k != "stumble" and p is not None),
            default=0.0,
        )
        stumble_p = s1_probs.get("stumble") or 0.0
        mis_p = s1_probs.get("MIS001") or 0.0
        lod2_p = s1_probs.get("LOD002") or 0.0
        explicit_unknown_hit = (
            "LOD003" in active_rules
            and bool(unknown_terms)
            and _sentence_mentions_unknown(sentence, unknown_terms, taught)
        )
        triggered = (
            rule_max >= self.screen_threshold
            or stumble_p >= self.screen_threshold
            or ("MIS001" in active_rules and mis_p >= MISCONCEPTION_SCREEN_THRESHOLD)
            or ("LOD002" in active_rules and lod2_p >= LOD002_SCREEN_THRESHOLD)
            or explicit_unknown_hit
        )
        if not triggered:
            return Decision()

        # ---- Stage 2: Prefix-blind Luna diagnosis & minimal edit ----
        s2_rules = {r: RULE_DESCRIPTIONS[r] for r in active_rules if r in RULE_DESCRIPTIONS}
        s2_payload = {
            "language": lang,
            "reader": reader_ctx,
            "section_heading": heading,
            "taught_so_far": taught[-40:],
            "recent_stumbles": stumbles[-8:],
            "already_flagged_terms": sorted(self._reported_lod003[persona.id]),
            "earlier_prefix": earlier_prefix,
            "code_before": code_before,
            "current_sentence": sentence.text,
            "enabled_rules": s2_rules,
            "screen_probabilities": s1_probs,
        }
        if table_row:
            s2_payload["table_row"] = table_row
        data = self._call_stage2(s2_payload, list(s2_rules.keys()), lang, list(misconceptions))
        if data is None:
            return Decision()

        for mid in data.get("addressed_misconceptions", []):
            if mid in misconceptions:
                belief_text = misconceptions.pop(mid)
                addressed_records.append(
                    {
                        "id": mid,
                        "text": belief_text,
                        "sentence": sentence.id,
                        "source": sentence.text,
                        "span": sentence.span,
                    }
                )

        rule = data.get("rule", "none")
        quote = (data.get("quote") or "").strip()
        reason = (data.get("reason") or "").strip()
        edit = (data.get("edit") or "").strip()

        def _learn_terms() -> None:
            for term in data.get("taught_terms", []):
                t = term.strip()
                if t and t.casefold() in sentence.text.casefold() and t not in taught:
                    taught.append(t)
                    taught_records.append(
                        {
                            "term": t,
                            "sentence": sentence.id,
                            "source": sentence.text,
                            "span": sentence.span,
                        }
                    )

        if rule == "none" or rule not in s2_rules or not quote or not reason:
            _learn_terms()
            return Decision()

        # Guard 1: Verbatim anchor in current sentence or immediately preceding code block
        in_text = quote in sentence.text
        in_code = any(quote in block for block in code_before)
        if not (in_text or in_code):
            _learn_terms()
            return Decision()

        # Guard 2: Explicit overlay >= 2 cannot trigger LOD003
        if rule == "LOD003" and _quote_is_explicit_known(quote, known_keys):
            _learn_terms()
            return Decision()

        # Guard 3: Deduplicate repeated LOD003 terms within the same section
        qk = match_key(quote)
        if rule == "LOD003" and qk and qk in self._reported_lod003[persona.id]:
            return Decision()

        # Failure-aware state (#310): a broken step does not teach its terms; record stumble.
        stumbles.append({"sentence": sentence.id, "rule": rule, "quote": quote})
        signal = Signal(rule_id=rule, quote=quote, detail=reason, note=edit)
        return Decision(signals=[signal], candidates=[signal])

    def finalize(
        self,
        steps: list[Any],
        config: Config,
        *,
        code_blocks: tuple[tuple[int, int], ...] = (),
        text: str = "",
    ) -> None:
        """Stage 3: Calibrated Decisions API precision + bounded cataphora lookahead gate."""
        personas_by_id = {p.id: p for p in config.require_personas().personas}
        lookahead = config.windows.late_resolution_sentences
        code_before_by_sid = _code_before_map(steps, code_blocks, text)
        code_after_by_sid = _code_after_map(steps, code_blocks, text)
        sentences = [step.sentence for step in steps]

        # Build all Stage 3 verification jobs in deterministic reading order.
        jobs: list[tuple[Any, Any, Signal, dict[str, Any], list[str], bool, list[str]]] = []
        for idx, step in enumerate(steps):
            sent = step.sentence
            earlier_ctx = _format_prefix(sentences[:idx], STAGE3_PREFIX_CHARS)
            next_sents = [
                s for s in sentences[idx + 1 : idx + 1 + lookahead] if s.section == sent.section
            ]
            next_ctx = [f"{s.id}: {s.text}" for s in next_sents]
            next_ids = [s.id for s in next_sents]
            code_after = code_after_by_sid.get(sent.id, [])
            has_lookahead = bool(next_ctx or code_after)

            for reader in step.personas:
                decision = reader.decision
                if not decision.candidates:
                    continue
                persona = personas_by_id[reader.persona_id]
                known, familiar, unknown, _, _ = _overlay_partitions(persona, self.vocabulary)
                s3_table_row = ""
                if sent.protected_table_entry and text:
                    r_lo = text.rfind("\n", 0, sent.span[0]) + 1
                    r_hi = text.find("\n", sent.span[0])
                    cand_row = text[r_lo : (r_hi if r_hi != -1 else len(text))].strip()
                    if "|" in cand_row:
                        s3_table_row = cand_row
                for signal in decision.candidates:
                    s3_input = {
                        "language": config.lang,
                        "reader": {
                            "stereotype": persona.stereotype,
                            "goal": persona.goal,
                            "explicit_known": known,
                            "explicit_heard_of_only": familiar,
                            "explicit_unknown": unknown,
                            "active_misconceptions": [
                                {"id": m.id, "belief": m.text} for m in persona.misconceptions
                            ],
                        },
                        "earlier_context": earlier_ctx,
                        "code_before": code_before_by_sid.get(sent.id, []),
                        "current_sentence": sent.text,
                        "immediate_next_sentences": next_ctx,
                        "code_after": code_after,
                        "candidate_finding": {
                            "rule": signal.rule_id,
                            "quote": signal.quote,
                            "reason": signal.detail,
                            "edit": signal.note,
                        },
                    }
                    if s3_table_row:
                        s3_input["table_row"] = s3_table_row
                    is_red1 = signal.rule_id == "RED001"
                    is_red2 = signal.rule_id == "RED002"
                    is_misconception = signal.rule_id == "MIS001"
                    check_sound = signal.rule_id == "LOD002"
                    check_term_edit = signal.rule_id == "LOD003"
                    argfree_body: dict[str, Any] | None = None
                    if is_red1:
                        sec_after_sents = [
                            s for s in sentences[idx + 1 :] if s.section == sent.section
                        ]
                        sec_after_code: list[str] = []
                        for s_after in (sent, *sec_after_sents):
                            sec_after_code.extend(code_after_by_sid.get(s_after.id, []))
                        s3_input["section_after_sentence"] = [
                            f"{s.id}: {s.text}" for s in sec_after_sents
                        ]
                        s3_input["code_after_sentence"] = sec_after_code
                        # Hide Stage 2 reason/edit from adds_no_information (#410, #425).
                        argfree_input = {
                            **s3_input,
                            "candidate_finding": {
                                "rule": signal.rule_id,
                                "quote": signal.quote,
                            },
                        }
                        argfree_body = {
                            "model": DECISIONS_MODEL,
                            "input": json.dumps(argfree_input, ensure_ascii=False, sort_keys=True),
                            "questions": [
                                {
                                    "type": "predicate",
                                    "name": "adds_no_information",
                                    "instructions": STAGE3_RED001_PREDICATES["adds_no_information"],
                                }
                            ],
                        }
                        s3_questions = [
                            {
                                "type": "predicate",
                                "name": "deletion_loses_nothing",
                                "instructions": STAGE3_RED001_PREDICATES["deletion_loses_nothing"],
                            }
                        ]
                    elif is_red2:
                        s3_questions = [
                            {"type": "predicate", "name": name, "instructions": instr}
                            for name, instr in STAGE3_RED002_PREDICATES.items()
                        ]
                    elif is_misconception:
                        s3_questions = [
                            {"type": "predicate", "name": name, "instructions": instr}
                            for name, instr in STAGE3_MISCONCEPTION_PREDICATES.items()
                            if name != "not_resolved_immediately" or has_lookahead
                        ]
                    else:
                        s3_questions = [
                            {"type": "predicate", "name": name, "instructions": instr}
                            for name, instr in STAGE3_PREDICATES.items()
                            if (name != "not_resolved_immediately" or has_lookahead)
                            and (name != "edit_logically_sound" or check_sound)
                            and (
                                name not in ("edit_resolves_term", "edit_consistent_with_text")
                                or check_term_edit
                            )
                        ]
                    s3_body = {
                        "model": DECISIONS_MODEL,
                        "input": json.dumps(s3_input, ensure_ascii=False, sort_keys=True),
                        "questions": s3_questions,
                    }
                    names = [q["name"] for q in s3_questions]
                    jobs.append(
                        (
                            step,
                            reader,
                            signal,
                            s3_body,
                            names,
                            has_lookahead,
                            next_ids,
                            argfree_body,
                        )
                    )

        if jobs:
            # Execute independent Stage 3 Decisions calls concurrently.
            def _eval(job):
                step, reader, _sig, s3_body, names, _hl, _nids, argfree_body = job
                probs = dict(
                    self.goal.answers(
                        s3_body, names, f"stage3 gate for {step.sentence.id}, {reader.persona_id}"
                    )
                )
                if argfree_body is not None:
                    probs.update(
                        self.goal.answers(
                            argfree_body,
                            ["adds_no_information"],
                            f"stage3 adds for {step.sentence.id}, {reader.persona_id}",
                        )
                    )
                return probs

            if len(jobs) == 1:
                results = [_eval(jobs[0])]
            else:
                with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(jobs))) as pool:
                    results = list(pool.map(_eval, jobs))

            # Apply Stage 3 decisions in strict reading order for deterministic deduplication.
            section_reported: dict[tuple[str, int], set[str]] = {}
            surviving_by_reader: dict[tuple[str, str], list[Signal]] = {}
            touched: list[tuple[str, Any]] = []
            seen_touched: set[tuple[str, str]] = set()

            for (step, reader, signal, _b, _n, has_lookahead, next_ids, _af), probs in zip(
                jobs, results, strict=True
            ):
                sent = step.sentence
                decision = reader.decision
                key = (sent.id, reader.persona_id)
                if key not in seen_touched:
                    seen_touched.add(key)
                    touched.append((sent.id, reader))
                surviving = surviving_by_reader.setdefault(key, [])

                is_red1 = signal.rule_id == "RED001"
                is_red2 = signal.rule_id == "RED002"
                is_relevance = is_red1 or is_red2
                is_misconception = signal.rule_id == "MIS001"
                if is_red1:
                    p_block = probs.get("adds_no_information")
                    p_cov = probs.get("deletion_loses_nothing")
                elif is_red2:
                    p_block = probs.get("off_goal")
                    p_cov = 1.0
                elif is_misconception:
                    p_block = probs.get("genuine_blocker")
                    p_cov = probs.get("not_already_addressed")
                else:
                    p_block = probs.get("genuine_blocker")
                    p_cov = probs.get("not_already_covered")
                p_res = (
                    1.0
                    if (is_relevance or not has_lookahead)
                    else probs.get("not_resolved_immediately", 1.0)
                )
                check_sound = signal.rule_id == "LOD002"
                check_term_edit = signal.rule_id == "LOD003"
                p_sound = probs.get("edit_logically_sound", 1.0) if check_sound else 1.0
                p_term_edit = probs.get("edit_resolves_term", 1.0) if check_term_edit else 1.0
                p_edit_cons = (
                    probs.get("edit_consistent_with_text", 1.0) if check_term_edit else 1.0
                )

                blocker_floor = (
                    self.gate_covered if (is_relevance or is_misconception) else self.gate_blocker
                )
                passed = (
                    p_block is not None
                    and p_block >= blocker_floor
                    and p_cov is not None
                    and p_cov >= self.gate_covered
                    and (
                        is_relevance
                        or not has_lookahead
                        or (p_res is not None and p_res >= self.gate_resolved)
                    )
                    and (not check_sound or (p_sound is not None and p_sound >= self.gate_sound))
                )
                if not passed:
                    if (
                        not is_relevance
                        and has_lookahead
                        and p_res is not None
                        and p_res < self.gate_resolved
                    ):
                        decision.withdrawn[signal.rule_id] = next_ids or ["cataphora"]
                    elif check_sound and p_sound is not None and p_sound < self.gate_sound:
                        decision.withdrawn[signal.rule_id] = ["unsound_edit"]
                    elif (
                        p_block is None
                        or p_cov is None
                        or (not is_relevance and has_lookahead and p_res is None)
                        or (check_sound and p_sound is None)
                    ):
                        decision.withdrawn[signal.rule_id] = ["refusal"]
                    else:
                        decision.withdrawn[signal.rule_id] = ["gate"]
                    continue

                if check_term_edit and (
                    p_term_edit is None
                    or p_term_edit < self.gate_sound
                    or p_edit_cons is None
                    or p_edit_cons < self.gate_sound
                ):
                    # Preserve the valid LOD003 detection but replace a misaligned (#374) or
                    # text-contradicting (#405) edit with a neutral plain-words gloss directive.
                    signal.note = (
                        f"Кратко поясните термин «{signal.quote}» простыми словами прямо в этом "
                        "месте, сохранив сам термин."
                        if config.lang == "ru"
                        else f"Define “{signal.quote}” briefly in plain words where it appears, "
                        "keeping the term."
                    )

                if signal.rule_id == "LOD003":
                    seen = section_reported.setdefault((reader.persona_id, sent.section), set())
                    qk = match_key(signal.quote)
                    if qk and qk in seen:
                        decision.withdrawn[signal.rule_id] = ["duplicate"]
                        continue
                    if qk:
                        seen.add(qk)
                surviving.append(signal)

            for sid, reader in touched:
                surviving = surviving_by_reader[(sid, reader.persona_id)]
                reader.decision.signals = surviving[:1]
                reader.decision.also = [s.rule_id for s in surviving[1:]]

        # Per-reader section-level QUD002 / QUD003 (#315, #360) when explicitly enabled.
        qud2_on = "QUD002" in config.rules and config.rule("QUD002").enabled
        qud3_on = "QUD003" in config.rules and config.rule("QUD003").enabled
        if qud2_on or qud3_on:
            self._finalize_questions(
                steps,
                config,
                personas_by_id,
                code_after_by_sid,
                qud2_on=qud2_on,
                qud3_on=qud3_on,
            )

    def _finalize_questions(
        self,
        steps: list[Any],
        config: Config,
        personas_by_id: dict[str, Persona],
        code_after_by_sid: dict[str, list[str]],
        *,
        qud2_on: bool,
        qud3_on: bool,
    ) -> None:
        """Per-reader QUD002 (section-end unanswered) and QUD003 (open-question stack)."""
        min_sec = config.windows.min_section_sentences
        max_open = config.rule("QUD003").params.get("max_open_questions", 3) if qud3_on else 3
        ru = config.lang == "ru"

        # Collect (section_steps, q_pos, step, q_text) for explicit questions & heading questions.
        q_jobs: list[tuple[list[Any], int, Any, str, Persona, dict[str, Any], list[str]]] = []
        sections = [list(g) for _, g in groupby(steps, key=lambda s: s.sentence.section)]
        for sec_steps in sections:
            questions_in_sec: list[tuple[int, Any, str]] = []
            for pos, step in enumerate(sec_steps):
                if step.heading_question:
                    questions_in_sec.append((pos, step, step.heading_question.text))
                if step.sentence.text.strip().endswith("?"):
                    questions_in_sec.append((pos, step, step.sentence.text.strip()))
            if not questions_in_sec:
                continue
            for pos, step, q_text in questions_in_sec:
                after_lines = [f"{s.sentence.id}: {s.sentence.text}" for s in sec_steps[pos + 1 :]]
                after_code: list[str] = []
                for s in sec_steps[pos:]:
                    after_code.extend(code_after_by_sid.get(s.sentence.id, []))
                for reader in step.personas:
                    persona = personas_by_id[reader.persona_id]
                    known, familiar, unknown, _, _ = _overlay_partitions(persona, self.vocabulary)
                    body_input = {
                        "language": config.lang,
                        "reader": {
                            "stereotype": persona.stereotype,
                            "goal": persona.goal,
                            "explicit_known": known,
                            "explicit_heard_of_only": familiar,
                            "explicit_unknown": unknown,
                        },
                        "question": q_text,
                        "section_after_question": after_lines,
                        "code_after_question": after_code,
                    }
                    questions = [
                        {"type": "predicate", "name": name, "instructions": instr}
                        for name, instr in QUD_PREDICATES.items()
                    ]
                    body = {
                        "model": DECISIONS_MODEL,
                        "input": json.dumps(body_input, ensure_ascii=False, sort_keys=True),
                        "questions": questions,
                    }
                    names = [q["name"] for q in questions]
                    q_jobs.append((sec_steps, pos, step, q_text, persona, body, names))

        if not q_jobs:
            return

        def _eval_q(job):
            _sec, _pos, step, _qt, persona, body, names = job
            return self.goal.answers(body, names, f"qud gate for {step.sentence.id}, {persona.id}")

        if len(q_jobs) == 1:
            q_results = [_eval_q(q_jobs[0])]
        else:
            with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(q_jobs))) as pool:
                q_results = list(pool.map(_eval_q, q_jobs))

        # Apply QUD002 and per-reader QUD003 in deterministic reading order.
        open_per_sec_reader: dict[tuple[int, str], list[tuple[Any, str]]] = {}
        for (sec_steps, _pos, step, q_text, persona, _body, _names), probs in zip(
            q_jobs, q_results, strict=True
        ):
            p_need = probs.get("question_needs_answer")
            p_unans = probs.get("unanswered_in_section")
            if p_need is None or p_need < QUD_NEED_THRESHOLD:
                continue
            if p_unans is None or p_unans < QUD_UNANSWERED_THRESHOLD:
                continue

            sec_id = step.sentence.section
            stack = open_per_sec_reader.setdefault((sec_id, persona.id), [])
            before_count = len(stack)
            stack.append((step, q_text))
            self._open_questions_final.setdefault(persona.id, []).append(
                {
                    "text": q_text,
                    "sentence": step.sentence.id,
                    "span": step.sentence.span,
                }
            )
            reader_step = next(r for r in step.personas if r.persona_id == persona.id)

            if qud3_on and before_count <= max_open < len(stack):
                earlier_step, earlier_q = stack[0]
                detail = (
                    f"Одновременно открыто {len(stack)} вопросов для читателя, "
                    f"начиная с «{earlier_q}»."
                    if ru
                    else f"{len(stack)} substantive questions remain open simultaneously, "
                    f"starting with “{earlier_q}”."
                )
                edit = (
                    f"Сначала ответьте на «{earlier_q}», прежде чем открывать новый вопрос."
                    if ru
                    else f"Answer “{earlier_q}” before opening another unresolved question."
                )
                reader_step.decision.signals.append(
                    Signal(
                        rule_id="QUD003",
                        quote=q_text if q_text in step.sentence.text else step.sentence.text,
                        detail=detail,
                        note=edit,
                        count=len(stack),
                        related=[earlier_step.sentence.id],
                    )
                )

            if qud2_on and len(sec_steps) >= min_sec:
                detail = (
                    "Вопрос остаётся без ответа до конца раздела для этого читателя."
                    if ru
                    else "This substantive question remains unanswered by the end of the section."
                )
                edit = (
                    "Добавьте явный ответ до конца раздела или уберите лишний вопрос."
                    if ru
                    else "Add a direct answer before the section ends, or remove the question."
                )
                reader_step.decision.signals.append(
                    Signal(
                        rule_id="QUD002",
                        quote=q_text if q_text in step.sentence.text else step.sentence.text,
                        detail=detail,
                        note=edit,
                        related=[sec_steps[-1].sentence.id],
                    )
                )

    def reader_outcomes(
        self, personas: Any, steps: list[Any], sections: list[Any], index: Any
    ) -> list[dict[str, Any]]:
        """Build reader outcomes directly from LunaDecider's own state and surviving signals."""
        from brainlint.models import Mastery

        outcomes: list[dict[str, Any]] = []
        for p in sorted(personas.personas, key=lambda item: item.id != personas.primary.id):
            prior: list[dict[str, Any]] = []
            for cid, level in p.overlay.items():
                if level < Mastery.OPERATIONAL:
                    continue
                entry = self.vocabulary.get(cid)
                label = entry.label if entry and entry.label else cid.replace("_", " ")
                candidates = [label, cid.replace("_", " "), *(entry.aliases if entry else ())]
                first_loc = None
                for step in steps:
                    if any(
                        name
                        and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", step.sentence.text, re.I)
                        for name in candidates
                    ):
                        first_loc = {
                            "sentence": step.sentence.id,
                            "line": index.position(step.sentence.span[0])[0],
                        }
                        break
                if first_loc is not None:
                    prior.append({"concept": cid, "text": label, "level": int(level), **first_loc})

            learned = [
                {
                    "concept": "",
                    "text": rec["term"],
                    "sentence": rec["sentence"],
                    "line": index.position(rec["span"][0])[0],
                    "source": rec["source"],
                    "from": 0,
                    "to": 1,
                    "evidence": "introduction",
                }
                for rec in self._taught_records.get(p.id, [])
            ]
            addressed = [
                {
                    "text": rec["text"],
                    "sentence": rec["sentence"],
                    "line": index.position(rec["span"][0])[0],
                }
                for rec in self._addressed_records.get(p.id, [])
            ]
            history: list[dict[str, Any]] = []
            for step in steps:
                reader_step = next((r for r in step.personas if r.persona_id == p.id), None)
                if reader_step is None:
                    continue
                line = index.position(step.sentence.span[0])[0]
                for sig in reader_step.decision.signals:
                    if sig.rule_id in ("QUD002", "QUD003"):
                        continue
                    history.append(
                        {
                            "kind": "gap",
                            "rule": sig.rule_id,
                            "quote": sig.quote,
                            "premise": sig.detail or sig.quote,
                            "text": sig.detail or sig.quote,
                            "sentence": step.sentence.id,
                            "section": step.sentence.section,
                            "source": step.sentence.text,
                            "start": step.sentence.span[0],
                            "end": step.sentence.span[1],
                            "line": line,
                        }
                    )
            open_questions = [
                {
                    "text": q["text"],
                    "sentence": q["sentence"],
                    "line": index.position(q["span"][0])[0],
                }
                for q in self._open_questions_final.get(p.id, [])
            ]
            outcomes.append(
                {
                    "reader": p.id,
                    "primary": p.id == personas.primary.id,
                    "state_source": "luna",
                    "history": history,
                    "instructions": [],
                    "purpose": [],
                    "takeaways": [],
                    "experiment": {},
                    "experiment_history": [],
                    "prior": prior,
                    "learned": learned,
                    "addressed": addressed,
                    "reactivated": [],
                    "open_questions": open_questions,
                }
            )
        return outcomes
