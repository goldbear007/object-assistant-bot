# object-assistant-bot

Telegram-бот-ассистент по объектам проекта: хранит базу знаний об объектах, ищет по ней информацию и автоматически формирует справки в формате DOCX. Языковое ядро бота работает на модели GLM (Z.ai) через OpenAI-совместимый API.

## Возможности

- **База знаний об объектах** — объекты, разделы (категории), факты с указанием источника; хранение в SQLite, без внешней БД.
- **Поиск информации** — быстрый лексический поиск по базе (`/find`) и осмысленный ответ языкового ядра с опорой только на факты из базы (`/ask`).
- **Справки (DOCX)** — автоматическая сборка документа со структурой «Общие сведения — Сведения по разделам — Выводы»; раздел «Выводы» готовит языковое ядро (`/spravka`).
- **Права доступа** — добавлять и изменять данные может только администратор (`ADMIN_ID`); поиск и справки доступны всем пользователям бота.

## Архитектура

```
Telegram (aiogram 3)
        |
   handlers/  — обработчики команд и FSM
        |
     core/    — ядро:
       database.py — SQLite-база знаний (объекты, факты)
       search.py   — лексический поиск по фактам
       llm.py      — клиент языкового ядра (GLM, OpenAI-совместимый API)
       reports.py  — генерация справок DOCX (python-docx)
        |
   data/      — knowledge.db (база) и reports/ (готовые справки)
```

Ответы `/ask` и раздел «Выводы» в справке генерируются моделью **строго по фактам из базы**: модель не придумывает данные, а при нехватке сведений прямо сообщает об этом. Сами данные хранятся локально у владельца.

## Безопасность секретов

Токен бота и ключ API **не публикуются в git** — это небезопасно: GitHub автоматически сканирует публичные репозитории и отзывает утёкшие токены, а бота можно угнать за минуты. Секреты хранятся только в локальном файле `.env`, который исключён из git через `.gitignore`. Скрипт `setup.sh` создаёт его интерактивно и ставит права доступа 600.

## Быстрый старт

1. Создайте бота у [@BotFather](https://t.me/BotFather) в Telegram и получите токен.
2. Получите ключ API языковой модели:
   - [Z.ai](https://z.ai) — модель GLM (по умолчанию);
   - либо [BigModel](https://open.bigmodel.cn) (эндпоинт `https://open.bigmodel.cn/api/paas/v4`);
   - либо любой OpenAI-совместимый сервис, включая локальную Ollama (`http://localhost:11434/v1`).
3. Запустите бота:

```bash
git clone https://github.com/goldbear007/object-assistant-bot.git
cd object-assistant-bot
bash setup.sh               # спросит BOT_TOKEN, LLM_API_KEY, ADMIN_ID и создаст .env
pip install -r requirements.txt
python bot.py               # или: docker compose up -d --build
```

Файл `.env` можно создать и вручную: `cp .env.example .env` и заполнить значения.

## Настройка (.env)

| Переменная | Обязательная | По умолчанию | Описание |
| --- | --- | --- | --- |
| `BOT_TOKEN` | да | — | Токен бота от @BotFather |
| `LLM_API_KEY` | да | — | Ключ API языковой модели (для `/ask` и блока «Выводы») |
| `LLM_API_BASE` | нет | `https://api.z.ai/api/paas/v4` | Базовый URL OpenAI-совместимого API |
| `LLM_MODEL` | нет | `glm-4.6` | Имя модели |
| `LLM_TEMPERATURE` | нет | `0.3` | Температура генерации |
| `ADMIN_ID` | нет | `0` | Telegram ID администратора; `0` — редактировать могут все |
| `DATA_DIR` | нет | `./data` | Каталог данных |
| `DB_PATH` | нет | `./data/knowledge.db` | Файл базы SQLite |
| `REPORTS_DIR` | нет | `./data/reports` | Каталог готовых справок |

Примечание: без `LLM_API_KEY` бот всё равно работает — поиск `/find`, ведение базы и сборка справки DOCX (без раздела «Выводы»).

## Команды бота

| Команда | Описание |
| --- | --- |
| `/start`, `/help` | Начало работы, справка по командам |
| `/objects` | Список объектов в базе |
| `/add_object <название> \| <описание>` | Создать объект (и выбрать его) |
| `/select <id или название>` | Выбрать объект для текущего чата |
| `/current` | Показать выбранный объект и статистику |
| `/add_fact` | Добавить факт: раздел, заголовок, содержание (по шагам) |
| `/facts [раздел]` | Список фактов выбранного объекта |
| `/fact <id>` | Показать факт целиком |
| `/delfact <id>` | Удалить факт |
| `/find <запрос>` | Быстрый поиск по базе знаний |
| `/ask <вопрос>` | Ответ языкового ядра на основе фактов объекта |
| `/spravka [тема]` | Сформировать справку DOCX |
| `/cancel` | Отменить текущее действие (например, ввод факта) |

## Запуск на Android-телефоне (Termux)

Бота можно запустить прямо на Android-телефоне через Termux: пошаговая инструкция — [TERMUX.md](TERMUX.md). Скрипт `run_termux.sh` включает wake-lock и автоматически перезапускает бота при сбое. Учтите: бот отвечает, только пока телефон включён и подключён к интернету; для работы 24/7 используйте сервер (следующий раздел).

## Запуск через Docker

```bash
bash setup.sh               # создаст .env (его использует docker compose)
docker compose up -d --build
```

Каталог `data/` монтируется как volume, поэтому база и справки сохраняются между перезапусками.

## Развёртывание на сервере (systemd)

```ini
# /etc/systemd/system/object-assistant-bot.service
[Unit]
Description=Object Assistant Bot
After=network.target

[Service]
WorkingDirectory=/opt/object-assistant-bot
EnvironmentFile=/opt/object-assistant-bot/.env
ExecStart=/opt/object-assistant-bot/.venv/bin/python bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now object-assistant-bot
```

## Структура проекта

```
object-assistant-bot/
├── bot.py               # точка входа (aiogram 3, polling)
├── config.py            # конфигурация из .env
├── setup.sh             # интерактивное создание .env
├── run_termux.sh        # запуск на Android (wake-lock, автоперезапуск)
├── TERMUX.md            # инструкция запуска на телефоне
├── prompts.py           # системные подсказки языкового ядра
├── keyboards.py         # клавиатуры Telegram
├── core/
│   ├── database.py      # SQLite-база знаний
│   ├── llm.py           # клиент языкового ядра (GLM API)
│   ├── search.py        # лексический поиск по фактам
│   └── reports.py       # генерация справок DOCX
├── handlers/
│   ├── common.py        # /start, /help, /cancel, fallback
│   ├── objects.py       # объекты и факты
│   ├── questions.py     # /find, /ask
│   └── reports.py       # /spravka
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── LICENSE
```

## Лицензия

MIT — см. [LICENSE](LICENSE).
