#!/usr/bin/env bash
# Запуск бота на Android (Termux) с wake-lock и автоперезапуском.
set -u
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  echo "Файл .env не найден. Сначала выполните: bash setup.sh"
  exit 1
fi

# Wake-lock: Android не будет «усыплять» Termux.
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock

echo "Запуск object-assistant-bot. Остановка: Ctrl+C, затем Ctrl+C во время паузы."

while true; do
  python bot.py
  echo "Бот остановлен. Перезапуск через 5 секунд (Ctrl+C — выйти)…"
  sleep 5
done
