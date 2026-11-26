"""Клавиатуры бота."""
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Объекты"), KeyboardButton(text="Текущий объект")],
            [KeyboardButton(text="Справка"), KeyboardButton(text="Помощь")],
        ],
        resize_keyboard=True,
    )
