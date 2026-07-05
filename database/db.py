import aiosqlite
from datetime import datetime, timedelta

import config


async def init_db():
    async with aiosqlite.connect(config.DB_PATH) as db:
        # WAL + busy_timeout: планировщик и хендлеры пишут в БД параллельно каждую
        # минуту — без этого возможны редкие "database is locked" ошибки.
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA busy_timeout=5000;")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER UNIQUE NOT NULL,
                name TEXT,
                email TEXT,
                email_verified INTEGER DEFAULT 0,
                verification_code TEXT,
                wake_time TEXT,
                tz_offset INTEGER DEFAULT 3,
                points INTEGER DEFAULT 0,
                streak INTEGER DEFAULT 0,
                last_done_date TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sleep_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                quality INTEGER,
                dream_text TEXT,
                dream_voice_file TEXT,
                interpretation TEXT,
                challenge TEXT,
                challenge_done INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                UNIQUE(user_id, date),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        await db.commit()


def _row_to_dict(row, cursor):
    return {desc[0]: value for desc, value in zip(cursor.description, row)}


async def get_user_by_tg_id(tg_id: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
        row = await cursor.fetchone()
        return _row_to_dict(row, cursor) if row else None


async def create_user(tg_id: int, name: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (tg_id, name, tz_offset) VALUES (?, ?, ?)",
            (tg_id, name, config.DEFAULT_TIMEZONE_OFFSET),
        )
        await db.commit()


async def set_email_and_code(tg_id: int, email: str, code: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET email = ?, verification_code = ?, email_verified = 0 WHERE tg_id = ?",
            (email, code, tg_id),
        )
        await db.commit()


async def verify_email(tg_id: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET email_verified = 1, verification_code = NULL WHERE tg_id = ?",
            (tg_id,),
        )
        await db.commit()


async def set_wake_time(tg_id: int, wake_time: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("UPDATE users SET wake_time = ? WHERE tg_id = ?", (wake_time, tg_id))
        await db.commit()


async def set_timezone(tg_id: int, offset: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("UPDATE users SET tz_offset = ? WHERE tg_id = ?", (offset, tg_id))
        await db.commit()


async def get_all_users():
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM users WHERE wake_time IS NOT NULL AND email_verified = 1"
        )
        rows = await cursor.fetchall()
        return [_row_to_dict(r, cursor) for r in rows]


async def create_today_record(user_id: int):
    today = datetime.utcnow().strftime("%Y-%m-%d")
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO sleep_records (user_id, date) VALUES (?, ?)",
            (user_id, today),
        )
        await db.commit()


async def get_today_record(user_id: int):
    today = datetime.utcnow().strftime("%Y-%m-%d")
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM sleep_records WHERE user_id = ? AND date = ?", (user_id, today)
        )
        row = await cursor.fetchone()
        return _row_to_dict(row, cursor) if row else None


async def get_last_record(user_id: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM sleep_records WHERE user_id = ? ORDER BY date DESC LIMIT 1", (user_id,)
        )
        row = await cursor.fetchone()
        return _row_to_dict(row, cursor) if row else None


async def get_record_by_id(record_id: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM sleep_records WHERE id = ?", (record_id,))
        row = await cursor.fetchone()
        return _row_to_dict(row, cursor) if row else None


async def update_record_quality(record_id: int, quality: int):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("UPDATE sleep_records SET quality = ? WHERE id = ?", (quality, record_id))
        await db.commit()


async def set_voice_file(record_id: int, path: str):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("UPDATE sleep_records SET dream_voice_file = ? WHERE id = ?", (path, record_id))
        await db.commit()


async def update_record_analysis(record_id: int, dream_text, interpretation, challenge):
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE sleep_records SET dream_text = ?, interpretation = ?, challenge = ? WHERE id = ?",
            (dream_text, interpretation, challenge, record_id),
        )
        await db.commit()


async def mark_challenge_done(user_id: int, record_id: int):
    today = datetime.utcnow().strftime("%Y-%m-%d")
    yesterday = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("UPDATE sleep_records SET challenge_done = 1 WHERE id = ?", (record_id,))
        cursor = await db.execute(
            "SELECT streak, points, last_done_date FROM users WHERE id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        streak, points, last_done_date = row
        if last_done_date == yesterday:
            streak += 1
        elif last_done_date != today:
            streak = 1
        points += 10
        await db.execute(
            "UPDATE users SET streak = ?, points = ?, last_done_date = ? WHERE id = ?",
            (streak, points, today, user_id),
        )
        await db.commit()
        return streak, points


async def get_records_last_n_days(user_id: int, n: int):
    since = (datetime.utcnow() - timedelta(days=n - 1)).strftime("%Y-%m-%d")
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM sleep_records WHERE user_id = ? AND date >= ? ORDER BY date ASC",
            (user_id, since),
        )
        rows = await cursor.fetchall()
        return [_row_to_dict(r, cursor) for r in rows]
