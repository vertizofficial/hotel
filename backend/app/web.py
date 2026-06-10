"""Минимальный веб-слой поверх http.server.

Содержит:
  - Request/JsonResponse — обёртки запроса и ответа;
  - Router — сопоставление METHOD + путь (с параметрами вида :id);
  - декораторы authenticated / role_required — паттерн Decorator
    (цепочка проверок прав вокруг обработчика).
"""
import json
import re

from .security import TokenError, TokenService
from .services import DomainError


class Request:
    def __init__(self, method, path, query, headers, body, params):
        self.method = method
        self.path = path
        self.query = query          # dict[str, list[str]]
        self.headers = headers
        self.body = body            # уже распарсенный JSON (dict) или {}
        self.params = params        # параметры пути, напр. {"id": "5"}
        self.actor = None           # заполняется декоратором authenticated

    def q(self, name, default=None):
        values = self.query.get(name)
        return values[0] if values else default


class JsonResponse:
    def __init__(self, data, status=200):
        self.data = data
        self.status = status


class Router:
    def __init__(self):
        self.routes = []  # (method, compiled_regex, handler)

    def add(self, method, pattern, handler):
        regex = re.sub(r":(\w+)", r"(?P<\1>[^/]+)", pattern)
        self.routes.append((method.upper(), re.compile(f"^{regex}$"), handler))

    def get(self, p):
        return lambda h: self.add("GET", p, h)

    def post(self, p):
        return lambda h: self.add("POST", p, h)

    def put(self, p):
        return lambda h: self.add("PUT", p, h)

    def delete(self, p):
        return lambda h: self.add("DELETE", p, h)

    def match(self, method, path):
        for m, regex, handler in self.routes:
            if m != method.upper():
                continue
            match = regex.match(path)
            if match:
                return handler, match.groupdict()
        return None, None


# --- Декораторы (Decorator pattern): авторизация и проверка роли ---

def authenticated(handler):
    """Требует валидный токен; кладёт payload токена в request.actor."""
    def wrapper(request):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            raise DomainError("Требуется авторизация", 401)
        token = auth[len("Bearer "):].strip()
        try:
            request.actor = TokenService().verify(token)
        except TokenError as exc:
            raise DomainError(str(exc), 401)
        return handler(request)
    return wrapper


def role_required(*roles):
    """Допускает к обработчику только указанные роли."""
    def decorator(handler):
        @authenticated
        def wrapper(request):
            if request.actor["role"] not in roles:
                raise DomainError("Недостаточно прав для операции", 403)
            return handler(request)
        return wrapper
    return decorator
