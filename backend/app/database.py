"""Менеджер базы данных (SQLite).

Паттерн Singleton: одно соединение/менеджер на приложение.
Здесь же создаётся схема БД (DDL) и наполняются демонстрационные данные.

Схема (нотация близка к ERD задания «Гостиница»):
    users      — учётные записи с ролями (user | seller | admin)
    hotels     — гостиницы (владелец = seller)
    rooms      — номера (этаж, тип, стоимость в сутки, вместимость = число мест)
    employees  — служащие (убирают номера)
    schedules  — график уборки служащего: (этаж, день недели)
    bookings   — проживание клиента: место в номере, паспорт, город, дата, оплата
"""
import sqlite3
import threading

from .config import Config


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    salt          TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('user','seller','admin')),
    full_name     TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS hotels (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    address    TEXT    NOT NULL DEFAULT '',
    owner_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS rooms (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    hotel_id      INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    number        TEXT    NOT NULL,
    floor         INTEGER NOT NULL,
    type          TEXT    NOT NULL CHECK (type IN ('single','double','triple')),
    capacity      INTEGER NOT NULL,
    price_per_day REAL    NOT NULL,
    UNIQUE (hotel_id, number)
);

CREATE TABLE IF NOT EXISTS employees (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    hotel_id   INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
    full_name  TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS schedules (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    floor       INTEGER NOT NULL,
    weekday     INTEGER NOT NULL CHECK (weekday BETWEEN 1 AND 7)
);

CREATE TABLE IF NOT EXISTS bookings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id         INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    passport_number TEXT    NOT NULL,
    city            TEXT    NOT NULL,
    place_index     INTEGER NOT NULL,
    arrival_date    TEXT    NOT NULL,
    days            INTEGER NOT NULL,
    payment         REAL    NOT NULL,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);
"""


class Database:
    """Singleton-обёртка над соединением SQLite."""

    _instance = None
    _lock = threading.Lock()

    def __init__(self):
        if Database._instance is not None:
            raise RuntimeError("Database — синглтон, используйте Database.instance()")
        cfg = Config.instance()
        # check_same_thread=False — HTTPServer обслуживает запросы в разных потоках.
        self._conn = sqlite3.connect(cfg.DB_PATH, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._guard = threading.Lock()

    @classmethod
    def instance(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @property
    def conn(self):
        return self._conn

    def execute(self, sql, params=()):
        with self._guard:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur

    def query_all(self, sql, params=()):
        with self._guard:
            cur = self._conn.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]

    def query_one(self, sql, params=()):
        with self._guard:
            cur = self._conn.execute(sql, params)
            row = cur.fetchone()
            return dict(row) if row else None

    def init_schema(self):
        with self._guard:
            self._conn.executescript(SCHEMA)
            self._conn.commit()


def seed_demo_data():
    """Наполняет БД демонстрационными данными, если она пуста."""
    from .security import PasswordHasher
    from .pricing import capacity_for_type

    db = Database.instance()
    if db.query_one("SELECT id FROM users LIMIT 1"):
        return  # данные уже есть

    hasher = PasswordHasher()

    def add_user(login, password, role, full_name):
        h, s = hasher.hash(password)
        cur = db.execute(
            "INSERT INTO users(login, password_hash, salt, role, full_name) VALUES (?,?,?,?,?)",
            (login, h, s, role, full_name),
        )
        return cur.lastrowid

    admin_id = add_user("admin", "admin123", "admin", "Администратор Платформы")
    seller_id = add_user("seller", "seller123", "seller", "Иван Селлеров")
    user_id = add_user("user", "user123", "user", "Пётр Гостев")

    hotel_id = db.execute(
        "INSERT INTO hotels(name, address, owner_id) VALUES (?,?,?)",
        ("Гранд Отель", "г. Москва, ул. Тверская, 1", seller_id),
    ).lastrowid

    rooms = [
        ("101", 1, "single", 3000),
        ("102", 1, "double", 4800),
        ("201", 2, "triple", 6300),
        ("202", 2, "single", 3200),
        ("301", 3, "double", 5000),
    ]
    room_ids = {}
    for number, floor, rtype, price in rooms:
        rid = db.execute(
            "INSERT INTO rooms(hotel_id, number, floor, type, capacity, price_per_day) VALUES (?,?,?,?,?,?)",
            (hotel_id, number, floor, rtype, capacity_for_type(rtype), price),
        ).lastrowid
        room_ids[number] = rid

    # Служащий + график уборки
    emp_id = db.execute(
        "INSERT INTO employees(hotel_id, full_name) VALUES (?,?)",
        (hotel_id, "Мария Чистова"),
    ).lastrowid
    # Понедельник(1) — 1 этаж, Среда(3) — 2 этаж, Пятница(5) — 3 этаж
    for floor, weekday in [(1, 1), (2, 3), (3, 5)]:
        db.execute(
            "INSERT INTO schedules(employee_id, floor, weekday) VALUES (?,?,?)",
            (emp_id, floor, weekday),
        )

    # Демонстрационная бронь гостя
    room = db.query_one("SELECT * FROM rooms WHERE id=?", (room_ids["101"],))
    price_per_place = round(room["price_per_day"] / room["capacity"], 2)
    days = 3
    db.execute(
        """INSERT INTO bookings(room_id, user_id, passport_number, city, place_index,
                                arrival_date, days, payment)
           VALUES (?,?,?,?,?,?,?,?)""",
        (room_ids["101"], user_id, "4500 123456", "Санкт-Петербург", 1,
         "2026-05-01", days, round(price_per_place * days, 2)),
    )
