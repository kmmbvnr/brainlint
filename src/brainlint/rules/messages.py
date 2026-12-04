"""Author-facing messages for per-sentence findings (qa/MESSAGES.md)."""

from __future__ import annotations

EN = {
    "scope_extension": (
        "{q} extends the earlier condition “{c}”{r}. Limit the prediction "
        "to that range or explain what supports extending it."
    ),
    "RED002": "{q} does not help with the goal “{c}”. Move this detail to a separate note.",
    "window": "the passage beginning {q} covers familiar material. Offer it as a collapsible note.",
    "REF001": "{q} points to something the text has not identified. Introduce the referent.",
    "QUD002": "the section leaves {q} unanswered. Give the answer before the section ends.",
    "QUD003": "{q} brings the open count to {n}. Answer “{c}” first.",
    "MIS001": "{q} conflicts with this expectation: {c}. Explain why the observed result differs.",
    "LOD003": "{q} appears without an explanation. Define the term at its first use.",
    "LOD002": "{q} depends on an unstated step: {c}. Supply the missing inference.",
    "QUD001": "{q} explains a mechanism before its purpose. Open with the problem it solves.",
    "MEM001": "{q} points back to {c}{r}. Name the earlier concept here.",
    "LOD001": "{q} brings several concepts together ({c}). Introduce one before the others.",
    "RED001": "{q} adds no new information. Cut the redundant sentence.",
}
RU = {
    "scope_extension": (
        "вывод {q} выходит за условие «{c}»{r}. Ограничьте прогноз указанным "
        "диапазоном или поясните, почему зависимость сохраняется за его пределами."
    ),
    "RED002": "фрагмент {q} уводит от цели «{c}». Вынесите эту деталь в отдельное примечание.",
    "window": "отрывок со слов {q} повторяет знакомое. Оформите его как сворачиваемую справку.",
    "REF001": "по словам {q} нельзя определить предмет. Назовите его при первом упоминании.",
    "QUD002": "к концу раздела вопрос {q} остаётся открытым. Ответьте на него в этом разделе.",
    "QUD003": "вопрос {q} увеличивает число открытых вопросов до {n}. Сначала ответьте на «{c}».",
    "MIS001": "результат {q} расходится с ожиданием «{c}». Объясните причину расхождения.",
    "LOD003": "выражение {q} появляется без объяснения. Определите термин при первом упоминании.",
    "LOD002": "переход {q} опирается на пропущенный шаг: {c}. Поясните связь с выводом.",
    "QUD001": "фрагмент {q} описывает механизм до объяснения цели. Начните с постановки задачи.",
    "MEM001": "за словами {q} нужно вспомнить «{c}»{r}. Назовите это понятие ещё раз.",
    "LOD001": "фрагмент {q} соединяет несколько понятий ({c}). Введите их по очереди.",
    "RED001": "фрагмент {q} не добавляет новой информации. Уберите это предложение.",
}


def message(lang, rule, readers, quote, detail, related, count=0, repair_line=None):
    ru = lang == "ru"
    conjunction = " и " if ru else " and "
    audience = ", ".join(readers[:-1])
    if len(readers) > 2 and not ru:
        audience += ","
    audience = audience + conjunction + readers[-1] if audience else readers[0]
    ref = ", ".join(s.removeprefix("s") for s in related)
    where = (f" (предложение {ref})" if ru else f" (sentence {ref})") if ref else ""
    if rule == "QUD002" and detail:
        quote = detail
    template = (RU if ru else EN)[rule]
    if rule == "LOD002" and repair_line:
        template = (
            "переход {q} опирается на пропущенный шаг: {c}. "
            "Перенесите пояснение из строки {line} перед выводом."
            if ru
            else "{q} depends on a step explained at line {line}: {c}. "
            "Move that explanation before the conclusion."
        )
    if rule == "LOD002" and detail.endswith("?"):
        return (
            f"Вопрос для читателей {audience}: " if ru else f"Question for {audience} readers: "
        ) + detail
    return (f"Для читателей {audience} " if ru else f"For {audience} readers, ") + template.format(
        q=f"«{quote}»" if ru else f"“{quote}”", c=detail, r=where, n=count, line=repair_line
    )


RU_SUMMARIES = {
    "LOD001": "в одном шаге слишком много новых понятий",
    "LOD002": "в объяснении пропущен необходимый шаг",
    "LOD003": "термин появляется без объяснения",
    "MEM001": "без напоминания трудно вспомнить ранее введённое понятие",
    "RED001": "фрагмент повторяет знакомую информацию",
    "RED002": "фрагмент уводит в сторону от цели чтения",
    "MIS001": "в тексте осталось необъяснённое противоречие с ожиданиями читателя",
    "QUD001": "ответ появляется раньше, чем становится понятен вопрос",
    "QUD002": "вопрос остаётся открытым к концу раздела",
    "QUD003": "одновременно остаётся слишком много открытых вопросов",
    "REF001": "неясно, к чему относится ссылка",
}


def replay_message(lang, rule, readers):
    if lang == "ru" and rule.id in RU_SUMMARIES:
        audience = (
            " и ".join([", ".join(readers[:-1]), readers[-1]]) if len(readers) > 1 else readers[0]
        )
        return f"Для читателей {audience} {RU_SUMMARIES[rule.id]}"
    return f"{rule.summary} for {', '.join(readers)}"
