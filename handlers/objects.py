"""Обработчики: объекты и факты базы знаний."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import can_edit
from core import database
from handlers.common import trim_text

router = Router(name="objects")

DENY_TEXT = "Добавлять и изменять данные может только администратор бота."
NO_OBJECT_TEXT = "Сначала выберите объект: /select <id или название>. Список объектов: /objects"


class AddFact(StatesGroup):
    category = State()
    title = State()
    content = State()


def format_objects_list() -> str:
    rows = database.list_objects()
    if not rows:
        return "Объектов пока нет. Создайте первый: /add_object <название> | <описание>"
    lines = ["Объекты в базе:", ""]
    for row in rows:
        lines.append(f"[{row['id']}] {row['name']} — фактов: {row['fact_count']}")
    lines.append("")
    lines.append("Выбрать объект для этого чата: /select <id или название>")
    return "\n".join(lines)


@router.message(Command("objects"))
@router.message(F.text == "Объекты")
async def cmd_objects(message):
    await message.answer(format_objects_list())


@router.message(Command("add_object"))
async def cmd_add_object(message, command: CommandObject):
    if not can_edit(message.from_user.id):
        await message.answer(DENY_TEXT)
        return
    args = (command.args or "").strip()
    if not args:
        await message.answer("Использование: /add_object <название> | <описание>")
        return
    if "|" in args:
        name, description = args.split("|", 1)
    else:
        name, description = args, ""
    try:
        object_id = database.create_object(name, description)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    database.set_chat_object(message.chat.id, object_id)
    await message.answer(
        f"Объект «{name.strip()}» создан (id {object_id}) и выбран для этого чата.\n"
        "Добавьте сведения: /add_fact"
    )


@router.message(Command("current"))
@router.message(F.text == "Текущий объект")
async def cmd_current(message):
    obj = database.get_chat_object(message.chat.id)
    if not obj:
        await message.answer(NO_OBJECT_TEXT)
        return
    categories = database.list_categories(obj["id"])
    lines = [f"Текущий объект: [{obj['id']}] {obj['name']}"]
    if obj["description"]:
        lines.append(f"Описание: {obj['description']}")
    lines.append(f"Фактов: {obj['fact_count']}; разделов: {len(categories)}")
    if categories:
        lines.append("Разделы: " + ", ".join(categories))
    lines.append("Сформировать справку: /spravka [тема]")
    await message.answer("\n".join(lines))


@router.message(Command("select"))
async def cmd_select(message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg:
        await message.answer("Использование: /select <id или название>")
        return
    obj = database.find_object(arg)
    if not obj:
        await message.answer(f"Объект «{arg}» не найден. Список объектов: /objects")
        return
    database.set_chat_object(message.chat.id, obj["id"])
    await message.answer(
        f"Выбран объект [{obj['id']}] {obj['name']} (фактов: {obj['fact_count']})."
    )


@router.message(Command("add_fact"))
async def cmd_add_fact(message, state: FSMContext):
    if not can_edit(message.from_user.id):
        await message.answer(DENY_TEXT)
        return
    obj = database.get_chat_object(message.chat.id)
    if not obj:
        await message.answer(NO_OBJECT_TEXT)
        return
    await state.set_state(AddFact.category)
    await state.update_data(object_id=obj["id"], object_name=obj["name"])
    await message.answer(
        f"Добавляем факт для объекта «{obj['name']}».\n"
        "Шаг 1/3. Введите раздел (категорию), например: Документы, Финансы, "
        "Техническое состояние.\n"
        "Отправьте «-», чтобы использовать раздел «общее», или /cancel для отмены."
    )


@router.message(StateFilter(AddFact.category), ~F.text.startswith("/"))
async def fact_category(message, state: FSMContext):
    category = message.text.strip()
    if category == "-":
        category = "общее"
    await state.update_data(category=category)
    await state.set_state(AddFact.title)
    await message.answer("Шаг 2/3. Введите краткий заголовок факта (одна строка).")


@router.message(StateFilter(AddFact.title), ~F.text.startswith("/"))
async def fact_title(message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await state.set_state(AddFact.content)
    await message.answer(
        "Шаг 3/3. Введите содержание факта одним сообщением (до 4000 символов)."
    )


@router.message(StateFilter(AddFact.content), ~F.text.startswith("/"))
async def fact_content(message, state: FSMContext):
    data = await state.get_data()
    fact_id = database.add_fact(
        object_id=data["object_id"],
        category=data["category"],
        title=data["title"],
        content=message.text.strip(),
    )
    await state.clear()
    await message.answer(
        f"Факт сохранён (id {fact_id}), объект «{data['object_name']}».\n"
        "Посмотреть факты: /facts"
    )


@router.message(Command("facts"))
async def cmd_facts(message, command: CommandObject):
    obj = database.get_chat_object(message.chat.id)
    if not obj:
        await message.answer(NO_OBJECT_TEXT)
        return
    category = (command.args or "").strip() or None
    facts = database.list_facts(obj["id"])
    if category:
        facts = [f for f in facts if f["category"].lower() == category.lower()]
    if not facts:
        await message.answer("Факты не найдены. Добавить: /add_fact")
        return
    lines = [
        f"Факты объекта «{obj['name']}»"
        + (f", раздел «{category}»" if category else "")
        + ":",
        "",
    ]
    current_category = None
    for fact in facts:
        if fact["category"] != current_category:
            current_category = fact["category"]
            lines.append(f"— {current_category} —")
        source = f" (источник: {fact['source']})" if fact["source"] else ""
        lines.append(f"[{fact['id']}] {fact['title']}{source}")
    lines.append("")
    lines.append("Показать факт: /fact <id>. Удалить: /delfact <id>.")
    await message.answer(trim_text("\n".join(lines)))


@router.message(Command("fact"))
async def cmd_fact(message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await message.answer("Использование: /fact <id>")
        return
    fact = database.get_fact(int(arg))
    if not fact:
        await message.answer(f"Факт {arg} не найден.")
        return
    source = f"\nИсточник: {fact['source']}" if fact["source"] else ""
    await message.answer(
        f"[Факт {fact['id']}] Объект: «{fact['object_name']}»\n"
        f"Раздел: {fact['category']}\n"
        f"Заголовок: {fact['title']}\n"
        f"\n"
        f"{fact['content']}{source}"
    )


@router.message(Command("delfact"))
async def cmd_delfact(message, command: CommandObject):
    if not can_edit(message.from_user.id):
        await message.answer(DENY_TEXT)
        return
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await message.answer("Использование: /delfact <id>")
        return
    fact = database.get_fact(int(arg))
    if not fact:
        await message.answer(f"Факт {arg} не найден.")
        return
    database.delete_fact(int(arg))
    await message.answer(f"Факт {arg} («{fact['title']}») удалён.")
