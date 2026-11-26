"""Обработчик формирования справок (DOCX)."""
import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import FSInputFile

from core import database, llm, reports
from prompts import REPORT_SYSTEM, REPORT_USER

router = Router(name="reports")
logger = logging.getLogger(__name__)

MAX_FACT_CHARS = 900
MAX_CONTEXT_CHARS = 12000


async def generate_summary(obj, facts, theme: str | None) -> str:
    parts: list[str] = []
    total = 0
    for fact in facts:
        block = (
            f"[Факт {fact['id']}] ({fact['category']}) {fact['title']}: "
            f"{fact['content'][:MAX_FACT_CHARS]}"
        )
        total += len(block)
        if total > MAX_CONTEXT_CHARS:
            break
        parts.append(block)
    theme_line = f"Тема справки: {theme}\n" if theme else ""
    user_prompt = REPORT_USER.format(
        name=obj["name"],
        description=(obj["description"] or "не заполнено"),
        theme_line=theme_line,
        context="\n".join(parts),
    )
    return await llm.chat(
        [
            {"role": "system", "content": REPORT_SYSTEM},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )


async def make_report(message, theme: str) -> None:
    obj = database.get_chat_object(message.chat.id)
    if not obj:
        await message.answer(
            "Сначала выберите объект: /select <id или название>. Список объектов: /objects"
        )
        return
    facts = database.list_facts(obj["id"])
    if not facts:
        await message.answer("У объекта пока нет фактов. Сначала добавьте их: /add_fact")
        return
    theme = (theme or "").strip()
    status = await message.answer(
        f"Формирую справку по объекту «{obj['name']}». Это займёт до минуты…"
    )
    summary = None
    note = ""
    try:
        summary = await generate_summary(obj, facts, theme or None)
    except llm.LLMError as exc:
        note = f"\n(Блок «Выводы» не добавлен: {exc})"
        logger.warning("Не удалось сгенерировать выводы: %s", exc)
    path = reports.build_docx(obj, facts, summary=summary, theme=theme or None)
    await message.answer_document(
        FSInputFile(str(path), filename=path.name),
        caption=f"Справка по объекту «{obj['name']}» готова.{note}",
    )
    try:
        await status.delete()
    except Exception:  # noqa: BLE001
        pass


@router.message(Command("spravka"))
async def cmd_spravka(message, command: CommandObject):
    await make_report(message, (command.args or "").strip())


@router.message(F.text == "Справка")
async def btn_spravka(message):
    await make_report(message, "")
