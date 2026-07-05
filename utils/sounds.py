import random

SOUND_QUERIES = [
    ("🌧 Дождь", "дождь для сна успокаивающий звук"),
    ("🌊 Море", "звук моря для сна и отдыха"),
    ("🌲 Лес", "звуки леса для сна и медитации"),
    ("🐦 Птицы", "пение птиц для расслабления и сна"),
    ("🔥 Костёр", "потрескивание костра для сна"),
]


def get_random_sound() -> tuple[str, str]:
    label, query = random.choice(SOUND_QUERIES)
    url = "https://www.youtube.com/results?search_query=" + query.replace(" ", "+")
    return label, url
