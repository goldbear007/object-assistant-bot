"""Точка входа: запуск Telegram-бота object-assistant-bot."""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand

from config import BOT_TOKEN
from core.database import init_db
from handlers import common, objects, questions, reports


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    if not BOT_TOKEN:
        raise SystemExit(
            "BOT_TOKEN не задан. Скопируйте .env.example в .env и заполните настройки."
        )
    init_db()

    bot = Bot(token=BOT_TOKEN)
    dispatcher = Dispatcher()

    # Порядок важен: обработчики FSM (objects) раньше общих обработчиков.
    dispatcher.include_routers(
        objects.router,
        questions.router,
        reports.router,
        common.router,
    )

    await bot.delete_webhook(drop_pending_updates=True)
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Начало работы"),
            BotCommand(command="help", description="Справка по командам"),
            BotCommand(command="objects", description="Список объектов"),
            BotCommand(command="current", description="Текущий объект"),
            BotCommand(command="select", description="Выбрать объект"),
            BotCommand(command="add_object", description="Создать объект"),
            BotCommand(command="add_fact", description="Добавить факт"),
            BotCommand(command="facts", description="Факты объекта"),
            BotCommand(command="find", description="Поиск по базе"),
            BotCommand(command="ask", description="Вопрос языковому ядру"),
            BotCommand(command="spravka", description="Сформировать справку"),
        ]
    )

    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
