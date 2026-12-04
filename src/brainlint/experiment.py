"""Find explicit evaluation evidence in an extraction without inferring a verdict."""

import re

from brainlint.models import Role

_AIM = re.compile(
    r"\b(?:see|test(?:ed)?|check(?:ed)?|measur(?:e|ed)|investigat(?:e|ed)|find out) "
    r"(?:whether|if|how)|\b(?:experiment|trial) (?:asked|tested|investigated)|"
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


def experiment_evidence(steps, sections, locations):
    """Require an opening evaluation aim, a method and a reported result or limitation."""
    aim = next((s for s in steps[:5] if _AIM.search(s.sentence.text)), None)
    if aim is None:
        return {}
    future = {s.id for s in sections if _FUTURE_SECTION.search(s.title or "")}
    methods, stages, observations, limits = [], [], [], []

    def evidence(step):
        sentence = step.sentence
        return {
            "text": sentence.text.replace("**", ""),
            "source": sentence.text,
            **locations[sentence.id],
        }

    for step in steps[steps.index(aim) + 1 :]:
        sentence, extraction = step.sentence, step.extraction
        text = sentence.text
        if sentence.section in future or _PLAN.search(text) or not extraction.claims:
            continue
        item = evidence(step)
        if _LIMIT.search(text):
            limits.append(item)
        elif extraction.role in (Role.CLAIM, Role.MECHANISM, Role.EXAMPLE) and not re.search(
            r"\b(?:might|could|would|may|возможно|мог\w* бы)\b", text, re.I
        ):
            if _OBSERVED.search(text):
                observations.append(item | {"text": extraction.claims[-1]})
            elif _METHOD.search(text):
                methods.append(item)
        # A sequence of labeled stages can elaborate a measured test. Require
        # method evidence in the same sequence before using its other labels.
        if re.match(r"^\*\*[^*]{1,48}:\*\*", text):
            stages.append(item)
    if not methods or not (observations or limits):
        return {}
    selected_method = methods[:2]
    for i, stage in enumerate(stages):
        if stage not in methods:
            continue
        sequence = [stage]
        for other in stages[i + 1 :]:
            if other["line"] != sequence[-1]["line"] + 1:
                break
            sequence.append(other)
        if len(sequence) > 1:
            selected_method = sequence[:3]
            break
    return {
        "evaluation": [evidence(aim)],
        "method": selected_method,
        "observations": observations[:2],
        "limits": limits[:2],
    }
