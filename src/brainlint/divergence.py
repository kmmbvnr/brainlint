"""Author advice for the pattern of final findings across configured readers."""

from __future__ import annotations

DIFFICULTY = {"LOD001", "LOD002", "LOD003", "MEM001", "REF001"}
ADVICE = {
    "shared_difficulty": (
        "Rewrite this step for all readers. Explain the missing connection before proceeding.",
        "Перепишите шаг для всех читателей. Сначала объясните недостающую связь.",
    ),
    "shared_redundancy": (
        "Tighten the passage for all readers and keep the first clear explanation.",
        "Сократите повтор для всех читателей и сохраните первое ясное объяснение.",
    ),
    "lower_bound": (
        "Add a short prerequisite or worked example for {readers}.",
        "Добавьте пояснение или короткий пример для читателей {readers}.",
    ),
    "familiar_window": (
        "Offer {readers} a skip link or make this passage a collapsible note.",
        "Предложите читателям {readers} пропустить отрывок или свернуть его в справку.",
    ),
    "expert_redundancy": (
        "Keep the explanation for {primary}. Give {readers} a skip link or a collapsible note.",
        "Сохраните объяснение для {primary}. Предложите читателям {readers} сворачиваемую справку.",
    ),
    "LOD001": (
        "Split the dense step for {readers}.",
        "Разбейте сложный шаг для читателей {readers}.",
    ),
    "LOD002": (
        "Supply the missing inference for {readers}.",
        "Объясните пропущенный шаг для {readers}.",
    ),
    "LOD003": (
        "Define the term at first use for {readers}.",
        "Определите новый термин для {readers}.",
    ),
    "MEM001": (
        "Remind {readers} what the term means.",
        "Напомните читателям {readers} значение термина.",
    ),
    "REF001": ("Identify the referent for {readers}.", "Уточните для {readers}, о чём идёт речь."),
    "MIS001": (
        "Explain the unexpected result for {readers}.",
        "Объясните неожиданный результат для {readers}.",
    ),
    "QUD001": (
        "State the motivating question for {readers}.",
        "Сначала сформулируйте вопрос для {readers}.",
    ),
    "QUD002": (
        "Answer the open question for {readers}.",
        "Ответьте на открытый вопрос для {readers}.",
    ),
    "QUD003": (
        "Answer an earlier question for {readers} first.",
        "Сначала ответьте для {readers} на предыдущий вопрос.",
    ),
    "RED001": ("Shorten the repetition for {readers}.", "Сократите повтор для {readers}."),
    "RED002": (
        "Move the aside outside the main explanation for {readers}.",
        "Вынесите отступление в примечание для {readers}.",
    ),
}


def advice(rules, step, personas, lang, window_readers):
    affected = [p for p, codes in rules.items() if codes]
    codes = {code for p in affected for code in rules[p]}
    primary = personas.primary
    loads = {p.persona_id: p.load for p in step.personas}
    readers = [p for p in personas.personas if p.id in affected]
    every = len(affected) == len(rules)
    pattern = None
    if every and codes <= DIFFICULTY:
        pattern = "shared_difficulty"
    elif every and codes == {"RED001"}:
        pattern = "shared_redundancy"
    elif primary.id not in affected:
        if codes <= DIFFICULTY and all(
            loads[p.id] > loads[primary.id] or p.load_ceiling < primary.load_ceiling
            for p in readers
        ):
            pattern = "lower_bound"
        elif codes == {"RED001"} and all(
            loads[p.id] < loads[primary.id]
            or p.informativeness_floor > primary.informativeness_floor
            or p.load_ceiling > primary.load_ceiling
            for p in readers
        ):
            pattern = "expert_redundancy"

    def render(key, ids):
        english, russian = ADVICE[key]
        template = russian if lang == "ru" else english
        return template.format(readers=", ".join(ids), primary=primary.id)

    if window_readers:
        window_action = "familiar_window" if primary.id in window_readers else "expert_redundancy"
        actions = [render(window_action, [p for p in affected if p in window_readers])]
        for code in sorted(codes):
            ids = [
                p
                for p in affected
                if code in rules[p] and not (code == "RED001" and p in window_readers)
            ]
            if ids and code in ADVICE:
                actions.append(f"{code}: {render(code, ids)}")
        return " ".join(actions)
    if pattern:
        return render(pattern, affected)
    return " ".join(
        f"{code}: {render(code, [p for p in affected if code in rules[p]])}"
        for code in sorted(codes)
        if code in ADVICE
    )
