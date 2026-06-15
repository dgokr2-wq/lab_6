import hashlib
import hmac
import os
import re

PASSWORD_MIN_LENGTH = 8


def hash_password(password: str) -> str:
    """Возвращает строку salt$hash для хранения пароля PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Проверяет пароль по сохраненному PBKDF2-хешу."""
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180_000)
    return hmac.compare_digest(actual, expected)


def validate_password_strength(password: str) -> None:
    """Проверяет сложность пароля для версии 3.0."""
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError("Пароль должен быть не короче 8 символов.")
    if not re.search(r"[A-Za-zА-Яа-я]", password):
        raise ValueError("Пароль должен содержать хотя бы одну букву.")
    if not re.search(r"\d", password):
        raise ValueError("Пароль должен содержать хотя бы одну цифру.")
