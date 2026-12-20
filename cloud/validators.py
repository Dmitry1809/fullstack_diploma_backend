import re
from django.core.exceptions import ValidationError

USERNAME_RE = re.compile(r'^[A-Za-z][A-Za-z0-9]{3,19}$')
EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]{2,}$')
HAS_UPPER_RE = re.compile(r'[A-Z]')
HAS_DIGIT_RE = re.compile(r'\d')
HAS_SPECIAL_RE = re.compile(r'[^A-Za-z0-9\s]')


def validate_username_value(value: str) -> str:
    if not USERNAME_RE.match(value):
        raise ValidationError(
            'Логин должен начинаться с латинской буквы, содержать только латинские буквы '
            'и цифры и быть длиной от 4 до 20 символов.'
        )
    return value


def validate_email_value(value: str) -> str:
    if not EMAIL_RE.match(value):
        raise ValidationError('Введите корректный адрес электронной почты.')
    return value


def validate_password_value(value: str) -> str:
    issues = []
    if len(value) < 6:
        issues.append('не менее 6 символов')
    if not HAS_UPPER_RE.search(value):
        issues.append('минимум одну заглавную латинскую букву')
    if not HAS_DIGIT_RE.search(value):
        issues.append('минимум одну цифру')
    if not HAS_SPECIAL_RE.search(value):
        issues.append('минимум один специальный символ')
    if issues:
        raise ValidationError(f"Пароль должен содержать: {', '.join(issues)}.")
    return value
