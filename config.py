import os
from pathlib import Path

from dotenv import load_dotenv

_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path)

# Секреты задаются в файле .env (см. .env.example)
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_URL = os.getenv(
    "OPENROUTER_URL", "https://openrouter.ai/api/v1/chat/completions"
).strip()
# Если OpenRouter вернёт ошибку по имени модели, попробуйте openai/gpt-3.5-turbo
GPT_MODEL = os.getenv("GPT_MODEL", "gpt-3.5-turbo").strip()

DATABASE_PATH = os.getenv("DATABASE_PATH", "translator_bot.sqlite3").strip()


def telegram_bot_api_base() -> str:
    """
    Базовый URL HTTP Bot API Telegram.
    Пример: https://api.telegram.org/bot<токен>/
    """
    if not BOT_TOKEN:
        return "https://api.telegram.org/bot<TOKEN>/"
    return f"https://api.telegram.org/bot{BOT_TOKEN}/"
