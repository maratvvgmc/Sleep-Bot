"""
Подсчёт статистики за неделю на основе записей из БД. Работает полностью
локально (без ИИ) — ИИ используется отдельно только для финального текстового
вывода (utils.gpt.generate_weekly_insight).
"""
import re
from collections import Counter
from datetime import datetime

RU_WEEKDAYS = {
    0: "Понедельник", 1: "Вторник", 2: "Среда", 3: "Четверг",
    4: "Пятница", 5: "Суббота", 6: "Воскресенье",
}

_STOPWORDS = {
    "и", "в", "не", "на", "я", "с", "что", "а", "как", "мне", "это", "по", "он",
    "она", "было", "мы", "то", "за", "но", "у", "из", "меня", "все", "так", "к",
    "же", "мой", "потом", "там", "был", "были", "себя", "его", "их", "для",
    "снилось", "сон", "снился", "приснилось", "меня", "будто", "какой", "какая",
}


def build_stats(records: list) -> dict:
    """
    records: список записей sleep_records пользователя (из db.get_records_last_n_days).
    Возвращает словарь с готовыми полями для отображения, либо {"empty": True}.
    """
    scored = [r for r in records if r["quality"] is not None]
    if not scored:
        return {"empty": True}

    avg_quality = sum(r["quality"] for r in scored) / len(scored)
    best = max(scored, key=lambda r: r["quality"])
    worst = min(scored, key=lambda r: r["quality"])

    def weekday_name(date_str: str) -> str:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d")
            return RU_WEEKDAYS[d.weekday()]
        except ValueError:
            return date_str

    total = len(records)
    done = len([r for r in records if r["challenge_done"]])
    percent = round(done / total * 100) if total else 0

    # Частый образ в снах — считаем прямо по текстам снов, отдельная колонка
    # с ключевыми словами в БД не нужна.
    words = []
    for r in records:
        if r["dream_text"]:
            words.extend(
                w for w in re.findall(r"[а-яёa-z]{4,}", r["dream_text"].lower())
                if w not in _STOPWORDS
            )
    top_keyword, top_count = (None, 0)
    if words:
        top_keyword, top_count = Counter(words).most_common(1)[0]

    return {
        "empty": False,
        "avg_quality": round(avg_quality, 1),
        "best_day": weekday_name(best["date"]),
        "best_score": best["quality"],
        "worst_day": weekday_name(worst["date"]),
        "worst_score": worst["quality"],
        "done": done,
        "total": total,
        "percent": percent,
        "top_keyword": top_keyword,
        "top_keyword_count": top_count,
    }


def format_stats_message(stats: dict) -> str:
    lines = [
        f"Средний балл сна: <b>{stats['avg_quality']} / 5</b> 🌙",
        f"Лучший день: <b>{stats['best_day']}</b> ({stats['best_score']}) 🏆",
        f"Худший день: <b>{stats['worst_day']}</b> ({stats['worst_score']}) 📉",
        "",
        f"Выполнено вызовов: <b>{stats['done']} из {stats['total']}</b> ({stats['percent']}%) 🔥",
    ]
    if stats.get("top_keyword"):
        lines.append(
            f"Частый образ в снах: <b>{stats['top_keyword']}</b> "
            f"({stats['top_keyword_count']} раз(а)) 💭"
        )
    return "\n".join(lines)
