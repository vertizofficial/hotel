"""Точка входа бэкенда — REST API системы управления гостиницей.

Запуск:  python3 server.py
Сервер слушает http://127.0.0.1:8000 и обслуживает JSON-API.
Зависимостей нет — только стандартная библиотека Python.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from app.config import Config
from app.database import Database, seed_demo_data
from app.handlers import router
from app.validation import ValidationError
from app.web import JsonResponse, Request
from app.services import DomainError


def build_app():
    Database.instance().init_schema()
    seed_demo_data()


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "HotelAPI/1.0"

    # --- общие утилиты ---
    def _cors(self):
        cfg = Config.instance()
        self.send_header("Access-Control-Allow-Origin", cfg.CORS_ORIGIN)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            raise ValidationError("Тело запроса не является корректным JSON")

    def log_message(self, fmt, *args):
        # компактный лог в stderr
        print(f"[api] {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}")

    # --- диспетчеризация ---
    def _dispatch(self):
        parsed = urlparse(self.path)
        handler, params = router.match(self.command, parsed.path)
        if handler is None:
            self._send_json({"error": "Маршрут не найден"}, 404)
            return
        try:
            body = self._read_body() if self.command in ("POST", "PUT", "PATCH") else {}
            request = Request(
                method=self.command,
                path=parsed.path,
                query=parse_qs(parsed.query),
                headers=self.headers,
                body=body,
                params=params,
            )
            result = handler(request)
            if isinstance(result, JsonResponse):
                self._send_json(result.data, result.status)
            else:
                self._send_json(result)
        except ValidationError as exc:
            self._send_json({"error": str(exc)}, 400)
        except DomainError as exc:
            self._send_json({"error": exc.message}, exc.status)
        except Exception as exc:  # noqa: BLE001
            print(f"[api] 500 internal error: {exc!r}")
            self._send_json({"error": "Внутренняя ошибка сервера"}, 500)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        self._dispatch()

    def do_POST(self):
        self._dispatch()

    def do_PUT(self):
        self._dispatch()

    def do_DELETE(self):
        self._dispatch()


def main():
    cfg = Config.instance()
    build_app()
    server = ThreadingHTTPServer((cfg.HOST, cfg.PORT), ApiHandler)
    print(f"REST API запущен: http://{cfg.HOST}:{cfg.PORT}")
    print("Демо-аккаунты: admin/admin123, seller/seller123, user/user123")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nОстановка сервера…")
        server.shutdown()


if __name__ == "__main__":
    main()
