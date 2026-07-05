"""
Астрономический (не астрологический!) расчёт лунных суток и фазы Луны
по известной опорной дате новолуния и длине синодического месяца.
Используется просто как приятная фишка в приветствии/меню.
"""

from datetime import datetime, timezone

SYNODIC_MONTH = 29.530588  # средняя длина лунного месяца в сутках
REFERENCE_NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)

PHASE_EMOJI = ["🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘"]
PHASE_NAMES = [
    "Новолуние", "Молодая Луна", "Первая четверть", "Растущая Луна",
    "Полнолуние", "Убывающая Луна", "Последняя четверть", "Старая Луна",
]


def get_lunar_day() -> int:
    days_since = (datetime.now(timezone.utc) - REFERENCE_NEW_MOON).total_seconds() / 86400
    phase_position = days_since % SYNODIC_MONTH
    return int(phase_position) + 1


def get_moon_phase() -> tuple[str, str]:
    days_since = (datetime.now(timezone.utc) - REFERENCE_NEW_MOON).total_seconds() / 86400
    phase_position = (days_since % SYNODIC_MONTH) / SYNODIC_MONTH
    index = int(phase_position * 8) % 8
    return PHASE_EMOJI[index], PHASE_NAMES[index]


def moon_summary() -> str:
    day = get_lunar_day()
    emoji, name = get_moon_phase()
    return f"{emoji} Сегодня {day}-й лунный день ({name})"
