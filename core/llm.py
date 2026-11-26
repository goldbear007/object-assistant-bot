"""Клиент языкового ядра: OpenAI-совместимый API (GLM / Z.ai, BigModel, Ollama и др.)."""
import asyncio
import logging

import httpx

from config import LLM_API_BASE, LLM_API_KEY, LLM_MODEL, LLM_TEMPERATURE

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Ошибка обращения к языковой модели."""


async def chat(messages: list[dict], temperature: float | None = None, max_retries: int = 2) -> str:
    """Отправляет сообщения в языковое ядро и возвращает текст ответа."""
    if not LLM_API_KEY:
        raise LLMError(
            "Языковое ядро не настроено: не задан LLM_API_KEY в файле .env (см. .env.example)."
        )
    url = f"{LLM_API_BASE}/chat/completions"
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": LLM_TEMPERATURE if temperature is None else temperature,
        "stream": False,
    }
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"].strip()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            logger.warning("Запрос к LLM не удался (попытка %s/%s): %s", attempt, max_retries, exc)
            if attempt < max_retries:
                await asyncio.sleep(2 * attempt)
    raise LLMError(f"Не удалось получить ответ от языкового ядра: {last_error}")
