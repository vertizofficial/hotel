"""Слой доступа к данным — паттерн Repository.

Каждый репозиторий инкапсулирует SQL-операции над одной таблицей,
скрывая детали хранилища от сервисного слоя.
"""
from .database import Database


class BaseRepository:
    table = None

    def __init__(self):
        self.db = Database.instance()

    def get(self, entity_id):
        return self.db.query_one(f"SELECT * FROM {self.table} WHERE id=?", (entity_id,))

    def all(self):
        return self.db.query_all(f"SELECT * FROM {self.table} ORDER BY id")

    def delete(self, entity_id):
        self.db.execute(f"DELETE FROM {self.table} WHERE id=?", (entity_id,))


class UserRepository(BaseRepository):
    table = "users"

    def by_login(self, login):
        return self.db.query_one("SELECT * FROM users WHERE login=?", (login,))

    def create(self, login, password_hash, salt, role, full_name):
        cur = self.db.execute(
            "INSERT INTO users(login, password_hash, salt, role, full_name) VALUES (?,?,?,?,?)",
            (login, password_hash, salt, role, full_name),
        )
        return self.get(cur.lastrowid)


class HotelRepository(BaseRepository):
    table = "hotels"

    def by_owner(self, owner_id):
        return self.db.query_all("SELECT * FROM hotels WHERE owner_id=? ORDER BY id", (owner_id,))

    def create(self, name, address, owner_id):
        cur = self.db.execute(
            "INSERT INTO hotels(name, address, owner_id) VALUES (?,?,?)",
            (name, address, owner_id),
        )
        return self.get(cur.lastrowid)

    def update(self, hotel_id, name, address):
        self.db.execute(
            "UPDATE hotels SET name=?, address=? WHERE id=?", (name, address, hotel_id)
        )
        return self.get(hotel_id)


class RoomRepository(BaseRepository):
    table = "rooms"

    def by_hotel(self, hotel_id):
        return self.db.query_all("SELECT * FROM rooms WHERE hotel_id=? ORDER BY floor, number", (hotel_id,))

    def find(self, hotel_id, floor, number):
        return self.db.query_one(
            "SELECT * FROM rooms WHERE hotel_id=? AND floor=? AND number=?",
            (hotel_id, floor, number),
        )

    def create(self, hotel_id, number, floor, rtype, capacity, price):
        cur = self.db.execute(
            """INSERT INTO rooms(hotel_id, number, floor, type, capacity, price_per_day)
               VALUES (?,?,?,?,?,?)""",
            (hotel_id, number, floor, rtype, capacity, price),
        )
        return self.get(cur.lastrowid)

    def update(self, room_id, number, floor, rtype, capacity, price):
        self.db.execute(
            """UPDATE rooms SET number=?, floor=?, type=?, capacity=?, price_per_day=?
               WHERE id=?""",
            (number, floor, rtype, capacity, price, room_id),
        )
        return self.get(room_id)

    def occupied_places(self, room_id):
        row = self.db.query_one(
            "SELECT COUNT(*) AS c FROM bookings WHERE room_id=?", (room_id,)
        )
        return row["c"]


class EmployeeRepository(BaseRepository):
    table = "employees"

    def by_hotel(self, hotel_id):
        return self.db.query_all("SELECT * FROM employees WHERE hotel_id=? ORDER BY id", (hotel_id,))

    def create(self, hotel_id, full_name):
        cur = self.db.execute(
            "INSERT INTO employees(hotel_id, full_name) VALUES (?,?)", (hotel_id, full_name)
        )
        return self.get(cur.lastrowid)

    def update_name(self, employee_id, full_name):
        self.db.execute("UPDATE employees SET full_name=? WHERE id=?", (full_name, employee_id))
        return self.get(employee_id)


class ScheduleRepository(BaseRepository):
    table = "schedules"

    def by_employee(self, employee_id):
        return self.db.query_all(
            "SELECT * FROM schedules WHERE employee_id=? ORDER BY weekday, floor", (employee_id,)
        )

    def replace_for_employee(self, employee_id, entries):
        self.db.execute("DELETE FROM schedules WHERE employee_id=?", (employee_id,))
        for floor, weekday in entries:
            self.db.execute(
                "INSERT INTO schedules(employee_id, floor, weekday) VALUES (?,?,?)",
                (employee_id, floor, weekday),
            )

    def cleaners_for(self, hotel_id, floor, weekday):
        return self.db.query_all(
            """SELECT DISTINCT e.id, e.full_name
               FROM schedules s JOIN employees e ON e.id = s.employee_id
               WHERE e.hotel_id=? AND s.floor=? AND s.weekday=?""",
            (hotel_id, floor, weekday),
        )


class BookingRepository(BaseRepository):
    table = "bookings"

    def by_user(self, user_id):
        return self.db.query_all(
            """SELECT b.*, r.number AS room_number, r.floor, r.type, h.name AS hotel_name
               FROM bookings b
               JOIN rooms r ON r.id = b.room_id
               JOIN hotels h ON h.id = r.hotel_id
               WHERE b.user_id=? ORDER BY b.id DESC""",
            (user_id,),
        )

    def by_hotel(self, hotel_id):
        return self.db.query_all(
            """SELECT b.*, r.number AS room_number, r.floor, r.type, u.full_name AS client_name
               FROM bookings b
               JOIN rooms r ON r.id = b.room_id
               JOIN users u ON u.id = b.user_id
               WHERE r.hotel_id=? ORDER BY b.id DESC""",
            (hotel_id,),
        )

    def all_detailed(self):
        return self.db.query_all(
            """SELECT b.*, r.number AS room_number, r.floor, r.type,
                      h.name AS hotel_name, u.full_name AS client_name
               FROM bookings b
               JOIN rooms r ON r.id = b.room_id
               JOIN hotels h ON h.id = r.hotel_id
               JOIN users u ON u.id = b.user_id
               ORDER BY b.id DESC"""
        )

    def occupied_place_indexes(self, room_id):
        rows = self.db.query_all(
            "SELECT place_index FROM bookings WHERE room_id=?", (room_id,)
        )
        return {r["place_index"] for r in rows}

    def create(self, room_id, user_id, passport, city, place_index, arrival_date, days, payment):
        cur = self.db.execute(
            """INSERT INTO bookings(room_id, user_id, passport_number, city, place_index,
                                    arrival_date, days, payment)
               VALUES (?,?,?,?,?,?,?,?)""",
            (room_id, user_id, passport, city, place_index, arrival_date, days, payment),
        )
        return self.get(cur.lastrowid)
