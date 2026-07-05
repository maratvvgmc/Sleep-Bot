import os
from dotenv import load_dotenv

load_dotenv()

# --- Telegram ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

# --- AI ---
AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
raw_url = os.getenv("AI_BASE_URL", "").strip()
AI_BASE_URL = raw_url if raw_url else "https://openrouter.ai/api/v1"

AI_MODEL = os.getenv("AI_MODEL", "").strip()
AI_WHISPER_MODEL = os.getenv("AI_WHISPER_MODEL", "whisper-large-v3").strip()

# --- SMTP ---
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
raw_port = os.getenv("SMTP_PORT", "587").strip()
SMTP_PORT = int(raw_port) if raw_port.isdigit() else 587
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER).strip()

# --- Прочее ---
DEFAULT_TIMEZONE_OFFSET = int(os.getenv("DEFAULT_TIMEZONE_OFFSET", "3"))
DB_PATH = os.getenv("DB_PATH", "sleep_bot.db").strip()
EVENING_REMINDER_TIME = os.getenv("EVENING_REMINDER_TIME", "22:00").strip()