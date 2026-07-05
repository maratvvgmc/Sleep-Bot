import asyncio
import logging
import os
from dotenv import load_dotenv

# Принудительно загружаем .env прямо на старте скрипта теста
load_dotenv()

from utils.gpt import analyze_dream

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


async def test_ai_connection():
    print("\n🚀 Запуск изолированного теста ИИ...")
    print("=" * 50)

    test_dream = "Мне снилось, что я лечу над ночным городом и звёзды падают прямо в руки."
    print(f"📋 Тестовый текст сна: '{test_dream}'\n")

    result = await analyze_dream(test_dream)

    print("=" * 50)
    print("📥 ОРГАНАЙЗЕР ПОЛУЧИЛ ОТВЕТ:")
    print(f"🌙 Расшифровка:\n{result.get('interpretation')}\n")
    print(f"🎯 Вызов дня:\n{result.get('challenge')}\n")
    print(f"💛 Мотивация:\n{result.get('motivation')}\n")
    print("=" * 50)

    if "Ошибка" in result.get('interpretation', '') or "🛑" in result.get('interpretation', ''):
        print("❌ ТЕСТ ПРОВАЛЕН: ИИ вернул ошибку сети или конфигурации.")
    else:
        print("✅ ТЕСТ УСПЕШНО ПРОЙДЕН! Связь с OpenRouter идеальная.")


if __name__ == "__main__":
    asyncio.run(test_ai_connection())