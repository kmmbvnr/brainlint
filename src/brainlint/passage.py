"""Retrospective editorial suggestions for recorded off-goal candidates."""

import re
import shutil
import textwrap

from brainlint.canonical import match_key
from brainlint.diagnostics import LineIndex
from brainlint.models import Role

_SERVICE = re.compile(
    r"\b(?:maint(?:ain|enance)\w*|servic(?:e|ing)\w*|repair\w*|обслуж\w*|ремонт\w*)\b", re.I
)
_CONDITION = re.compile(
    r"\b(?:if|unless|except|only when|provided|however|indicates?|identifies|denotes?|"
    r"если|кроме|только когда|однако|обозначает|указывает)\b",
    re.I,
)
# With only off-goal votes, an unbound claim might still supply a prerequisite.
# Explicit background framing gives additional evidence for treating it as an aside.
_BACKGROUND = re.compile(
    r"\b(?:formerly|historically|прежде|раньше|когда-то|прежн\w*)\b|"
    r"^(?:the|our|their|a|an) (?:[\w-]+ ){1,5}(?:once|used to)\s",
    re.I,
)
_PERMISSION = re.compile(
    r"\b(?:authori[sz]\w*|permits?|permission|requires?|entitles?|valid only|"
    r"разреш\w*|уполномоч\w*|необходим\w*|требуется|да[её]т право)\b",
    re.I,
)
_PROTECTED = {Role.ANALOGY, Role.EXAMPLE, Role.MECHANISM, Role.DEFINITION, Role.INSTRUCTION}
_WORDS = re.compile(r"[^\W\d_]{4,}", re.UNICODE)
_COMMON = set(
    "this that these those then when with from into before after once their every very "
    "этот этой перед после когда чтобы кроме".split()
)


def _terms(step):
    words = set(_WORDS.findall(match_key(step.sentence.text))) - _COMMON
    return {w.removesuffix("ed") if len(w) > 5 else w for w in words}


def _supports_cut(step, following):
    if step.extraction.role == Role.FILLER:
        return True
    if step.extraction.role != Role.CLAIM or following.extraction.role == Role.EXAMPLE:
        return False
    # An example can illustrate a general condition without repeating its vocabulary.
    # For other claims, require positive evidence of an aside before recommending deletion.
    texts = [step.sentence.text, *step.extraction.claims]
    return (
        bool(_BACKGROUND.search(step.sentence.text))
        and not re.search(r"\b(?:is|are|was|were|be|been) used to\b", step.sentence.text, re.I)
        and not any(_PERMISSION.search(t) for t in texts)
        and not step.extraction.prerequisites
    )


def passage_review(result):
    analysis = result.analysis
    index = LineIndex(result.source_text)

    def anchor(step):
        a, b = step.sentence.span
        return {
            "text": result.source_text[a:b],
            "line": index.position(a)[0],
            "start": a,
            "end": b,
            "sentence": step.sentence.id,
        }

    items = []
    for i, step in enumerate(analysis.steps):
        flagged = {
            p.persona_id
            for p in step.personas
            if "RED002" in p.decision.also
            or any(s.rule_id == "RED002" for s in (*p.decision.candidates, *p.decision.signals))
        }
        if not flagged:
            continue
        earlier = analysis.steps[:i]
        later = analysis.steps[i + 1 :]
        before = next((s for s in reversed(earlier) if s.extraction.role == Role.INSTRUCTION), None)
        resume = next((s for s in later if s.extraction.role == Role.INSTRUCTION), None)
        if not before or not resume:
            continue  # The evidence supplies no identifiable main task on both sides.
        task_terms = _terms(before) & _terms(resume)
        resumed_concepts = set(before.extraction.concept_ids()) & set(
            resume.extraction.concept_ids()
        )
        if not task_terms and not resumed_concepts:
            continue
        concepts = set(step.extraction.concept_ids())
        introduced = {r.concept for r in step.extraction.introduced}
        # Only new terms discriminate this detail from the surrounding task.
        # A word already present in the task (such as the department name)
        # is weaker evidence than a marker first introduced by the aside.
        prior_task_terms = set().union(
            *(_terms(s) for s in earlier if s.extraction.role == Role.INSTRUCTION)
        )
        distinctive = _terms(step) - prior_task_terms
        dependency = next(
            (
                s
                for s in later
                if introduced.intersection(s.extraction.concept_ids())
                or distinctive.intersection(_terms(s))
                or any(pre.concept in concepts for pre in s.extraction.prerequisites)
            ),
            None,
        )
        prior_use = concepts & set(before.extraction.concept_ids())
        service = _SERVICE.search(step.sentence.text)
        purpose = re.match(r"^(?:For|Для) ([^.,:;]{3,80})[,;:]", step.sentence.text, re.I)
        protected = step.extraction.role in _PROTECTED or _CONDITION.search(step.sentence.text)
        for reader in analysis.personas.personas:
            if reader.id not in flagged:
                continue
            if dependency:
                reason = (
                    "Later text returns to this detail.",
                    "Далее текст возвращается к этой детали.",
                )
                action = "keep"
            elif protected or prior_use or (task_terms & _terms(step)):
                reason = (
                    "This passage explains or qualifies the task.",
                    "Фрагмент поясняет задачу или условия её выполнения.",
                )
                action = "keep"
            elif service or purpose:
                relevant = (service and _SERVICE.search(reader.goal)) or (
                    purpose
                    and set(match_key(purpose[1]).split()) & set(match_key(reader.goal).split())
                )
                action = "shorten" if relevant else "note"
                reason = (
                    (
                        "This detail serves the reader’s goal before the main task resumes.",
                        "Эта деталь нужна читателю для его цели.",
                    )
                    if relevant
                    else (
                        "A note preserves the detail while the reader continues the task.",
                        "Примечание сохранит деталь, а читатель сможет продолжить задачу.",
                    )
                )
            elif len(flagged) == len(step.personas) and _supports_cut(step, later[0]):
                action = "cut"
                reason = (
                    "All reader profiles flagged this aside; no later use was identified.",
                    "Все профили отметили отступление. Дальнейшего применения не найдено.",
                )
            else:
                continue
            items.append(
                {
                    "reader": reader.id,
                    "goal": reader.goal,
                    "action": action,
                    "reason": reason[result.summary["lang"] == "ru"],
                    "thought": anchor(step),
                    "before": anchor(before),
                    "return": anchor(resume),
                    "later_use": anchor(dependency) if dependency else None,
                }
            )
    return items


_ACTIONS = {
    "keep": ("Keep this passage", "Сохранить фрагмент"),
    "note": ("Move this detail to a note", "Вынести подробности в примечание"),
    "shorten": ("Shorten this detail inline", "Сократить подробности на месте"),
    "cut": ("Consider cutting this aside", "Рассмотреть удаление отступления"),
}


def review_status(result, config, decider):
    if not config.rule("RED002").enabled:
        if any("RED002" in p.rule_ids for s in result.analysis.steps for p in s.personas):
            return "supplied_signals"
        return "disabled"
    backend = getattr(decider, "goal", None)
    answers = [
        answer
        for response in (backend.responses.values() if backend else ())
        for answer in response.get("answers", [])
        if answer.get("name", "").endswith("_RED002")
    ]
    if not answers:
        return "no_evidence"
    if any(a.get("type") == "refusal" for a in answers):
        return "partial"
    return "evaluated"


_STATUS = {
    "disabled": (
        "Relevance was not evaluated. Enable rules.RED002.enabled in a reader config and "
        "pass --config FILE. Use recorded decisions for an offline check; a live check "
        "can add paid requests.",
        "Релевантность не проверялась. Включите rules.RED002.enabled в настройках "
        "читателя и укажите --config FILE. Для проверки без сети нужны записанные "
        "решения. Онлайн-проверка может потребовать платных запросов.",
    ),
    "no_evidence": (
        "No relevance decisions were available. Set a reader goal and use a recording "
        "that includes RED002 decisions.",
        "Нет решений о релевантности. Задайте цель читателя и используйте запись с "
        "решениями RED002.",
    ),
    "partial": (
        "Some relevance decisions were unavailable.",
        "Часть решений о релевантности недоступна.",
    ),
    "supplied_signals": (
        "Using supplied RED002 findings.",
        "Используются заданные замечания RED002.",
    ),
}


def format_passage_review(results):
    width = min(92, shutil.get_terminal_size().columns)
    lines = []
    for result in results:
        ru = result.summary["lang"] == "ru"
        lines.append(("Редакторский разбор" if ru else "Passage review") + " — " + result.path)
        items = result.summary["passage_review"]
        status = result.summary["passage_review_status"]
        if status in _STATUS:
            lines.append(_STATUS[status][ru])
        if not items and status == "evaluated":
            lines.append("Нет предложений по правке." if ru else "No passage edits suggested.")
        for item in items:
            lines.extend(
                [
                    "",
                    f"{item['reader']} — {item['goal']}",
                    _ACTIONS[item["action"]][ru],
                    item["reason"],
                ]
            )
            for key, en, russian in (
                ("thought", "Passage", "Фрагмент"),
                ("before", "Earlier task", "Исходная задача"),
                ("return", "Task resumes", "Возврат к задаче"),
                ("later_use", "Later use", "Дальнейшее применение"),
            ):
                if ref := item[key]:
                    unit = "стр." if ru else "line"
                    lines.append(f"  {russian if ru else en} ({unit} {ref['line']}): {ref['text']}")
    return "\n".join(part for line in lines for part in textwrap.wrap(line, width) or [""]) + "\n"
