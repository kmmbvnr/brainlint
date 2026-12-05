"""OpenAI extraction backend with an on-disk response cache (D10, D24).

- Responses API with a strict JSON schema and ``store: false``: the user's text is not stored
  at OpenAI (D24).

- The key comes only from the environment: ``OPENAI_API_KEY``, or the variable named by
  ``llm.api_key_env``. ``OPENAI_BASE_URL`` is honoured by the SDK. A key is never read from or
  written to the config.
- Responses are cached by a hash of model, prompt version and the full input, in
  ``~/.cache/brainlint`` (``BRAINLINT_CACHE`` overrides). Re-running on an edited article only
  pays for the sentences whose input changed. ``BRAINLINT_OFFLINE=1`` forbids network calls:
  only cached responses are used.
- :class:`Usage` counts calls, cache hits and tokens, and estimates the cost from
  ``llm.pricing``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from brainlint.backends import BackendError, ExtractionContext
from brainlint.canonical import Canonicalizer, reverses_source_order
from brainlint.models import Extraction, PremiseRepair, QuestionAnswer, Sentence
from brainlint.prompts import (
    PROMPT_VERSION,
    REPAIR_INSTRUCTION,
    REPAIR_SCHEMA,
    REPAIR_VERSION,
    SCHEMA,
    V2_SCHEMA,
    V3_REPAIR_SCHEMA,
    V3_SCHEMA,
    V4_REPAIR_SCHEMA,
    V4_SCHEMA,
    build_messages,
    offline_system,
)

OFFLINE_ENV = "BRAINLINT_OFFLINE"
CACHE_ENV = "BRAINLINT_CACHE"
VERSION_ENV = "BRAINLINT_OFFLINE_VERSION"


def offline() -> bool:
    return os.environ.get(OFFLINE_ENV, "").strip() not in ("", "0", "false", "no")


def offline_version() -> str | None:
    version = os.environ.get(VERSION_ENV)
    if version is not None:
        if not offline():
            raise BackendError(f"{VERSION_ENV} requires {OFFLINE_ENV}=1")
        if version not in ("extract-v2", "extract-v3", "extract-v4", PROMPT_VERSION):
            raise BackendError(
                f"{VERSION_ENV} must be extract-v2, extract-v3, extract-v4 or {PROMPT_VERSION}"
            )
    return version


def cache_dir() -> Path:
    override = os.environ.get(CACHE_ENV)
    if override:
        return Path(override)
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "brainlint"


def missing_key_message(env: str) -> str:
    return (
        f"the openai backend needs an API key in the environment variable {env}, which is not "
        f"set. Export your own OpenAI key, e.g. `export {env}=sk-...` (or name another variable "
        "with llm.api_key_env). Never put the key in the config file. To run without a key, use "
        f"cached responses with {OFFLINE_ENV}=1, or --backend replay with recorded fixtures."
    )


def read_api_key(env: str) -> str:
    key = os.environ.get(env, "").strip()
    if not key:
        raise BackendError(missing_key_message(env))
    return key


def price_for(model: str, pricing: dict[str, Any]) -> dict[str, float] | None:
    """Per-1M-token prices for a model or its dated snapshot (``gpt-5.4-mini-2026-03-17``)."""
    if model in pricing:
        return pricing[model]
    base = re.sub(r"-\d{4}-\d{2}-\d{2}$", "", model)
    return pricing.get(base)


def version_label(versions, default):
    if len(versions) > 1:
        return "mixed"
    return next(iter(versions), default)


@dataclass
class Usage:
    model: str
    pricing: dict[str, Any] = field(default_factory=dict)
    calls: int = 0
    cache_hits: int = 0
    input_tokens: int = 0
    cached_input_tokens: int = 0
    output_tokens: int = 0
    prompt_version: str = PROMPT_VERSION
    response_versions: dict[str, int] = field(default_factory=dict)

    def add(self, usage: dict[str, int]) -> None:
        self.calls += 1
        self.input_tokens += usage.get("input_tokens", 0)
        self.cached_input_tokens += usage.get("cached_input_tokens", 0)
        self.output_tokens += usage.get("output_tokens", 0)

    @property
    def estimated_cost_usd(self) -> float | None:
        price = price_for(self.model, self.pricing)
        if price is None:
            return None
        uncached = self.input_tokens - self.cached_input_tokens
        cost = (
            uncached * price["input"]
            + self.cached_input_tokens * price.get("cached_input", price["input"])
            + self.output_tokens * price["output"]
        ) / 1_000_000
        return round(cost, 6)

    def to_dict(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "prompt_version": version_label(self.response_versions, self.prompt_version),
            **(
                {"response_versions": dict(self.response_versions)}
                if self.response_versions
                else {}
            ),
            "calls": self.calls,
            "cache_hits": self.cache_hits,
            "input_tokens": self.input_tokens,
            "cached_input_tokens": self.cached_input_tokens,
            "output_tokens": self.output_tokens,
            "estimated_cost_usd": self.estimated_cost_usd,
        }


class ResponseCache:
    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or cache_dir()) / "responses"

    @staticmethod
    def key(
        model: str,
        messages: list[dict[str, str]],
        options: dict[str, Any],
        *,
        version=PROMPT_VERSION,
        schema=SCHEMA,
    ) -> str:
        payload = json.dumps(
            {
                "model": model,
                "prompt_version": version,
                "schema": schema,
                "options": options,
                "messages": messages,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode()).hexdigest()

    def _path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> dict[str, Any] | None:
        try:
            return json.loads(self._path(key).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def put(self, key: str, entry: dict[str, Any]) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)


class OpenAIExtractor:
    """One structured-output call per sentence, cached; canonicalised in code."""

    def __init__(
        self,
        *,
        model: str,
        client: Any | None,
        cache: ResponseCache,
        usage: Usage,
        reasoning_effort: str | None = None,
        store: bool = False,
        offline_only: bool = False,
        offline_version: str | None = None,
    ) -> None:
        self.model = model
        self.client = client
        self.cache = cache
        self.usage = usage
        self.reasoning_effort = reasoning_effort
        self.store = store
        self.offline_only = offline_only
        self.offline_version = offline_version
        self.canonicalizer: Canonicalizer | None = None
        self._offline_questions = ()
        self._offline_closed = set()
        self.last_raw: dict[str, Any] | None = None
        self.last_prompt_version: str | None = None

    def _options(self) -> dict[str, Any]:
        """Request options that change the answer; part of the cache key."""
        return {"reasoning": {"effort": self.reasoning_effort}} if self.reasoning_effort else {}

    def _call(
        self, messages: list[dict[str, str]], schema=SCHEMA
    ) -> tuple[dict[str, Any], dict[str, int]]:
        if self.client is None:
            raise BackendError("no OpenAI client configured")
        try:
            response = self.client.responses.create(
                model=self.model,
                input=messages,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "sentence_extraction",
                        "strict": True,
                        "schema": schema,
                    }
                },
                store=self.store,
                **self._options(),
            )
        except Exception as exc:  # the SDK has already retried transient errors
            raise BackendError(f"OpenAI request failed: {type(exc).__name__}: {exc}") from None
        for item in getattr(response, "output", None) or []:
            for part in getattr(item, "content", None) or []:
                if getattr(part, "type", None) == "refusal":
                    raise BackendError(f"the model refused the extraction: {part.refusal}")
        try:
            raw = json.loads(response.output_text)
        except (TypeError, ValueError) as exc:
            raise BackendError(f"the model returned invalid JSON: {exc}") from None
        if not isinstance(raw, dict):
            raise BackendError("the model returned invalid JSON: not an object")
        usage = response.usage
        details = getattr(usage, "input_tokens_details", None)
        return raw, {
            "input_tokens": getattr(usage, "input_tokens", 0) or 0,
            "cached_input_tokens": getattr(details, "cached_tokens", 0) or 0,
            "output_tokens": getattr(usage, "output_tokens", 0) or 0,
        }

    def raw_response(
        self, messages: list[dict[str, str]], sentence: Sentence, premises=()
    ) -> dict[str, Any]:
        version, schema = PROMPT_VERSION, SCHEMA
        original = messages
        if premises and self.offline_version != "extract-v2":
            version, schema = REPAIR_VERSION, REPAIR_SCHEMA
            options = [
                f"{i}. Earlier sentence: {p.sentence.text}\n   Required premise: {p.proposition}"
                for i, p in enumerate(premises, 1)
            ]
            messages = [dict(m) for m in messages]
            messages[0]["content"] += "\n\n" + REPAIR_INSTRUCTION
            prefix, marker, current = messages[1]["content"].rpartition("CURRENT SENTENCE:\n")
            messages[1]["content"] = (
                prefix
                + "EARLIER MISSING PREMISES:\n"
                + "\n".join(options)
                + "\n\n"
                + marker
                + current
            )
        key = self.cache.key(self.model, messages, self._options(), version=version, schema=schema)
        entry = self.cache.get(key) if self.offline_version in (None, PROMPT_VERSION) else None
        if entry is None and self.offline_only and self.offline_version != PROMPT_VERSION:
            for legacy_version, legacy_schema in (
                [
                    ("extract-v4-repair", V4_REPAIR_SCHEMA),
                    ("extract-v3-repair-3", V3_REPAIR_SCHEMA),
                ]
                if version == REPAIR_VERSION
                else [
                    ("extract-v4", V4_SCHEMA),
                    ("extract-v3", V3_SCHEMA),
                    ("extract-v2", V2_SCHEMA),
                ]
            ):
                if self.offline_version and not legacy_version.startswith(self.offline_version):
                    continue
                content = offline_system(original[0]["content"], legacy_version)
                if version == REPAIR_VERSION:
                    content += "\n\n" + REPAIR_INSTRUCTION
                legacy = [messages[0] | {"content": content}, messages[1]]
                old_key = self.cache.key(
                    self.model,
                    legacy,
                    self._options(),
                    version=legacy_version,
                    schema=legacy_schema,
                )
                entry = self.cache.get(old_key)
                if entry is not None:
                    version = legacy_version
                    break
        if entry is None and self.offline_only and version == REPAIR_VERSION:
            return self.raw_response(original, sentence)
        if entry is not None:
            self.usage.cache_hits += 1
            self._record_version(version)
            return entry["raw"]
        if self.offline_only:
            recovery = (
                f"Selected {self.offline_version}; the exact reader context is missing."
                if self.offline_version
                else f"If the newer recording is incomplete, restart with {VERSION_ENV}=extract-v2."
            )
            raise BackendError(
                f"{OFFLINE_ENV}=1 and no cached response for {sentence.id}: "
                f"{sentence.text!r}. {recovery}"
            )
        raw, usage = self._call(messages, schema)
        self.usage.add(usage)
        self._record_version(version)
        self.cache.put(
            key,
            {
                "model": self.model,
                "prompt_version": version,
                "created": datetime.now(UTC).isoformat(timespec="seconds"),
                "usage": usage,
                "raw": raw,
            },
        )
        return raw

    def _record_version(self, version: str) -> None:
        self.last_prompt_version = version
        counts = self.usage.response_versions
        counts[version] = counts.get(version, 0) + 1

    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction:
        if self.canonicalizer is None:
            self.canonicalizer = Canonicalizer(context.vocabulary)
        context = context.with_new_concepts(self.canonicalizer.new_concepts())
        candidates = [context.open_questions]
        if self.offline_only:
            if context.legacy_questions is not None:
                candidates.append(context.legacy_questions)
            # Continue the historical prefix whose exact key matched at the previous
            # step. A historical reader might accept or reject the last observer closure.
            # These alternatives affect local lookup only; they never close reader questions.
            if context.read_so_far:
                previous_id = context.read_so_far[-1].id
                new_ids = {previous_id}
                if context.section_start:
                    new_ids.add(f"heading-{sentence.section}")
                new_questions = tuple(q for q in context.open_questions if q.opened_at in new_ids)
                for removed in (self._offline_closed, set()):
                    candidates.append(
                        tuple(q for q in self._offline_questions if q.id not in removed)
                        + new_questions
                    )
        for questions in candidates:
            recorded_context = replace(context, open_questions=questions)
            try:
                raw = self.raw_response(
                    build_messages(recorded_context, sentence), sentence, context.prior_premises
                )
                break
            except BackendError as exc:
                error = exc
        else:
            raise error
        if self.offline_only:
            self._offline_questions = questions
            self._offline_closed = set(raw.get("questions_closed", ()))
        self.last_raw = raw
        extraction = self.canonicalizer.extraction(
            raw,
            sentence_id=sentence.id,
            open_questions={q.id for q in recorded_context.open_questions},
            watch_list={m.id for m in context.misconceptions},
        )

        if self.last_prompt_version in (REPAIR_VERSION, "extract-v4-repair", "extract-v3-repair-3"):
            repairs = []
            for item in raw.get("repairs", []):
                number, evidence = item.get("number"), item.get("evidence")
                if (
                    type(number) is int
                    and 1 <= number <= len(context.prior_premises)
                    and item.get("same_participants") is True
                    and item.get("same_relation") is True
                    and isinstance(evidence, str)
                    and evidence.strip()
                    and evidence in sentence.text
                ):
                    p = context.prior_premises[number - 1]
                    if reverses_source_order(p.proposition, evidence):
                        continue
                    repairs.append(
                        PremiseRepair(
                            earlier=p.sentence.id, premise=p.proposition, evidence=evidence
                        )
                    )
            extraction.repairs = repairs
        if self.last_prompt_version in (PROMPT_VERSION, REPAIR_VERSION):
            open_by_id = {q.id: q for q in recorded_context.open_questions}
            answers = []
            seen_answers = set()
            for item in raw.get("answers", []):
                qid, evidence = item.get("question_id"), item.get("evidence")
                if (
                    isinstance(qid, str)
                    and qid in open_by_id
                    and qid not in seen_answers
                    and item.get("same_subject_and_scope") is True
                    and item.get("answers_requested_info") is True
                    and isinstance(evidence, str)
                    and evidence.strip()
                    and (
                        evidence in sentence.text
                        or any(evidence in block for block in context.code)
                    )
                ):
                    if reverses_source_order(open_by_id[qid].text, evidence):
                        continue
                    seen_answers.add(qid)
                    answers.append(QuestionAnswer(question_id=qid, evidence=evidence))
            extraction.answers = answers
            if answers:
                extraction.questions_closed = list(
                    dict.fromkeys([*extraction.questions_closed, *(a.question_id for a in answers)])
                )
        return extraction


def make_openai_client(llm: dict[str, Any], client: Any | None = None) -> Any | None:
    """Create an OpenAI SDK client unless running in offline mode or given an explicit client."""
    if client is not None or offline():
        return client
    from openai import OpenAI

    return OpenAI(
        api_key=read_api_key(llm.get("api_key_env") or "OPENAI_API_KEY"),
        max_retries=int(llm.get("max_retries", 3)),
        timeout=float(llm.get("timeout_seconds", 60)),
    )


def make_openai_extractor(llm: dict[str, Any], client: Any | None = None) -> OpenAIExtractor:
    """Build the extractor from the ``llm`` config. Without a key it raises :class:`BackendError`
    unless ``BRAINLINT_OFFLINE=1`` (cached responses only)."""
    model = llm.get("model")
    if not model:
        raise BackendError("llm.model is not set")
    offline_only = offline()
    version = offline_version()
    client = make_openai_client(llm, client=client)
    return OpenAIExtractor(
        model=model,
        client=client,
        cache=ResponseCache(),
        usage=Usage(
            model=model, pricing=llm.get("pricing") or {}, prompt_version=version or PROMPT_VERSION
        ),
        reasoning_effort=llm.get("reasoning_effort"),
        store=bool(llm.get("store", False)),
        offline_only=offline_only,
        offline_version=version,
    )
