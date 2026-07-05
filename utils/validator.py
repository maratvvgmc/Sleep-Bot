"""
Проверка e-mail на валидность:
1) корректный формат (синтаксис)
2) реально существующий домен (проверка MX-записи через email-validator)
Это НЕ гарантирует, что конкретный ящик существует, но отсекает
опечатки и несуществующие домены (например "test@fdfdfd.ru").
"""

from email_validator import validate_email, EmailNotValidError


def check_email(raw_email: str):
    """
    Возвращает (True, normalized_email) если email валиден,
    иначе (False, текст ошибки на русском).
    """
    try:
        result = validate_email(raw_email.strip(), check_deliverability=True)
        return True, result.normalized
    except EmailNotValidError as e:
        return False, str(e)
