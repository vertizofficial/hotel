"""Конфигурация приложения.

Реализован паттерн Singleton: единственный экземпляр конфигурации
на всё приложение, доступный через Config.instance().
"""
import os


class Config:
    """Singleton с настройками приложения."""

    _instance = None

    def __init__(self):
        if Config._instance is not None:
            raise RuntimeError("Config — синглтон, используйте Config.instance()")
        # Каталог backend/
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.HOST = os.environ.get("HOST", "127.0.0.1")
        self.PORT = int(os.environ.get("PORT", "8000"))
        self.DB_PATH = os.environ.get("DB_PATH", os.path.join(base_dir, "hotel.db"))
        # Секрет для подписи токенов. В проде задаётся через переменную окружения.
        self.SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me-in-production")
        # Время жизни токена (секунды) — 12 часов
        self.TOKEN_TTL = int(os.environ.get("TOKEN_TTL", str(12 * 3600)))
        # Разрешённый источник для CORS (dev-сервер Vite)
        self.CORS_ORIGIN = os.environ.get("CORS_ORIGIN", "*")

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
