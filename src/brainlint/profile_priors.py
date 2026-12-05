"""Offline profile observations for the opt-in #265 B/C comparison."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from brainlint.config import ConfigError
from brainlint.models import ConceptState, Mastery, ReaderState, TaskMapping
from brainlint.reader import advance


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    language: Literal["en", "ru"]
    stereotype: str
    goal: str
    misconceptions: tuple[str, ...]
    kind: Literal["term", "proposition"]
    item: str = Field(min_length=1)
    status: Literal["known", "recognized", "unfamiliar", "unresolved", "supported"]
    scope: Literal["general", "local", "uncertain"] | None = None
    quote: str

    @model_validator(mode="after")
    def check_kind(self):
        if self.kind == "term":
            if self.scope is not None or self.status == "supported":
                raise ValueError("invalid term prediction")
        elif self.scope is None or self.status in {"known", "recognized"}:
            raise ValueError("invalid proposition prediction")
        return self

    @property
    def key(self):
        return self.language, self.stereotype, self.goal, self.misconceptions, self.kind, self.item


class CacheFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal[1]
    arm: Literal["B", "C"]
    entries: list[Prediction]


class ProfileCache:
    def __init__(self, data: CacheFile):
        self.arm = data.arm
        self.entries = {p.key: p for p in data.entries}
        if len(self.entries) != len(data.entries):
            raise ConfigError("duplicate profile prior cache key")

    @classmethod
    def load(cls, path):
        try:
            return cls(CacheFile.model_validate_json(Path(path).read_bytes()))
        except (OSError, ValidationError) as error:
            raise ConfigError(f"invalid profile prior cache {path}: {error}") from error

    def lookup(self, persona, language, kind, item):
        beliefs = tuple(m.text for m in persona.misconceptions)
        key = (language, persona.stereotype, persona.goal, beliefs, kind, item)
        p = self.entries.get(key)
        if p is None:
            return {"status": "unavailable"}
        status = p.status
        if status != "unresolved" and (not p.quote.strip() or p.quote not in persona.stereotype):
            status = "unresolved"
        if kind == "proposition" and p.scope != "general":
            status = "unresolved"
        return {"status": status, "quote": p.quote, **({"scope": p.scope} if p.scope else {})}


class ProfileReader(ReaderState):
    # B leaves the ordinary prerequisite decision intact while changing term familiarity.
    ordinary: ReaderState | None = None
    initial_levels: dict[str, Mastery] = Field(default_factory=dict)
    proposition_levels: dict[tuple[str, str], Mastery] = Field(default_factory=dict)
    checked_terms: set[str] = Field(default_factory=set)
    trace: list[dict] = Field(default_factory=list)

    def observe_priors(self, cache, persona, language, extraction, sentence, line, previous_claims):
        loc = {"sentence": sentence.id, "line": line}
        for ref in (*extraction.introduced, *extraction.used):
            cid = ref.concept
            if cid in self.checked_terms or not (ref.named and ref.span and ref.surface):
                continue
            self.checked_terms.add(cid)
            event = {"kind": "term", "item": ref.surface, "concept": cid, **loc}
            if cid in persona.overlay:
                event.update(source="author", level=int(persona.overlay[cid]))
            elif cid in self.concepts and self.concepts[cid].taught:
                event.update(source="text", level=int(self.level(cid)))
            else:
                prediction = cache.lookup(persona, language, "term", ref.surface)
                level = {"known": 2, "recognized": 1, "unfamiliar": 0}.get(prediction["status"])
                event.update(prediction, source="profile", level=level)
                if level is not None:
                    self.initial_levels[cid] = Mastery(level)
                    self.concepts.setdefault(
                        cid, ConceptState(level=Mastery.UNKNOWN)
                    ).level = Mastery(level)
            self.trace.append(event)
        self.proposition_levels.clear()
        for pre in extraction.prerequisites:
            if not pre.proposition or pre.stated_in_text:
                continue
            event = {"kind": "proposition", "item": pre.proposition, "concept": pre.concept, **loc}
            level = Mastery.UNKNOWN
            if self.ordinary is not None:
                level = pre.prior_level(self.ordinary)
                event.update(source="ordinary", status="baseline")
            elif (earlier := previous_claims.get(pre.proposition.strip(" .").casefold())) and (
                earlier.text.strip(" .").casefold() == pre.proposition.strip(" .").casefold()
            ):
                event.update(source="text", status="stated", earlier=earlier.id)
                level = Mastery.OPERATIONAL
            elif not isinstance(pre, TaskMapping):
                prediction = cache.lookup(persona, language, "proposition", pre.proposition)
                event.update(prediction, source="profile")
                if persona.overlay.get(pre.concept) == Mastery.UNKNOWN:
                    event.update(source="author", status="explicit_unknown")
                elif prediction["status"] == "supported":
                    level = Mastery.OPERATIONAL
            else:
                event.update(source="none", status="unresolved")
            self.proposition_levels[pre.concept, pre.proposition] = level
            self.trace.append(event | {"level": int(level)})

    def premise_level(self, pre):
        return self.proposition_levels.get((pre.concept, pre.proposition), Mastery.UNKNOWN)

    def premise_basis(self, pre):
        if self.ordinary is not None:
            return self.ordinary.premise_basis(pre)
        return "profile_proposition", None

    def learn(self, persona, sentence, extraction, end_time, number, line, named_uses):
        before = {cid: self.level(cid) for cid in extraction.concept_ids()}
        if self.ordinary is not None:
            advance(self.ordinary, persona, sentence, extraction, end_time, number, named_uses)
        exposures = advance(self, persona, sentence, extraction, end_time, number, named_uses)
        for cid, previous in before.items():
            if self.level(cid) != previous:
                self.trace.append(
                    dict(
                        kind="learning",
                        concept=cid,
                        source="text",
                        sentence=sentence.id,
                        line=line,
                        level=int(self.level(cid)),
                        previous=int(previous),
                    )
                )
        return exposures
