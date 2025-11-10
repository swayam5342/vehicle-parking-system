import re


def is_valid_username(username: str) -> bool:
    return bool(re.fullmatch(r'^[A-Za-z0-9_]+$', username))


def is_valid_email(email: str) -> bool:
    return bool(re.fullmatch(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', email))


def is_strong_password(password: str) -> bool:
    return bool(re.fullmatch(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$', password))
