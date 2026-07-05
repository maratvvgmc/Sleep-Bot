import random
import logging
import smtplib
import asyncio
from email.message import EmailMessage

import config

logger = logging.getLogger("mailer")


def generate_code() -> str:
    return str(random.randint(100000, 999999))


def _sync_send(to_email: str, code: str) -> bool:
    if not (config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASSWORD):
        return False

    message = EmailMessage()
    message["From"] = config.SMTP_FROM
    message["To"] = to_email
    message["Subject"] = "Код подтверждения — MorpheuZ"
    message.set_content(f"Твой код подтверждения: {code}\n\nВведи его в Telegram-боте.")

    port = int(config.SMTP_PORT)

    # Железобетонное разделение протоколов под Windows
    if port == 465:
        with smtplib.SMTP_SSL(config.SMTP_HOST, port, timeout=10) as server:
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(message)
        return True
    else:
        with smtplib.SMTP(config.SMTP_HOST, port, timeout=10) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(message)
        return True


async def send_verification_code(to_email: str, code: str) -> bool:
    try:
        # Уводим в фоновый поток ОС, изолируя от асинхронного цикла aiogram
        result = await asyncio.to_thread(_sync_send, to_email, code)
        if result:
            logger.info(f"[mailer] Письмо отправлено на {to_email}")
            return True
        return False
    except Exception as e:
        logger.error(f"[mailer] Критический сбой отправки почты: {e}")
        return False