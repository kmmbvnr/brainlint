"""Author-facing messages for per-sentence findings (qa/MESSAGES.md)."""

from __future__ import annotations

EN = {
    "MIS001": "{q} conflicts with this expectation: {c}. Explain why the observed result differs.",
    "LOD003": "{q} appears without an explanation. Define the term at its first use.",
    "LOD002": "{q} depends on an unstated step: {c}. Supply the missing inference.",
    "QUD001": "{q} explains a mechanism before its purpose. Open with the problem it solves.",
    "MEM001": "{q} points back to {c}{r}. Name the earlier concept here.",
    "LOD001": "{q} brings several concepts together ({c}). Introduce one before the others.",
    "RED001": "{q} adds no new information. Cut the redundant sentence.",
}
RU = {
    "MIS001": "результат {q} расходится с ожиданием «{c}». Объясните причину расхождения.",
    "LOD003": "выражение {q} появляется без объяснения. Определите термин при первом упоминании.",
    "LOD002": "переход {q} опирается на пропущенный шаг: {c}. Поясните связь с выводом.",
    "QUD001": "фрагмент {q} описывает механизм до объяснения цели. Начните с постановки задачи.",
    "MEM001": "за словами {q} нужно вспомнить «{c}»{r}. Назовите это понятие ещё раз.",
    "LOD001": "фрагмент {q} соединяет несколько понятий ({c}). Введите их по очереди.",
    "RED001": "фрагмент {q} не добавляет новой информации. Уберите это предложение.",
}


def message(lang, rule, readers, quote, detail, related):
    ru = lang == "ru"
    conjunction = " и " if ru else " and "
    audience = ", ".join(readers[:-1])
    if len(readers) > 2 and not ru:
        audience += ","
    audience = audience + conjunction + readers[-1] if audience else readers[0]
    ref = ", ".join(s.removeprefix("s") for s in related)
    where = (f" (предложение {ref})" if ru else f" (sentence {ref})") if ref else ""
    template = (RU if ru else EN)[rule]
    return (f"Для читателей {audience} " if ru else f"For {audience} readers, ") + template.format(
        q=f"«{quote}»" if ru else f"“{quote}”", c=detail, r=where
    )
