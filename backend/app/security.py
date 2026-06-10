"""Безопасность: хеширование паролей и подписанные токены доступа.

Используется только стандартная библиотека:
  - PasswordHasher — PBKDF2-HMAC-SHA256 со случайной солью;
  - TokenService — компактный подписанный токен (формат, аналогичный JWT:
    base64url(payload).base64url(HMAC-SHA256)).
"""
import base64
import hashlib
import hmac
import json
import os
import time

from .config import Config


class PasswordHasher:
    """Хеширование и проверка паролей (PBKDF2-HMAC-SHA256)."""

    ITERATIONS = 100_000

    def hash(self, password):
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, self.ITERATIONS)
        return digest.hex(), salt.hex()

    def verify(self, password, password_hash, salt_hex):
        salt = bytes.fromhex(salt_hex)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, self.ITERATIONS)
        return hmac.compare_digest(digest.hex(), password_hash)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


class TokenError(Exception):
    pass


class TokenService:
    """Создание и проверка подписанных токенов доступа."""

    def __init__(self):
        cfg = Config.instance()
        self._secret = cfg.SECRET_KEY.encode()
        self._ttl = cfg.TOKEN_TTL

    def _sign(self, payload_b64: str) -> str:
        sig = hmac.new(self._secret, payload_b64.encode(), hashlib.sha256).digest()
        return _b64url_encode(sig)

    def issue(self, user_id: int, role: str) -> str:
        payload = {"uid": user_id, "role": role, "exp": int(time.time()) + self._ttl}
        payload_b64 = _b64url_encode(json.dumps(payload).encode())
        return f"{payload_b64}.{self._sign(payload_b64)}"

    def verify(self, token: str) -> dict:
        try:
            payload_b64, signature = token.split(".")
        except ValueError:
            raise TokenError("Некорректный формат токена")
        expected = self._sign(payload_b64)
        if not hmac.compare_digest(expected, signature):
            raise TokenError("Неверная подпись токена")
        payload = json.loads(_b64url_decode(payload_b64))
        if payload.get("exp", 0) < int(time.time()):
            raise TokenError("Срок действия токена истёк")
        return payload
