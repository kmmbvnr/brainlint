"""General iterative Decisions API + gpt-6-luna reader engine (research prototype for #356).

Strictly prefix-blind during reading (Stages 1 & 2) with bounded cataphora lookahead (Stage 3).
Zero fixture-specific prompts, examples, or regexes (D27).
"""

from __future__ import annotations

import hashlib
import json
import math
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import openai

from brainlint.canonical import match_key
from brainlint.models import Persona, Sentence

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

RULE_DESCRIPTIONS = {
    "LOD003": (
        "an unfamiliar technical term, symbol, or concept is used as known "
        "without being defined or explained"
    ),
    "LOD002": (
        "a conclusion, causal link, or instruction skips a prerequisite or "
        "connecting step this reader cannot supply"
    ),
    "MIS001": (
        "the sentence contradicts or clashes with an active reader misconception "
        "without explicitly addressing or correcting it"
    ),
    "LOD001": (
        "too many unfamiliar concepts are packed into one sentence for this reader's load ceiling"
    ),
    "MEM001": "an earlier taught concept is recalled after a long gap without enough reminder",
    "REF001": "a back-reference points to something never introduced for this reader",
    "QUD001": (
        "a detailed mechanism is introduced before the reader knows what problem "
        "or question it serves"
    ),
    "RED001": "pure filler or repetition that adds no new information for this reader",
    "RED002": "material off the reader's stated goal",
}

STAGE1_PREDICATES = {
    "LOD003": (
        "Does current_sentence rely on a technical term, symbol, or domain concept that this "
        "reader does not yet know (respecting explicit_unknown and explicit_known, and excluding "
        "terms already explained in recent_prefix or taught_so_far) without defining it inline?"
    ),
    "LOD002": (
        "Does current_sentence make a causal claim, conclusion, or instruction that skips a "
        "necessary connecting premise or mechanism that this reader cannot supply from "
        "recent_prefix or their background?"
    ),
    "MIS001": (
        "Does current_sentence contradict or clash with any item in active_misconceptions "
        "without explicitly naming, refuting, or correcting that misconception?"
    ),
    "LOD001": (
        "Does current_sentence introduce or combine too many unfamiliar concepts at once "
        "for this reader's load_ceiling?"
    ),
    "MEM001": (
        "Does current_sentence rely on a concept taught much earlier without sufficient "
        "reminder for this reader?"
    ),
    "REF001": (
        "Does current_sentence contain a back-reference to an entity, step, or claim that "
        "was never introduced in recent_prefix?"
    ),
    "QUD001": (
        "Does current_sentence jump into a mechanism before the reader knows why it matters "
        "or what question it answers?"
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
    "taught concepts so far, recent earlier sentences, and the current sentence. "
    "You cannot see later sentences.\n\n"
    "Rules:\n"
    "- Respect explicit_known: concepts listed there are ALREADY KNOWN by this reader "
    "— never flag them as undefined or missing.\n"
    "- Respect explicit_unknown: concepts listed there are EXPLICITLY UNKNOWN to this reader, "
    "even if their profession suggests otherwise.\n"
    "- Respect active_misconceptions: if the current sentence conflicts with an active "
    "misconception without explicitly naming and correcting it, flag MIS001.\n"
    "- Respect what earlier sentences or the current sentence itself already defined.\n"
    '- Return rule="none" unless this specific reader faces a concrete comprehension barrier '
    "at the current sentence. Do not invent stylistic nitpicks or ask for extra detail "
    "an expert already knows.\n"
    "- When returning a finding, quote MUST be an exact verbatim substring of "
    "current_sentence (or code_before if referencing code).\n"
    "- Write reason and smallest concrete author edit in the document language."
)

STAGE3_PREDICATES = {
    "genuine_blocker": (
        "Given this specific reader's stereotype, goal, explicit_known, explicit_unknown, and "
        "active_misconceptions, is candidate_finding a genuine comprehension barrier where the "
        "reader would be confused, misled, or blocked — rather than a minor stylistic nitpick, "
        "an unnecessary request for extra background, or something already clear to this reader?"
    ),
    "not_already_covered": (
        "Is the flagged term, connecting premise, or misconception correction genuinely absent "
        "from earlier_context, current_sentence itself, and what this reader already knows "
        "(explicit_known and their professional background)?"
    ),
    "not_resolved_immediately": (
        "Even after reading immediate_next_sentences (the next 1–2 sentences right after "
        "current_sentence, plus any following code block), does the flagged problem remain "
        "unresolved (i.e. NOT immediately defined, bridged, or clarified right after)?"
    ),
}

STAGE2_SCHEMA = {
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
        "rule": {"type": "string"},
        "quote": {"type": "string"},
        "reason": {"type": "string"},
        "edit": {"type": "string"},
        "taught_terms": {"type": "array", "items": {"type": "string"}},
        "addressed_misconceptions": {"type": "array", "items": {"type": "string"}},
    },
}


class BudgetLedger:
    """Thread-safe, restart-safe content-addressed cache & USD budget cap."""

    def __init__(self, path: Path, cap_usd: float = 2.00) -> None:
        self.path = path
        self.cap_usd = cap_usd
        self.client = openai.OpenAI(max_retries=3, timeout=90)
        self._lock = threading.Lock()
        self.rows: dict[str, dict[str, Any]] = {}
        if self.path.exists():
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.rows = raw if isinstance(raw, dict) else {}
        self.session_calls = 0
        self.session_cache_hits = 0
        self.session_usd = 0.0

    def _save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def total_usd(self) -> float:
        return sum(float(r.get("usd", 0.0)) for r in self.rows.values())

    def decisions(
        self, body: dict[str, Any], tag: str = "decisions"
    ) -> tuple[dict[str, Any], float, bool]:
        key = (
            "dec:"
            + hashlib.sha256(
                json.dumps(body, sort_keys=True, ensure_ascii=False).encode()
            ).hexdigest()
        )
        with self._lock:
            if key in self.rows:
                row = self.rows[key]
                self.session_cache_hits += 1
                return row["response"], float(row["usd"]), True
            est = (len(json.dumps(body, ensure_ascii=False)) / 3.0) * RATES["gpt-6-luna"][0] / 1e6
            if self.total_usd() + est > self.cap_usd:
                raise RuntimeError(f"Budget cap {self.cap_usd} exceeded ({self.total_usd():.4f})")
        t0 = time.monotonic()
        resp = self.client.post("/decisions", cast_to=dict, body=body)
        dt = time.monotonic() - t0
        usage = resp.get("usage", {})
        details = usage.get("input_tokens_details", {})
        inp = int(usage.get("input_tokens", 0))
        cached = int(details.get("cached_tokens", 0))
        written = int(details.get("cache_write_tokens", 0))
        out = int(usage.get("output_tokens", 0))
        rate, disc, out_rate = RATES["gpt-6-luna"]
        billable_inp = max(0, inp - cached - written)
        usd = (billable_inp * rate + cached * disc + written * rate * 1.25 + out * out_rate) / 1e6
        with self._lock:
            self.rows[key] = {
                "tag": tag,
                "kind": "decisions",
                "model": body["model"],
                "usd": round(usd, 8),
                "seconds": round(dt, 4),
                "input_tokens": inp,
                "cached_tokens": cached,
                "output_tokens": out,
                "response": resp,
            }
            self.session_calls += 1
            self.session_usd += usd
            self._save()
        return resp, usd, False

    def respond(self, params: dict[str, Any], tag: str = "luna") -> tuple[str, float, bool]:
        params = dict(params)
        params["store"] = False
        params.setdefault("service_tier", "default")
        key = (
            "resp:"
            + hashlib.sha256(
                json.dumps(params, sort_keys=True, ensure_ascii=False).encode()
            ).hexdigest()
        )
        model = params["model"]
        rate, disc, out_rate = RATES[model]
        with self._lock:
            if key in self.rows:
                row = self.rows[key]
                self.session_cache_hits += 1
                return row["output_text"], float(row["usd"]), True
            max_out = int(params.get("max_output_tokens", 600))
            est = (
                (len(json.dumps(params, ensure_ascii=False)) / 3.0) * rate + max_out * out_rate
            ) / 1e6
            if self.total_usd() + est > self.cap_usd:
                raise RuntimeError(f"Budget cap {self.cap_usd} exceeded ({self.total_usd():.4f})")
        t0 = time.monotonic()
        resp = self.client.responses.create(**params)
        dt = time.monotonic() - t0
        u = resp.usage
        inp = int(getattr(u, "input_tokens", 0) or 0)
        cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
        out = int(getattr(u, "output_tokens", 0) or 0)
        usd = (max(0, inp - cached) * rate + cached * disc + out * out_rate) / 1e6
        text = resp.output_text
        with self._lock:
            self.rows[key] = {
                "tag": tag,
                "kind": "responses",
                "model": model,
                "usd": round(usd, 8),
                "seconds": round(dt, 4),
                "input_tokens": inp,
                "cached_tokens": cached,
                "output_tokens": out,
                "output_text": text,
            }
            self.session_calls += 1
            self.session_usd += usd
            self._save()
        return text, usd, False


def _decisions_probs(resp: dict[str, Any]) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for item in resp.get("answers", []):
        name = item.get("name")
        if item.get("type") == "refusal":
            out[name] = None
        elif item.get("type") == "predicate":
            val = item.get("probability")
            if isinstance(val, (int, float)) and math.isfinite(val):
                out[name] = float(val)
    return out


def _concept_label(cid: str, vocabulary: dict[str, Any]) -> str:
    c = vocabulary.get(cid)
    if c is None:
        return cid
    if isinstance(c, str):
        return c
    label = getattr(c, "label", "") or cid
    aliases = getattr(c, "aliases", ()) or ()
    return f"{label} ({', '.join(aliases)})" if aliases else label


def _explicit_overlay_lists(
    persona: Persona, vocabulary: dict[str, Any]
) -> tuple[list[str], list[str], list[str], set[str]]:
    known, familiar, unknown = [], [], []
    known_keys: set[str] = set()
    for cid, level in sorted(persona.overlay.items()):
        label = _concept_label(cid, vocabulary)
        if level >= 2:
            known.append(label)
            known_keys.add(match_key(cid))
            c = vocabulary.get(cid)
            if isinstance(c, str):
                known_keys.add(match_key(c))
            elif c is not None:
                if getattr(c, "label", ""):
                    known_keys.add(match_key(c.label))
                for a in getattr(c, "aliases", ()):
                    known_keys.add(match_key(a))
        elif level == 1:
            familiar.append(label)
        else:
            unknown.append(label)
    known_keys.discard("")
    return known, familiar, unknown, known_keys


def _quote_is_explicit_known(quote: str, known_keys: set[str]) -> bool:
    qk = match_key(quote)
    if not qk:
        return False
    if qk in known_keys:
        return True
    return any(len(k) >= 4 and (qk == k or f" {k} " in f" {qk} ") for k in known_keys)


@dataclass
class IterativeFinding:
    sentence_id: str
    line: int
    rule: str
    quote: str
    reason: str
    edit: str
    stage1_probs: dict[str, float | None] = field(default_factory=dict)
    stage3_probs: dict[str, float | None] = field(default_factory=dict)
    withdrawn_reason: str = ""


@dataclass
class IterativeRunResult:
    findings: list[IterativeFinding]
    withdrawn: list[IterativeFinding]
    step_traces: list[dict[str, Any]]
    usd: float
    calls: int
    stage1_calls: int
    stage2_calls: int
    stage3_calls: int
    latency_s: float


def _format_prefix(sentences: list[Sentence], max_chars: int = 12000) -> list[str]:
    """Build prefix lines s1..s_{t-1}, keeping full text up to max_chars."""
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


def run_iterative_reader(
    *,
    sentences: list[Sentence],
    line_of: dict[str, int],
    persona: Persona,
    vocabulary: dict[str, Any],
    lang: str,
    enabled_rules: tuple[str, ...],
    ledger: BudgetLedger,
    mode: str = "screen_luna_low_gate",
    screen_threshold: float = 0.40,
    gate_blocker_threshold: float = 0.60,
    gate_covered_threshold: float = 0.55,
    gate_resolved_threshold: float = 0.55,
    decisions_only_threshold: float = 0.72,
    max_prefix_chars: int = 12000,
    lookahead_window: int = 2,
    code_before_by_sid: dict[str, tuple[str, ...]] | None = None,
    code_after_by_sid: dict[str, tuple[str, ...]] | None = None,
    heading_by_sid: dict[str, str | None] | None = None,
) -> IterativeRunResult:
    """Run one iterative reading pass for one persona over a document.

    Supported modes:
      - screen_luna_low_gate: Stage 1 screen -> Stage 2 Luna(low) -> Stage 3 Decisions gate
      - screen_luna_none_gate: Stage 1 screen -> Stage 2 Luna(none) -> Stage 3 Decisions gate
      - full_luna_low_gate: Stage 2 Luna(low) on every sentence -> Stage 3 Decisions gate
      - decisions_only_writer: Stage 1 (>=high) -> Stage 3 cataphora -> Luna(none) writer
    """
    t_start = time.monotonic()
    known, familiar, unknown, known_keys = _explicit_overlay_lists(persona, vocabulary)
    active_misconceptions: dict[str, str] = {m.id: m.text for m in persona.misconceptions}
    taught_terms: list[str] = []
    reported_lod003_quotes: set[str] = set()
    code_before_by_sid = code_before_by_sid or {}
    code_after_by_sid = code_after_by_sid or {}
    heading_by_sid = heading_by_sid or {}

    candidates: list[tuple[int, IterativeFinding]] = []
    step_traces: list[dict[str, Any]] = []
    total_usd = 0.0
    s1_calls = s2_calls = s3_calls = 0

    for idx, sent in enumerate(sentences):
        if idx > 0 and sent.section != sentences[idx - 1].section:
            reported_lod003_quotes.clear()

        recent_prefix = _format_prefix(sentences[:idx], max_chars=max_prefix_chars)
        code_before = list(code_before_by_sid.get(sent.id, ()))
        heading = heading_by_sid.get(sent.id)

        reader_ctx = {
            "stereotype": persona.stereotype,
            "goal": persona.goal,
            "explicit_known": known,
            "explicit_familiar": familiar,
            "explicit_unknown": unknown,
            "active_misconceptions": [
                {"id": mid, "belief": text} for mid, text in active_misconceptions.items()
            ],
        }

        active_rules = [r for r in enabled_rules if r != "MIS001" or bool(active_misconceptions)]

        # ---- Stage 1: Cheap Decisions API recall screen (strictly prefix-blind) ----
        s1_probs: dict[str, float | None] = {}
        triggered = mode == "full_luna_low_gate"
        if mode != "full_luna_low_gate":
            s1_input = {
                "language": lang,
                "reader": reader_ctx,
                "section_heading": heading or "",
                "taught_so_far": taught_terms[-40:],
                "recent_prefix": recent_prefix,
                "code_before": code_before,
                "current_sentence": sent.text,
            }
            questions = [
                {"type": "predicate", "name": r, "instructions": STAGE1_PREDICATES[r]}
                for r in active_rules
                if r in STAGE1_PREDICATES
            ]
            questions.append(
                {"type": "predicate", "name": "stumble", "instructions": STAGE1_STUMBLE}
            )
            resp, usd, _ = ledger.decisions(
                {
                    "model": "gpt-6-luna",
                    "input": json.dumps(s1_input, ensure_ascii=False, sort_keys=True),
                    "questions": questions,
                },
                tag=f"s1:{mode}",
            )
            total_usd += usd
            s1_calls += 1
            s1_probs = _decisions_probs(resp)
            rule_max = max(
                (p for k, p in s1_probs.items() if k != "stumble" and p is not None),
                default=0.0,
            )
            stumble_p = s1_probs.get("stumble") or 0.0
            thresh = (
                decisions_only_threshold if mode == "decisions_only_writer" else screen_threshold
            )
            triggered = (rule_max >= thresh) or (
                mode != "decisions_only_writer" and stumble_p >= thresh
            )

        trace_entry: dict[str, Any] = {
            "sentence_id": sent.id,
            "line": line_of[sent.id],
            "stage1_probs": s1_probs,
            "triggered": triggered,
        }

        if not triggered:
            step_traces.append(trace_entry)
            continue

        # ---- Stage 2: Prefix-blind Luna diagnosis & minimal edit ----
        effort = "none" if mode in ("screen_luna_none_gate", "decisions_only_writer") else "low"
        if mode == "decisions_only_writer":
            # Pick highest-probability rule from Stage 1 and ask Luna only to anchor quote + edit
            best_rule = max(
                active_rules,
                key=lambda r: s1_probs.get(r) or 0.0,
            )
            s2_rules = {best_rule: RULE_DESCRIPTIONS[best_rule]}
        else:
            s2_rules = {r: RULE_DESCRIPTIONS[r] for r in active_rules if r in RULE_DESCRIPTIONS}

        schema = json.loads(json.dumps(STAGE2_SCHEMA))
        schema["properties"]["rule"] = {"type": "string", "enum": ["none", *s2_rules.keys()]}

        s2_payload = {
            "language": lang,
            "reader": reader_ctx,
            "section_heading": heading or "",
            "taught_so_far": taught_terms[-40:],
            "already_flagged_terms": sorted(reported_lod003_quotes),
            "recent_prefix": recent_prefix,
            "code_before": code_before,
            "current_sentence": sent.text,
            "enabled_rules": s2_rules,
        }
        if s1_probs:
            s2_payload["screen_probabilities"] = s1_probs

        out_text, usd, _ = ledger.respond(
            {
                "model": "gpt-6-luna",
                "reasoning": {"effort": effort},
                "max_output_tokens": 550,
                "input": [
                    {"role": "system", "content": STAGE2_SYSTEM},
                    {
                        "role": "user",
                        "content": json.dumps(s2_payload, ensure_ascii=False, sort_keys=True),
                    },
                ],
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": "iterative_reader_step",
                        "strict": True,
                        "schema": schema,
                    }
                },
            },
            tag=f"s2:{mode}",
        )
        total_usd += usd
        s2_calls += 1
        data = json.loads(out_text)

        # Host-bound state updates (always tied to sent.id, never trust model IDs)
        for term in data.get("taught_terms", []):
            t = term.strip()
            if t and t.casefold() in sent.text.casefold() and t not in taught_terms:
                taught_terms.append(t)
        for mid in data.get("addressed_misconceptions", []):
            active_misconceptions.pop(mid, None)

        rule = data.get("rule", "none")
        quote = (data.get("quote") or "").strip()
        reason = (data.get("reason") or "").strip()
        edit = (data.get("edit") or "").strip()
        trace_entry["stage2"] = {
            "rule": rule,
            "quote": quote,
            "reason": reason,
            "edit": edit,
        }

        if rule == "none" or rule not in s2_rules:
            step_traces.append(trace_entry)
            continue

        # Code guard 1: verbatim anchor in current sentence (or code_before)
        in_text = bool(quote) and quote in sent.text
        in_code = bool(quote) and any(quote in block for block in code_before)
        if not (in_text or in_code):
            trace_entry["rejected"] = "unanchored_quote"
            step_traces.append(trace_entry)
            continue

        # Code guard 2: explicit overlay >= 2 cannot trigger LOD003
        if rule == "LOD003" and _quote_is_explicit_known(quote, known_keys):
            trace_entry["rejected"] = "explicit_known_overlay"
            step_traces.append(trace_entry)
            continue

        # Code guard 3: deduplicate repeated LOD003 quote in same section
        qk = match_key(quote)
        if rule == "LOD003" and qk and qk in reported_lod003_quotes:
            trace_entry["rejected"] = "duplicate_lod003"
            step_traces.append(trace_entry)
            continue

        finding = IterativeFinding(
            sentence_id=sent.id,
            line=line_of[sent.id],
            rule=rule,
            quote=quote,
            reason=reason,
            edit=edit,
            stage1_probs=s1_probs,
        )
        candidates.append((idx, finding))
        step_traces.append(trace_entry)

    # ---- Stage 3: Calibrated Decisions API precision + cataphora gate ----
    kept: list[IterativeFinding] = []
    withdrawn: list[IterativeFinding] = []
    section_reported: dict[int, set[str]] = {}

    for idx, finding in candidates:
        sent = sentences[idx]
        earlier_ctx = _format_prefix(sentences[:idx], max_chars=6000)
        next_ctx = [
            f"{s.id}: {s.text}"
            for s in sentences[idx + 1 : idx + 1 + lookahead_window]
            if s.section == sent.section
        ]
        code_after = list(code_after_by_sid.get(sent.id, ()))
        s3_input = {
            "language": lang,
            "reader": {
                "stereotype": persona.stereotype,
                "goal": persona.goal,
                "explicit_known": known,
                "explicit_familiar": familiar,
                "explicit_unknown": unknown,
                "active_misconceptions": [
                    {"id": m.id, "belief": m.text} for m in persona.misconceptions
                ],
            },
            "earlier_context": earlier_ctx,
            "current_sentence": sent.text,
            "immediate_next_sentences": next_ctx,
            "code_after": code_after,
            "candidate_finding": {
                "rule": finding.rule,
                "quote": finding.quote,
                "reason": finding.reason,
                "edit": finding.edit,
            },
        }
        has_lookahead = bool(next_ctx or code_after)
        s3_questions = [
            {"type": "predicate", "name": name, "instructions": instr}
            for name, instr in STAGE3_PREDICATES.items()
            if name != "not_resolved_immediately" or has_lookahead
        ]
        resp, usd, _ = ledger.decisions(
            {
                "model": "gpt-6-luna",
                "input": json.dumps(s3_input, ensure_ascii=False, sort_keys=True),
                "questions": s3_questions,
            },
            tag=f"s3:{mode}",
        )
        total_usd += usd
        s3_calls += 1
        s3_probs = _decisions_probs(resp)
        finding.stage3_probs = s3_probs

        p_block = s3_probs.get("genuine_blocker")
        p_cov = s3_probs.get("not_already_covered")
        p_res = s3_probs.get("not_resolved_immediately", 1.0) if has_lookahead else 1.0

        fail_reasons = []
        if p_block is None or p_block < gate_blocker_threshold:
            fail_reasons.append(f"blocker={p_block}")
        if p_cov is None or p_cov < gate_covered_threshold:
            fail_reasons.append(f"not_covered={p_cov}")
        if has_lookahead and (p_res is None or p_res < gate_resolved_threshold):
            fail_reasons.append(f"cataphora={p_res}")

        if fail_reasons:
            finding.withdrawn_reason = ", ".join(fail_reasons)
            withdrawn.append(finding)
        else:
            if finding.rule == "LOD003":
                seen = section_reported.setdefault(sent.section, set())
                qk = match_key(finding.quote)
                if qk in seen:
                    finding.withdrawn_reason = "duplicate_lod003_post"
                    withdrawn.append(finding)
                    continue
                if qk:
                    seen.add(qk)
            kept.append(finding)

    return IterativeRunResult(
        findings=kept,
        withdrawn=withdrawn,
        step_traces=step_traces,
        usd=round(total_usd, 8),
        calls=s1_calls + s2_calls + s3_calls,
        stage1_calls=s1_calls,
        stage2_calls=s2_calls,
        stage3_calls=s3_calls,
        latency_s=round(time.monotonic() - t_start, 3),
    )
