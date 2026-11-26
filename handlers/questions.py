"""Обработчики поиска и вопросов к языковому ядру."""
import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject

from core import database, llm, search
from handlers.common import trim_text
from prompts import ANSWER_SYSTEM, ANSWER_USER

router = Router(name="questions")
logger = logging.getLogger(__name__)

MAX_CONTEXT_FACTS = 12
MAX_FACT_CHARS = 1200
MAX_ANSWER_CHARS = 3500


def build_context(facts) -> str:
    lines = []
    for fact in facts:
        content = fact["content"][:MAX_FACT_CHARS]
        prefix = ""
        if "object_name" in fact.keys() and fact["object_name"]:
            prefix = f"«{fact['object_name']}». "
        lines.append(f"[Факт {fact['id']}] {prefix}({fact['category']}) {fact['title']}: {content}")
    return "\n".join(lines)


@router.message(Command("find"))
async def cmd_find(message, command: CommandObject):
    query = (command.args or "").strip()
    if not query:
        await message.answer("Использование: /find <что искать>")
        return
    obj = database.get_chat_object(message.chat.id)
    if obj:
        facts = search.keyword_search(obj["id"], query, limit=15)
        scope_line = f"Поиск по объекту «{obj['name']}»"
    else:
        facts = search.keyword_search_all(query, limit=15)
        scope_line = "Поиск по всем объектам"
    if not facts:
        await message.answer(
            f"{scope_line} по запросу «{query}»: ничего не найдено.\n"
            "Попробуйте другие слова или добавьте факты (/add_fact)."
        )
        return
    lines = [f"{scope_line} по запросу «{query}»:", ""]
    for fact in facts:
        obj_name = fact["object_name"] if "object_name" in fact.keys() else ""
        prefix = f"[{obj_name}] " if obj_name else ""
        excerpt = fact["content"][:200].replace("\n", " ")
        lines.append(f"{prefix}[{fact['id']}] ({fact['category']}) {fact['title']}")
        lines.append(f"    {excerpt}…")
    await message.answer(trim_text("\n".join(lines)))


@router.message(Command("ask"))
async def cmd_ask(message, command: CommandObject):
    query = (command.args or "").strip()
    if not query:
        await message.answer("Использование: /ask <вопрос>")
        return
    obj = database.get_chat_object(message.chat.id)
    if obj:
        facts = search.keyword_search(obj["id"], query, limit=MAX_CONTEXT_FACTS)
        scope = obj["name"]
    else:
        facts = search.keyword_search_all(query, limit=MAX_CONTEXT_FACTS)
        scope = "все объекты"
    if not facts:
        await message.answer(
            "В базе не нашлось фактов по этому вопросу.\n"
            "Добавьте информацию (/add_fact) и попробуйте снова, либо уточните запрос."
        )
        return
    status = await message.answer("Ищу информацию в базе и готовлю ответ…")
    try:
        answer = await llm.chat(
            [
                {"role": "system", "content": ANSWER_SYSTEM},
                {
                    "role": "user",
                    "content": ANSWER_USER.format(
                        scope=scope, query=query, context=build_context(facts)
                    ),
                },
            ]
        )
    except llm.LLMError as exc:
        await status.edit_text(str(exc))
        return
    sources = "\n".join(f"- [Факт {fact['id']}] {fact['title']}" for fact in facts)
    text = f"{answer[:MAX_ANSWER_CHARS]}\n\nИспользованные факты:\n{sources}"
    await status.edit_text(trim_text(text))
