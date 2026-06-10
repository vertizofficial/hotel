"""Валидация входных данных по формату и типу.

Соответствует требованию: «обеспечивать ввод ... с валидацией по
формату и типу». Любая ошибка валидации выбрасывает ValidationError,
которая на уровне HTTP превращается в ответ 400 с понятным сообщением.
"""
import re
from datetime import datetime


class ValidationError(Exception):
    pass


ROLES = ("user", "seller")  # роли, доступные при самостоятельной регистрации
ROOM_TYPES = ("single", "double", "triple")
PASSPORT_RE = re.compile(r"^\d{4}\s?\d{6}$")          # 4500 123456
LOGIN_RE = re.compile(r"^[A-Za-z0-9_.@-]{3,40}$")


def require(data: dict, field: str):
    if field not in data or data[field] in (None, ""):
        raise ValidationError(f"Поле «{field}» обязательно для заполнения")
    return data[field]


def as_str(value, field, max_len=200):
    if not isinstance(value, str):
        raise ValidationError(f"Поле «{field}» должно быть строкой")
    value = value.strip()
    if not value:
        raise ValidationError(f"Поле «{field}» не должно быть пустым")
    if len(value) > max_len:
        raise ValidationError(f"Поле «{field}» слишком длинное (макс. {max_len})")
    return value


def as_int(value, field, minimum=None, maximum=None):
    try:
        ivalue = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Поле «{field}» должно быть целым числом")
    if minimum is not None and ivalue < minimum:
        raise ValidationError(f"Поле «{field}» должно быть не меньше {minimum}")
    if maximum is not None and ivalue > maximum:
        raise ValidationError(f"Поле «{field}» должно быть не больше {maximum}")
    return ivalue


def as_float(value, field, minimum=None):
    try:
        fvalue = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Поле «{field}» должно быть числом")
    if minimum is not None and fvalue < minimum:
        raise ValidationError(f"Поле «{field}» должно быть не меньше {minimum}")
    return fvalue


def validate_login(value):
    value = as_str(value, "login", 40)
    if not LOGIN_RE.match(value):
        raise ValidationError("Логин: 3–40 символов, латиница/цифры/._@-")
    return value


def validate_password(value):
    if not isinstance(value, str) or len(value) < 6:
        raise ValidationError("Пароль должен содержать не менее 6 символов")
    return value


def validate_role(value):
    if value not in ROLES:
        raise ValidationError("Роль при регистрации: user или seller")
    return value


def validate_room_type(value):
    if value not in ROOM_TYPES:
        raise ValidationError("Тип номера: single, double или triple")
    return value


def validate_passport(value):
    value = as_str(value, "passport_number", 20)
    if not PASSPORT_RE.match(value):
        raise ValidationError("Паспорт в формате: 4500 123456")
    return value


def validate_date(value):
    value = as_str(value, "arrival_date", 10)
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValidationError("Дата в формате ГГГГ-ММ-ДД")
    return value


def validate_weekday(value):
    return as_int(value, "weekday", 1, 7)
