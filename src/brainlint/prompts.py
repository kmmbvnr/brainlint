"""Extraction prompts and the structured-output schema (layer 1, #5).

The model extracts structure; it never judges difficulty (D1). It sees the text read so far as
state (vocabulary, concepts so far, open questions, the misconception watch list, the current
heading, code shown just before, the last sentences read) and the current sentence; never later
text. Change ``PROMPT_VERSION`` whenever the prompt or the schema changes: it is part of the
cache key.
"""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Any

from brainlint.models import Role

if TYPE_CHECKING:
    from brainlint.backends import ExtractionContext
    from brainlint.models import Sentence

PROMPT_VERSION = "extract-v5"
RECENT_SENTENCES = 3
MAX_CODE_CHARS = 2000

_REFERENCE = {
    "type": "object",
    "additionalProperties": False,
    "required": ["concept", "surface", "named"],
    "properties": {
        "concept": {"type": "string"},
        "surface": {"type": "string"},
        "named": {"type": "boolean"},
    },
}

V2_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "role",
        "introduced",
        "used",
        "prerequisites",
        "questions_opened",
        "questions_closed",
        "misconceptions",
        "claims",
    ],
    "properties": {
        "role": {"type": "string", "enum": [r.value for r in Role]},
        "introduced": {"type": "array", "items": _REFERENCE},
        "used": {"type": "array", "items": _REFERENCE},
        "prerequisites": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["concept", "proposition", "stated_in_text"],
                "properties": {
                    "concept": {"type": "string"},
                    "proposition": {"type": "string"},
                    "stated_in_text": {"type": "boolean"},
                },
            },
        },
        "questions_opened": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["text"],
                "properties": {"text": {"type": "string"}},
            },
        },
        "questions_closed": {"type": "array", "items": {"type": "string"}},
        "misconceptions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "relation"],
                "properties": {
                    "id": {"type": "string"},
                    "relation": {"type": "string", "enum": ["contradicts", "addresses"]},
                },
            },
        },
        "claims": {"type": "array", "items": {"type": "string"}},
    },
}

SCHEMA = deepcopy(V2_SCHEMA)
_premise = SCHEMA["properties"]["prerequisites"]["items"]
for _field in ("target", "given"):
    _premise["required"].append(_field)
    _premise["properties"][_field] = {"type": "string"}

V3_SCHEMA = deepcopy(SCHEMA)
REPAIR_VERSION = f"{PROMPT_VERSION}-repair"
REPAIR_SCHEMA = deepcopy(SCHEMA)
REPAIR_SCHEMA["required"].append("repairs")
REPAIR_SCHEMA["properties"]["repairs"] = {
    "type": "array",
    "items": {
        "type": "object",
        "additionalProperties": False,
        "required": ["number", "same_participants", "same_relation", "evidence"],
        "properties": {
            "number": {"type": "integer"},
            "same_participants": {"type": "boolean"},
            "same_relation": {"type": "boolean"},
            "evidence": {"type": "string"},
        },
    },
}
V3_REPAIR_SCHEMA = deepcopy(REPAIR_SCHEMA)
for _schema in (SCHEMA, REPAIR_SCHEMA):
    _schema["required"].append("experiment")
    _schema["properties"]["experiment"] = {
        "anyOf": [
            {"type": "null"},
            {
                "type": "object",
                "additionalProperties": False,
                "required": ["stage", "quote"],
                "properties": {
                    "stage": {
                        "type": "string",
                        "enum": ["evaluation", "method", "observations", "limits", "proposal"],
                    },
                    "quote": {"type": "string"},
                },
            },
        ]
    }
V4_SCHEMA = deepcopy(SCHEMA)
V4_REPAIR_SCHEMA = deepcopy(REPAIR_SCHEMA)
_ANSWER = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "question_id",
        "same_subject_and_scope",
        "answers_requested_info",
        "evidence",
    ],
    "properties": {
        "question_id": {"type": "string"},
        "same_subject_and_scope": {"type": "boolean"},
        "answers_requested_info": {"type": "boolean"},
        "evidence": {"type": "string"},
    },
}
for _schema in (SCHEMA, REPAIR_SCHEMA):
    _schema["required"].append("answers")
    _schema["properties"]["answers"] = {"type": "array", "items": _ANSWER}

REPAIR_INSTRUCTION = (
    "Assess EVERY numbered earlier premise against the current sentence; return one record per "
    "number. The earlier sentence is context, never evidence for itself. Check that all relevant "
    "participants refer to the same objects. Decide if the current sentence, in context, conveys "
    "the whole required relationship with the same direction, roles, conditions and polarity. "
    "Allow paraphrase, inflection and unambiguous ellipsis. A related topic, a hypothetical, "
    "a reversed relation or another owner is insufficient. If both checks pass, quote the exact "
    "continuous current text establishing the relationship; include all necessary clauses. "
    "Otherwise leave evidence empty. Extract any separate missing premise of this step as usual."
)

INFERENCE = {
    "en": "For an unstated prerequisite, quote the target conclusion from the current sentence "
    "in target and the fact from the current sentence or preceding text/claims in given. "
    "Include it only if the given could hold without the conclusion and the proposed premise "
    "explains why the conclusion follows. A topic gloss alone is insufficient. Apply this "
    "test inside transitions too. For a stated premise use empty strings for these quotes.",
    "ru": "Для пропущенной предпосылки процитируй вывод из текущего предложения в target, "
    "а исходный факт из текущего или предыдущего текста либо утверждений в given. "
    "Добавь предпосылку, только если без неё исходный факт допускает другой вывод, а она "
    "объясняет переход. Одного определения темы недостаточно. Проверь и переходы между темами. "
    "Для явно изложенной предпосылки оставь обе строки пустыми.",
}

SYSTEM = {
    "en": """\
You annotate one sentence of an explanatory text for a reading simulator. You get the text read \
so far as state and the CURRENT SENTENCE. You never see later text. Do not judge whether the \
sentence is easy, hard, good or bad, and do not guess what a reader knows: record its structure \
only.

Concepts
- A concept is a term, idea, mechanism or entity the reader must hold in mind. \
Ignore everyday words.
- When the sentence refers to a VOCABULARY concept, use its id, also for synonyms, translations, \
inflected forms and anaphora ("this mechanism", "it"). Otherwise use "new:<id>" with a short \
English snake_case id, and reuse an id from NEW CONCEPTS SO FAR when it is the same concept.
- introduced: concepts this sentence defines or explains (what they are, how they work).
- used: concepts the sentence relies on as already known without explaining them. A concept \
goes in one list only.
- surface: the exact words of the CURRENT SENTENCE that refer to the concept, copied verbatim. \
named: true if they contain the concept's name or an alias, false for pronouns and descriptions \
such as "this mechanism".

Prerequisites: the facts and inferential steps a reader needs in order to follow this sentence, \
above all the step that links a conclusion to its cause after "therefore", "so", "that is why". \
Give the concept id and a short proposition. stated_in_text: true only if CLAIMS READ SO FAR or \
this sentence explicitly says the proposition; false if the reader has to know or infer it. A \
concept being mentioned earlier does not make a step about it stated.

Role, exactly one:
- definition: says what a concept is
- mechanism: explains how something works or why it happens
- example: a concrete instance of something already introduced
- analogy: compares with a familiar situation
- recap: summarises several earlier points
- transition: signposts what comes next
- open_question: raises a question without answering it
- filler: no content (cliché, throat-clearing)
- instruction: a step of a procedure, what the reader or a program does next ("set ...", "the \
client then sends ...")
- claim: a consequence or assertion, often after "therefore"
- motivation: why the topic matters, with concrete content
- paraphrase: restates the previous one or two sentences

Questions
- questions_opened: questions this sentence raises or makes the reader ask (a question, a \
problem stated without its answer). In the first sentence of a section whose heading asks a \
question ("Why ...", "How ..."), include the heading's question unless this sentence answers it. \
Phrase each as a short question.
- questions_closed: ids from OPEN QUESTIONS that this sentence answers.

Misconceptions, for items of the MISCONCEPTION WATCH LIST only: "contradicts" if the sentence \
states or shows something incompatible with the belief without saying the belief is wrong; \
"addresses" if it explicitly corrects the belief or explains the surprise. Leave out items the \
sentence does not touch.

claims: the atomic propositions the sentence asserts, each a short standalone sentence in the \
language of the text with pronouns resolved. Empty for questions and filler.""",
    "ru": """\
Ты размечаешь одно предложение объясняющего текста для симулятора чтения. Ты получаешь \
прочитанный текст в виде состояния и ТЕКУЩЕЕ ПРЕДЛОЖЕНИЕ. Последующий текст ты не видишь. Не \
оценивай, легко ли предложение, трудно, хорошо или плохо, и не гадай, что знает читатель: \
записывай только его структуру. Идентификаторы, роли и названия полей пиши по-английски, как в \
схеме.

Понятия
- Понятие — термин, идея, механизм или сущность, которую читатель должен удерживать в голове. \
Обычные слова не учитывай.
- Если предложение ссылается на понятие из VOCABULARY, используй его id, в том числе для \
синонимов, переводов, падежных форм и анафоры («этот механизм», «она»). Иначе используй \
"new:<id>" с коротким английским snake_case id и повторяй id из NEW CONCEPTS SO FAR, если это \
то же понятие.
- introduced: понятия, которые предложение определяет или объясняет (что это, как работает).
- used: понятия, на которые предложение опирается как на известные, не объясняя их. Понятие \
попадает только в один список.
- surface: точные слова ТЕКУЩЕГО ПРЕДЛОЖЕНИЯ, которые называют понятие, скопированные \
дословно. named: true, если в них есть название понятия или синоним, false для местоимений и \
описаний вроде «этот механизм».

Prerequisites: факты и шаги вывода, которые нужны читателю, чтобы понять это предложение, прежде \
всего шаг, связывающий вывод с причиной после «поэтому», «так что», «вот почему». Укажи id понятия \
и короткое утверждение. stated_in_text: true, только если CLAIMS READ SO FAR или это предложение \
прямо это говорит; false, если читатель должен это знать или додумать. Упоминание понятия раньше \
не делает шаг о нём сказанным.

Role, ровно одна:
- definition: говорит, что такое понятие
- mechanism: объясняет, как что-то работает или почему происходит
- example: конкретный пример уже введённого
- analogy: сравнение со знакомой ситуацией
- recap: подводит итог нескольким прежним пунктам
- transition: сообщает, что будет дальше
- open_question: ставит вопрос, не отвечая на него
- filler: без содержания (штамп, вода)
- instruction: шаг процедуры, что делает читатель или программа дальше («задайте ...», «затем \
клиент отправляет ...»)
- claim: следствие или утверждение, часто после «поэтому»
- motivation: зачем нужна тема, с конкретным содержанием
- paraphrase: пересказ одного-двух предыдущих предложений

Вопросы
- questions_opened: вопросы, которые предложение ставит или заставляет читателя задать (вопрос, \
задача без ответа). В первом предложении раздела, заголовок которого задаёт вопрос («Почему ...», \
«Как ...»), включи вопрос заголовка, если предложение на него не отвечает. Формулируй коротким \
вопросом.
- questions_closed: id из OPEN QUESTIONS, на которые это предложение отвечает.

Misconceptions, только для пунктов MISCONCEPTION WATCH LIST: "contradicts", если предложение \
утверждает или показывает что-то несовместимое с убеждением и не говорит, что оно ошибочно; \
"addresses", если оно прямо исправляет убеждение или объясняет неожиданность. Пункты, которых \
предложение не касается, не включай.

claims: атомарные утверждения предложения, каждое — короткое самостоятельное предложение на \
языке текста с раскрытыми местоимениями. Пусто для вопросов и воды.""",
}


EXPERIMENT = {
    "en": "If this sentence explicitly describes an empirical evaluation, label its aim "
    "(evaluation), actual method, observation, limit on the evidence or future proposal. "
    "Quote the exact current text supporting the label. Otherwise return null for experiment.",
    "ru": "Если предложение прямо описывает эмпирическую проверку, укажи её цель (evaluation), "
    "применённый метод, наблюдение, ограничение данных или план. Процитируй точные слова "
    "текущего предложения, подтверждающие метку. В остальных случаях experiment равен null.",
}

ANSWER = {
    "en": "For each item in OPEN QUESTIONS that this sentence or CODE SHOWN JUST BEFORE THE "
    "CURRENT SENTENCE resolves, add a record to answers with its question_id. Set "
    "same_subject_and_scope to true only if it addresses the same object, participants, "
    "argument order and conditions as the question (a different owner, field or reversed order "
    "is false). Set answers_requested_info to true only if it supplies the specific information "
    "asked for (not merely mentioning the topic, giving an unrelated property, or describing "
    "syntax without a requested runnable command). Copy the exact continuous substring from "
    "CURRENT SENTENCE or CODE SHOWN JUST BEFORE THE CURRENT SENTENCE that supplies the answer "
    "into evidence; leave evidence empty if either check is false.",
    "ru": "Для каждого вопроса из OPEN QUESTIONS, на который отвечает текущее предложение или "
    "CODE SHOWN JUST BEFORE THE CURRENT SENTENCE, добавь запись в answers с его question_id. "
    "Укажи same_subject_and_scope: true, только если речь о том же объекте, участниках, "
    "порядке аргументов и условиях, что и в вопросе (другой объект, поле или обратный порядок "
    "— false). Укажи answers_requested_info: true, только если приведена именно запрошенная "
    "информация (а не просто упомянута тема, другое свойство или описание синтаксиса без "
    "запрошенной команды). Скопируй в evidence точный непрерывный фрагмент ТЕКУЩЕГО "
    "ПРЕДЛОЖЕНИЯ или CODE SHOWN JUST BEFORE THE CURRENT SENTENCE, дающий ответ; если хотя бы "
    "одна проверка false, оставь evidence пустым.",
}


def offline_system(content, version):
    """Reconstruct historical system text solely to compute local cache keys."""
    for suffix in ANSWER.values():
        content = content.removesuffix("\n\n" + suffix)
    if version in ("extract-v4", "extract-v4-repair"):
        return content
    for suffix in EXPERIMENT.values():
        content = content.removesuffix("\n\n" + suffix)
    content = content.replace(
        "must hold in mind.", 'must hold in mind ("event loop", "hash function").'
    )
    content = content.replace(
        "удерживать в голове.", "удерживать в голове («цикл событий», «хеш-функция»)."
    )
    if version == "extract-v2":
        for suffix in INFERENCE.values():
            content = content.removesuffix("\n\n" + suffix)
    return content


def _section(title: str, lines: list[str]) -> str:
    return f"{title}:\n" + ("\n".join(lines) if lines else "(none)")


def build_messages(context: ExtractionContext, sentence: Sentence) -> list[dict[str, str]]:
    """Chat messages for one sentence. Everything in them was read before the sentence."""
    vocabulary = []
    for concept in context.vocabulary:
        line = f"- {concept.id}: {concept.label or concept.id}"
        if concept.aliases:
            line += f" (aliases: {', '.join(concept.aliases)})"
        vocabulary.append(line)
    new = [
        f"- new:{c.id}: {', '.join([c.label, *c.aliases]) or c.id}" for c in context.new_concepts
    ]
    questions = [f"- {q.id}: {q.text}" for q in context.open_questions]
    watch = [f"- {m.id}: {m.text}" for m in context.misconceptions]
    heading = context.heading or "(none)"
    if context.heading and context.section_start:
        heading += (
            "\n[The current sentence is the first one under this heading. If the heading asks a "
            "question, list that question in questions_opened unless the current sentence fully "
            "answers it.]"
        )
    recent = [f"- {s.text}" for s in context.read_so_far[-RECENT_SENTENCES:]]
    claims = [f"- {claim}" for claim in context.claims]
    code = [block[:MAX_CODE_CHARS] for block in context.code]
    user = "\n\n".join(
        [
            f"LANGUAGE: {context.language}",
            _section("VOCABULARY", vocabulary),
            _section("NEW CONCEPTS SO FAR", new),
            _section("OPEN QUESTIONS", questions),
            _section("MISCONCEPTION WATCH LIST", watch),
            f"CURRENT HEADING: {heading}",
            _section("CLAIMS READ SO FAR", claims),
            _section(f"TEXT READ SO FAR (last {RECENT_SENTENCES} sentences)", recent),
            _section("CODE SHOWN JUST BEFORE THE CURRENT SENTENCE", code),
            f"CURRENT SENTENCE:\n{sentence.text}",
        ]
    )
    system = SYSTEM.get(context.language, SYSTEM["en"])
    system += "\n\n" + INFERENCE.get(context.language, INFERENCE["en"])
    system += "\n\n" + EXPERIMENT.get(context.language, EXPERIMENT["en"])
    system += "\n\n" + ANSWER.get(context.language, ANSWER["en"])
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
