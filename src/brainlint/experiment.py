"""Find explicit evaluation evidence in an extraction without inferring a verdict."""

import re
from dataclasses import dataclass, field

from brainlint.models import Role

_AIM = re.compile(
    r"\b(?:see|test(?:ed)?|check(?:ed)?|measur(?:e|ed)|investigat(?:e|ed)|find out) "
    r"(?:whether|if|how)|\b(?:our|the) question (?:was|is) whether|\bвопрос.{0,24} ли\b|"
    r"\b(?:experiment|trial) (?:asked|tested|investigated)|"
    r"(?:проверить|проверили|выяснить|выяснили|измерить|исследовали)[,:]?\s+"
    r"(?:можно|ли|как|помо|смож|буд|сниз|влия|насколько)|\bэксперимент.{0,28} ли\b",
    re.I,
)
_METHOD = re.compile(
    r"\b(?:trials?|test\s*cases?|tested|measured|compared|recorded|samples?|"
    r"измерили|сравнили|проверили|испытани\w*|замер\w*|образц\w*)\b",
    re.I,
)
_OBSERVED = re.compile(
    r"\b(?:we (?:found|observed|obtained)|results? (?:showed|was|were)|"
    r"range[ds]? from|stabili[sz]\w*|succeeded|usable|yielded|fell from|rose from|"
    r"получили|обнаружили|наблюдали|результат\w* показал\w*|снизил\w*|вырос\w*)\b",
    re.I,
)
_LIMIT = re.compile(
    r"\b(?:too early|inconclusive|unclear whether|insufficient|could not (?:tell|determine)|"
    r"non[- ]deterministic|varied|varies|not enough|cannot conclude|"
    r"рано (?:говорить|утверждать)|недостаточ\w*|не удалось|варьиру\w*|неясно|"
    r"неоднознач\w*|разброс)\b",
    re.I,
)
_PLAN = re.compile(
    r"\b(?:plan(?:s|ned)? to|planning to|thinking about|"
    r"we will|we intend|expect to|"
    r"планиру\w*|собира\w*|намерен\w*)\b",
    re.I,
)
_FUTURE_SECTION = re.compile(r"future work|next steps|дальнейш\w* (?:работ\w*|план\w*)|планы", re.I)


@dataclass
class ExperimentState:
    events: list[dict] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)
    stages: list[dict] = field(default_factory=list)
    pending_method: list[dict] = field(default_factory=list)

    def observe(self, sentence, extraction, reader, line, heading):
        text = sentence.text
        new_aim = not self.evidence and int(sentence.id[1:]) <= 5 and _AIM.search(text)
        if not new_aim and not self.evidence:
            return
        item = {
            "text": text.replace("**", ""),
            "source": text,
            "sentence": sentence.id,
            "start": sentence.span[0],
            "end": sentence.span[1],
            "line": line,
            "prior_levels": {cid: int(reader.level(cid)) for cid in extraction.concept_ids()},
        }
        if new_aim:
            kind = "evaluation"
        elif not extraction.claims:
            return
        elif (
            _FUTURE_SECTION.search(heading)
            or _PLAN.search(text)
            or re.search(
                r"\b(?:might|would|may|could(?! not (?:tell|determine))|возможно|мог\w* бы)\b",
                text,
                re.I,
            )
        ):
            kind = "proposal"
        elif _LIMIT.search(text):
            kind = "limits"
        elif extraction.role in (Role.CLAIM, Role.MECHANISM, Role.EXAMPLE):
            marked_stage = re.match(r"^\*\*[^*]{1,48}:\*\*", text)
            continues = self.stages and self.stages[-1]["line"] + 1 == line
            if _OBSERVED.search(text):
                kind = "observations"
                item["text"] = extraction.claims[-1]
            elif _METHOD.search(text) or (marked_stage and continues):
                kind = "method"
                if marked_stage:
                    self.stages.append(item)
            else:
                return
        else:
            return
        if not new_aim:
            item["evaluation_at"] = self.evidence["evaluation"][0]["sentence"]
        if kind in ("observations", "limits"):
            item["methods_read"] = [m["sentence"] for m in self.evidence.get("method", [])]
            if not item["methods_read"]:
                self.pending_method.append(item)
        self.evidence.setdefault(kind, []).append(item)
        self.events.append({"kind": kind, **item})
        if kind == "method" and self.pending_method:
            # Later methods add context, without retroactively claiming the earlier
            # outcome was supported when first read.
            self.events.append(
                {
                    **item,
                    "kind": "later_method_context",
                    "earlier": [e["sentence"] for e in self.pending_method],
                }
            )
            self.pending_method.clear()

    def compact(self):
        if not self.evidence.get("method") or not (
            self.evidence.get("observations") or self.evidence.get("limits")
        ):
            return {}
        return {
            "evaluation": self.evidence["evaluation"][:1],
            "method": self.stages[:3] if len(self.stages) > 1 else self.evidence["method"][:2],
            "observations": self.evidence.get("observations", [])[:2],
            "limits": self.evidence.get("limits", [])[:2],
        }
