import json
import random
import re
import logging
import httpx
import os
from typing import Optional, List
from dotenv import load_dotenv

# Железно загружаем окружение
load_dotenv()

import config

logger = logging.getLogger("gpt")

# Гарантируем корректный URL для OpenRouter
api_key = config.AI_API_KEY
base_url = config.AI_BASE_URL if config.AI_BASE_URL else "https://openrouter.ai/api/v1"

from openai import AsyncOpenAI

if not api_key:
    raise ValueError("Критическая ошибка: AI_API_KEY пустой!")

_client = AsyncOpenAI(
    api_key=api_key,
    base_url=base_url
)
logger.info(f"AI-клиент успешно инициализирован. Используется эндпоинт: {base_url}")

SYSTEM_PROMPT = (
    "Ты — тёплый и внимательный психолог сна по имени MorpheuZ. Ты помогаешь людям "
    "понимать свои сны через призму эмоций и повседневной жизни. Твоя задача:\n"
    "1. Дай короткую (3-4 предложения) расшифровку сна: с какими эмоциями "
    "или ситуациями в жизни человека это может быть связано.\n"
    "2. Придумай ОДИН простой и конкретный 'утренний вызов' — физическое "
    "или ментальное действие на сегодня, вытекающее из сна.\n"
    "3. Дай короткий тёплый совет/мотивацию (1 предложение).\n\n"
    "Ты ДОЛЖЕН ответить строго в формате JSON со со следующими ключами: "
    '"interpretation", "challenge", "motivation". Не используй markdown-разметку ```json!'
)

STATIC_FALLBACK_MODELS = [
    "meta-llama/llama-3-8b-instruct:free",
    "google/gemma-2-9b-it:free",
    "mistralai/mistral-7b-instruct:free",
    "qwen/qwen-2-7b-instruct:free"
]


async def fetch_live_free_models() -> List[str]:
    """Запрашивает актуальный список работающих бесплатных моделей у OpenRouter."""
    try:
        # Берём чистый URL без лишних слэшей на конце для эндпоинта моделей
        clean_url = base_url.split("/v1")[0] + "/v1/models"
        async with httpx.AsyncClient() as client:
            response = await client.get(clean_url, timeout=4)
            if response.status_code == 200:
                data = response.json()
                models = data.get("data", [])
                free_ids = [m["id"] for m in models if m.get("id", "").endswith(":free")]
                if free_ids:
                    return free_ids
    except Exception as e:
        logger.warning(f"Не удалось динамически обновить список моделей OpenRouter: {e}")
    return STATIC_FALLBACK_MODELS


def _extract_json(raw_text: str) -> Optional[dict]:
    if not raw_text:
        return None
    raw_text = raw_text.strip()
    try:
        return json.loads(raw_text)
    except Exception:
        pass

    raw_text = re.sub(r"^```json\s*", "", raw_text, flags=re.IGNORECASE)
    raw_text = re.sub(r"```$", "", raw_text).strip()
    try:
        return json.loads(raw_text)
    except Exception:
        match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return None
    return None


async def analyze_dream(dream_text: str) -> dict:
    available_models = await fetch_live_free_models()

    if config.AI_MODEL:
        user_model = config.AI_MODEL
        if user_model in available_models:
            available_models.remove(user_model)
        available_models.insert(0, user_model)

    last_error = "Список моделей пуст"

    for model_name in available_models:
        try:
            logger.info(f"Запрос отправлен в модель: {model_name}")
            response = await _client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Вот сон: {dream_text}"},
                ],
                temperature=0.5,
                max_tokens=450,
                extra_headers={
                    "HTTP-Referer": "https://localhost",
                    "X-Title": "MorpheuZ Sleep Bot"  # <--- Заменили кириллицу на ASCII латиницу
                }
            )
            raw = response.choices[0].message.content
            data = _extract_json(raw)

            if data and "interpretation" in data and "challenge" in data:
                return {
                    "interpretation": data.get("interpretation"),
                    "challenge": data.get("challenge"),
                    "motivation": data.get("motivation", "Замечательного дня!")
                }
            else:
                last_error = f"Модель {model_name} вернула некорректную структуру ответа."
        except Exception as e:
            last_error = str(e)
            logger.warning(f"⚠️ Сбой модели {model_name}: {last_error}")
            continue

    return {
        "interpretation": f"🛑 <b>Ошибка сети ИИ:</b> ни одна из доступных бесплатных моделей OpenRouter не ответила.\n\n<i>Лог ошибки: {last_error}</i>",
        "challenge": "Попробуй запустить генерацию повторно.",
        "motivation": "Сбой шлюза API"
    }


async def transcribe_voice(file_path: str) -> Optional[str]:
    return None


async def generate_weekly_insight(records: list) -> str:
    return "Отличный дневник снов! Продолжай в том же духе."