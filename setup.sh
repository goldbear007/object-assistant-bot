#!/usr/bin/env bash
# Интерактивная настройка .env для object-assistant-bot.
# Секреты сохраняются ТОЛЬКО в локальный файл .env, который не публикуется в git.
set -euo pipefail
cd "$(dirname "$0")"

if [ -f .env ]; then
  echo "Файл .env уже существует. Отредактируйте его вручную: nano .env"
  exit 0
fi

cp .env.example .env

read -r -p "BOT_TOKEN (токен от @BotFather): " BOT_TOKEN
read -r -p "LLM_API_KEY (ключ API Z.ai / BigModel): " LLM_API_KEY
read -r -p "ADMIN_ID (ваш Telegram ID, 0 = разрешить всем): " ADMIN_ID

if [ -z "${BOT_TOKEN}" ] || [ -z "${LLM_API_KEY}" ]; then
  echo "Внимание: BOT_TOKEN или LLM_API_KEY пусты — бот не запустится. Заполните .env вручную."
fi

BOT_TOKEN="$BOT_TOKEN" LLM_API_KEY="$LLM_API_KEY" ADMIN_ID="${ADMIN_ID:-0}" python3 - <<'PY'
import os
from pathlib import Path

path = Path(".env")
values = {
    "BOT_TOKEN": os.environ.get("BOT_TOKEN", ""),
    "LLM_API_KEY": os.environ.get("LLM_API_KEY", ""),
    "ADMIN_ID": os.environ.get("ADMIN_ID", "0") or "0",
}
out = []
for line in path.read_text(encoding="utf-8").splitlines():
    key = line.split("=", 1)[0].strip()
    out.append(f"{key}={values[key]}" if key in values else line)
path.write_text("\n".join(out) + "\n", encoding="utf-8")
PY

chmod 600 .env
echo ""
echo "Готово: .env создан (права доступа 600). Секреты не попадут в git — файл в .gitignore."
echo "Запуск: python bot.py   или   docker compose up -d --build"
