"""Incremental evidence for a reader's actions, rationale and missing premises."""

import re
from dataclasses import dataclass, field

from brainlint.models import Role, TaskMapping
from brainlint.repair import grounded_repair


@dataclass
class ProcedureHistory:
    events: list[dict] = field(default_factory=list)
    actions: list[dict] = field(default_factory=list)
    reasons: list[dict] = field(default_factory=list)
    pending: dict = field(default_factory=dict)
    cue: dict | None = None

    example_frame: dict | None = None

    def fence(self, source, start, index):
        if not self.cue or not source.strip().startswith(("```", "~~~")):
            return
        lines = source.splitlines(keepends=True)
        if len(lines) <= 2 or not re.fullmatch(
            r"(?:`{3,}|~{3,})(?:text|plaintext|markdown|md)?", lines[0].strip(), re.I
        ):
            return
        content = "".join(lines[1:-1]).rstrip()
        if not content or all(
            line.lstrip().startswith(("/", "$", ">"))
            for line in content.splitlines()
            if line.strip()
        ):
            return
        offset = start + len(lines[0])
        event = self.cue | {
            "kind": "instruction",
            "stage": "prompt",
            "source": content,
            "text": " ".join(content.split()),
            "start": offset,
            "end": offset + len(content),
            "line": index.position(offset)[0],
            "end_line": index.position(offset + len(content) - 1)[0],
        }
        self.events.append(event)
        self.actions.append(event)
        self.cue = None

    def observe(self, sentence, extraction, state, index, source, previous_claims):
        text = sentence.text
        ids = list(extraction.concept_ids())
        loc = {
            "sentence": sentence.id,
            "section": sentence.section,
            "source": text,
            "start": sentence.span[0],
            "end": sentence.span[1],
            "line": index.position(sentence.span[0])[0],
        }

        def event(kind, **fields):
            item = {**loc, "kind": kind, **fields}
            self.events.append(item)
            return item

        if (
            extraction.claims
            and extraction.role in (Role.MECHANISM, Role.DEFINITION, Role.EXAMPLE, Role.CLAIM)
            and (extraction.role != Role.CLAIM or extraction.introduced)
        ):
            event("explanation", role=extraction.role.value, text=extraction.claims[-1])

        # Only prior evidence can support a link. Retain the original gap when a
        # later sentence explicitly states its premise.
        for key, gap in list(self.pending.items()):
            if gap.get("mapping_question"):
                matched = key == text.strip(" .").casefold()
            else:
                exact = any(c.strip(" .").casefold() == key for c in extraction.claims)
                if extraction.repairs is None:
                    semantic = grounded_repair(gap, text, extraction)
                else:
                    semantic = any(
                        r.earlier == gap["sentence"]
                        and r.premise == gap["premise"]
                        and r.evidence.strip()
                        and r.evidence in text
                        for r in extraction.repairs
                    )
                matched = exact or semantic
            if matched:
                event(
                    "repair", earlier=gap["sentence"], premise=gap["premise"], text=gap["premise"]
                )
                del self.pending[key]
        for pre in extraction.prerequisites:
            premise = pre.proposition.strip()
            if not premise:
                continue
            key = premise.strip(" .").casefold()
            if isinstance(pre, TaskMapping) and pre.candidate_claim:
                key = pre.candidate_claim
            known = pre.prior_level(state) >= 2
            earlier = None if isinstance(pre, TaskMapping) else previous_claims.get(key)
            if pre.stated_in_text or known or earlier:
                support = earlier
                if earlier:
                    basis = "earlier_claim"
                elif pre.stated_in_text:
                    basis = "stated_in_text"
                else:
                    support = state.concepts[pre.concept].operational_at
                    basis = "example_assumption" if support else "configured_prior"
                connection = event(
                    "connection",
                    premise=premise,
                    prior_level=int(state.level(pre.concept)),
                    earlier=earlier.id if earlier else None,
                    stated=pre.stated_in_text,
                    concept=pre.concept,
                    basis=basis,
                )
                if support:
                    a, b = support.span
                    connection["support"] = {
                        "sentence": support.id,
                        "line": index.position(a)[0],
                        "start": a,
                        "end": b,
                        "source": source[a:b] or support.text,
                    }
            elif key not in self.pending:
                prior = state.concepts.get(pre.concept)
                gap = event(
                    "gap",
                    premise=premise,
                    prior_level=int(state.level(pre.concept)),
                    earlier=prior.last_seen if prior else None,
                    text=premise,
                    given=list(extraction.claims),
                )
                if isinstance(pre, TaskMapping):
                    gap["mapping_question"] = True
                self.pending[key] = {**gap, "concept": pre.concept}

        self.cue = None
        # Ignore quoted samples addressed to another actor, including continuation
        # sentences within a quoted list item.
        start_of_line = source.rfind("\n", 0, sentence.span[0]) + 1
        prefix = source[start_of_line : sentence.span[0]] + text
        quoted = re.match(r'^\s*(?:[-*+]\s+)?["“«]', prefix)
        attributed = re.search(r"\b(?:says?|reads?|гласит|говорит)\s*:", text, re.I)
        list_item = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", prefix)
        if not list_item or (
            self.example_frame and self.example_frame["section"] != sentence.section
        ):
            self.example_frame = None
        if extraction.role != Role.INSTRUCTION and (
            extraction.role == Role.EXAMPLE
            or re.search(
                r"\b(?:sample|illustrat\w*|for example|пример\w*|иллюстр\w*)\b", text, re.I
            )
        ):
            self.example_frame = event("example_frame", text=text)
        if extraction.role == Role.INSTRUCTION and (quoted or attributed or self.example_frame):
            event(
                "illustrative_instruction",
                earlier=self.example_frame["sentence"] if self.example_frame else None,
            )
            return
        if extraction.role == Role.INSTRUCTION:
            if text.endswith(":"):
                self.cue = event("prompt_cue", concepts=ids, text=text)
                return
            stage = "action"
            if re.match(r"^(?:when|if|every time|whenever|если|когда|каждый раз)\b", text, re.I):
                stage = "conditional"
            action = event(
                "instruction",
                stage=stage,
                concepts=ids,
                text=text.lstrip("*") if re.match(r"^\*[A-ZА-ЯЁ]", text) else text,
            )
            self.actions.append(action)
        elif self.actions and extraction.claims:
            last = self.actions[-1]
            adjacent = int(sentence.id[1:]) == int(last["sentence"][1:]) + 1
            shared = set(ids).intersection(last["concepts"])
            if (
                adjacent
                and last["section"] == sentence.section
                and (
                    extraction.role == Role.MOTIVATION
                    or (
                        shared
                        and re.search(
                            r"\b(?:want|helps?|prevents?|ensures?|because|so that|"
                            r"чтобы|помогает|позволяет)\b",
                            text,
                            re.I,
                        )
                    )
                )
            ):
                self.reasons.append(
                    event("purpose", earlier=last["sentence"], text=extraction.claims[0])
                )
            elif (
                len(self.actions) > 1
                and extraction.role == Role.MECHANISM
                and re.search(
                    r"\b(?:prompts|steps|directions|инструкции|шаги|подсказки)\b",
                    extraction.claims[-1],
                    re.I,
                )
                and self.reasons
            ):
                # A later explanation refers back to the sequence whose purpose
                # has already been stated; do not attach it to an incidental later step.
                self.reasons.append(
                    event("purpose", earlier=self.reasons[0]["earlier"], text=extraction.claims[-1])
                )
            elif shared and re.search(
                r"\b(?:repeatab\w*|reproducib\w*|повторяем\w*|воспроизводим\w*)\b", text, re.I
            ):
                self.reasons.append(
                    event("purpose", earlier=last["sentence"], text=extraction.claims[-1])
                )

    def compact(self):
        # Merge directions on one printed line for display only; individual
        # instruction and rationale events remain addressable in the history.
        groups = []
        for action in self.actions:
            if (
                groups
                and action["line"] == groups[-1]["line"]
                and len(groups[-1]["text"]) + len(action["text"]) < 255
            ):
                group = groups[-1]
                group["text"] += " " + action["text"]
                group["source"] += " " + action["source"]
                group["sentences"].append(action["sentence"])
                group["end"] = action["end"]
                if action["stage"] == "conditional":
                    group["stage"] = "conditional"
            else:
                groups.append(action | {"sentences": [action["sentence"]]})
        if len(groups) == 1 and not self.reasons and groups[0]["stage"] != "prompt":
            return [], []
        groups.sort(key=lambda g: (g["stage"] not in ("prompt", "conditional"), g["start"]))
        return sorted(groups[:3], key=lambda g: g["start"]), (
            [self.reasons[0], self.reasons[-1]] if len(self.reasons) > 1 else self.reasons
        )
