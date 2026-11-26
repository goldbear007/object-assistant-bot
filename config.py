"""Конфигурация бота: переменные окружения и пути к данным."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()
LLM_API_KEY: str = os.getenv("LLM_API_KEY", "").strip()
LLM_API_BASE: str = os.getenv("LLM_API_BASE", "https://api.z.ai/api/paas/v4").rstrip("/")
LLM_MODEL: str = os.getenv("LLM_MODEL", "glm-4.6")
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))

ADMIN_ID: int = int(os.getenv("ADMIN_ID", "0") or 0)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "knowledge.db")))
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", str(DATA_DIR / "reports")))

DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def can_edit(user_id: int) -> bool:
    """True, если пользователь может добавлять и изменять данные."""
    return ADMIN_ID == 0 or user_id == ADMIN_ID
