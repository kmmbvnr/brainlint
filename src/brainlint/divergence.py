"""Author advice for the pattern of final findings across configured readers."""

from __future__ import annotations

from brainlint.rules.messages import message as evidence_message

ADVICE = {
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


def _edit_object(rule, item):
    """Equality here means the same edit can address the cited evidence."""
    if rule == "LOD003":
        return item.get("object_id") or None
    if rule == "LOD002":
        if item.get("object_id") and item.get("detail"):
            return item["object_id"], " ".join(item["detail"].casefold().split())
        return None
    return (
        item["quote"],
        item["detail"],
        tuple(item.get("concepts", ())),
        tuple(item["related"]),
        item.get("count", 0),
    )


def advice(diagnostics, personas, lang):
    primary = personas.primary
    ru = lang == "ru"
    actions = []
    for diagnostic in diagnostics:
        rule = diagnostic.rule_id
        readers = diagnostic.metrics.get("personas", personas.ids)
        audience = ", ".join(readers)
        if diagnostic.metrics.get("variant") == "window" and rule == "RED001":
            key = "familiar_window" if primary.id in readers else "expert_redundancy"
            actions.append(ADVICE[key][int(ru)].format(readers=audience, primary=primary.id))
            continue

        evidence = diagnostic.metrics.get("evidence", {})
        groups = {}
        uncertain = {}
        for reader in readers:
            items = evidence.get(reader, [])
            if not items:
                uncertain.setdefault("", []).append(reader)
            for item in items:
                obj = _edit_object(rule, item)
                if obj is None:
                    uncertain.setdefault(item["quote"], []).append(reader)
                    continue
                ids, _ = groups.setdefault(obj, ([], item))
                if reader not in ids:
                    ids.append(reader)

        for ids, item in groups.values():
            audience = ", ".join(ids)
            if rule == "LOD002":
                premise = item["detail"]
                action = (
                    f"Объясните читателям {audience} недостающую предпосылку: {premise}."
                    if ru
                    else f"Before the conclusion, explain this premise for {audience}: {premise}."
                )
            elif (
                rule == "LOD003"
                and primary.id in ids
                and (
                    item["object_id"] not in primary.overlay
                    or primary.overlay[item["object_id"]] >= 2
                )
            ):
                # For out-of-overlay concepts the rule cannot establish primary-reader ignorance.
                term = item["quote"]
                action = (
                    f"Проверьте по профилю {primary.id}, нужно ли объяснять "
                    f"«{term}» для {audience}."
                    if ru
                    else f"Check {primary.id}’s background before adding a gloss of "
                    f"“{term}” for {audience}."
                )
            elif rule == "RED001" and primary.id not in readers:
                action = ADVICE["expert_redundancy"][int(ru)].format(
                    readers=audience, primary=primary.id
                )
                action = f"«{item['quote']}» — {action}"
            else:
                action = evidence_message(
                    lang,
                    rule,
                    ids,
                    item["quote"],
                    item["detail"],
                    item["related"],
                    item.get("count", 0),
                )
            actions.append(f"{rule}: {action}")
        for quote, ids in uncertain.items():
            if rule not in ADVICE:
                continue
            audience = ", ".join(dict.fromkeys(ids))
            cited = f" «{quote}»" if quote else ""
            prompt = (
                f"Проверьте основание{cited} для {audience}. Если оно подтвердится: "
                if ru
                else f"Check the evidence{cited} for {audience}. If confirmed: "
            )
            key = "expert_redundancy" if rule == "RED001" and primary.id not in readers else rule
            action = ADVICE[key][int(ru)].format(readers=audience, primary=primary.id)
            actions.append(f"{rule}: {prompt}{action}")
    return " ".join(actions)
