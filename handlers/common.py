"""Общие обработчики: старт, помощь, отмена действия, fallback."""
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext

from keyboards import main_keyboard

router = Router(name="common")

START_TEXT = """Здравствуйте! Я бот-ассистент по объектам вашего проекта.

Умею:
- хранить базу знаний об объектах (объекты, разделы, факты);
- искать информацию по объекту (/find — быстрый поиск, /ask — ответ с пояснением);
- формировать справки в формате DOCX (/spravka).

Первые шаги:
1. /add_object Название объекта | Краткое описание
2. /add_fact — добавить сведения об объекте (по шагам)
3. /spravka — получить готовую справку

Полный список команд: /help"""

HELP_TEXT = """Команды бота

Объекты и данные:
/objects — список объектов
/current — какой объект выбран в этом чате
/select <id или название> — выбрать объект
/add_object <название> | <описание> — создать объект
/add_fact — добавить факт о выбранном объекте (по шагам)
/facts [раздел] — факты выбранного объекта
/fact <id> — показать факт целиком
/delfact <id> — удалить факт

Информация и справки:
/find <запрос> — быстрый поиск по базе знаний
/ask <вопрос> — ответ языкового ядра на основе фактов
/spravka [тема] — сформировать справку в DOCX

/cancel — отменить текущее действие

Примечание: добавлять и изменять данные может только администратор
(ADMIN_ID в настройках), если он задан. Поиск и справки доступны всем."""


def trim_text(text: str, limit: int = 3900) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "
… (сообщение обрезано)"


@router.message(CommandStart())
async def cmd_start(message):
    await message.answer(START_TEXT, reply_markup=main_keyboard())


@router.message(Command("help"))
@router.message(F.text == "Помощь")
async def cmd_help(message):
    await message.answer(HELP_TEXT, reply_markup=main_keyboard())


@router.message(Command("cancel"))
async def cmd_cancel(message, state: FSMContext):
    await state.clear()
    await message.answer("Текущее действие отменено.")


@router.message(F.text)
async def fallback(message):
    await message.answer(
        "Не распознал команду. Используйте /help для списка команд или кнопки меню."
    )
