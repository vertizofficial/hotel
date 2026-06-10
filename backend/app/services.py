"""Сервисный слой — паттерн Facade.

Сервисы объединяют репозитории, стратегии ценообразования и валидацию
в единые операции бизнес-логики и реализуют разграничение прав по ролям.
"""
from . import validation as v
from .pricing import PricingFactory, capacity_for_type
from .repositories import (
    BookingRepository,
    EmployeeRepository,
    HotelRepository,
    RoomRepository,
    ScheduleRepository,
    UserRepository,
)
from .security import PasswordHasher, TokenService


class DomainError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


class NotFound(DomainError):
    def __init__(self, message="Объект не найден"):
        super().__init__(message, 404)


class Forbidden(DomainError):
    def __init__(self, message="Недостаточно прав для операции"):
        super().__init__(message, 403)


class Conflict(DomainError):
    def __init__(self, message="Конфликт данных"):
        super().__init__(message, 409)


def public_user(row):
    """Очищает пользователя от чувствительных полей."""
    return {
        "id": row["id"],
        "login": row["login"],
        "role": row["role"],
        "full_name": row["full_name"],
    }


class AuthService:
    def __init__(self):
        self.users = UserRepository()
        self.hasher = PasswordHasher()
        self.tokens = TokenService()

    def register(self, data):
        login = v.validate_login(v.require(data, "login"))
        password = v.validate_password(v.require(data, "password"))
        full_name = v.as_str(v.require(data, "full_name"), "full_name")
        role = v.validate_role(data.get("role", "user"))
        if self.users.by_login(login):
            raise Conflict("Логин уже занят")
        h, s = self.hasher.hash(password)
        user = self.users.create(login, h, s, role, full_name)
        token = self.tokens.issue(user["id"], user["role"])
        return {"token": token, "user": public_user(user)}

    def login(self, data):
        login = v.as_str(v.require(data, "login"), "login", 40)
        password = v.require(data, "password")
        user = self.users.by_login(login)
        if not user or not self.hasher.verify(password, user["password_hash"], user["salt"]):
            raise DomainError("Неверный логин или пароль", 401)
        token = self.tokens.issue(user["id"], user["role"])
        return {"token": token, "user": public_user(user)}

    def me(self, user_id):
        user = self.users.get(user_id)
        if not user:
            raise NotFound("Пользователь не найден")
        return public_user(user)


class HotelService:
    def __init__(self):
        self.hotels = HotelRepository()

    def list_for(self, actor):
        if actor["role"] == "admin":
            return self.hotels.all()
        if actor["role"] == "seller":
            return self.hotels.by_owner(actor["uid"])
        return self.hotels.all()  # пользователь видит все отели для брони

    def _owned(self, actor, hotel_id):
        hotel = self.hotels.get(hotel_id)
        if not hotel:
            raise NotFound("Отель не найден")
        if actor["role"] != "admin" and hotel["owner_id"] != actor["uid"]:
            raise Forbidden("Это не ваш отель")
        return hotel

    def create(self, actor, data):
        if actor["role"] not in ("seller", "admin"):
            raise Forbidden()
        name = v.as_str(v.require(data, "name"), "name")
        address = v.as_str(data.get("address", "—"), "address")
        return self.hotels.create(name, address, actor["uid"])

    def update(self, actor, hotel_id, data):
        self._owned(actor, hotel_id)
        name = v.as_str(v.require(data, "name"), "name")
        address = v.as_str(data.get("address", "—"), "address")
        return self.hotels.update(hotel_id, name, address)

    def delete(self, actor, hotel_id):
        self._owned(actor, hotel_id)
        self.hotels.delete(hotel_id)


class RoomService:
    def __init__(self):
        self.rooms = RoomRepository()
        self.hotels = HotelRepository()
        self.bookings = BookingRepository()

    def _check_hotel(self, actor, hotel_id):
        hotel = self.hotels.get(hotel_id)
        if not hotel:
            raise NotFound("Отель не найден")
        if actor["role"] != "admin" and hotel["owner_id"] != actor["uid"]:
            raise Forbidden("Это не ваш отель")
        return hotel

    def _with_availability(self, room):
        room = dict(room)
        room["occupied"] = self.rooms.occupied_places(room["id"])
        room["free_places"] = room["capacity"] - room["occupied"]
        return room

    def list_for(self, actor, hotel_id=None):
        if hotel_id is not None:
            rows = self.rooms.by_hotel(hotel_id)
        elif actor["role"] == "seller":
            rows = []
            for h in self.hotels.by_owner(actor["uid"]):
                rows.extend(self.rooms.by_hotel(h["id"]))
        else:
            rows = self.rooms.all()
        return [self._with_availability(r) for r in rows]

    def create(self, actor, data):
        if actor["role"] not in ("seller", "admin"):
            raise Forbidden()
        hotel_id = v.as_int(v.require(data, "hotel_id"), "hotel_id")
        self._check_hotel(actor, hotel_id)
        number = v.as_str(v.require(data, "number"), "number", 10)
        floor = v.as_int(v.require(data, "floor"), "floor", 0, 200)
        rtype = v.validate_room_type(v.require(data, "type"))
        price = v.as_float(v.require(data, "price_per_day"), "price_per_day", 0)
        if self.rooms.find(hotel_id, floor, number):
            raise Conflict("Номер с таким значением уже есть в отеле")
        return self.rooms.create(hotel_id, number, floor, rtype, capacity_for_type(rtype), price)

    def update(self, actor, room_id, data):
        room = self.rooms.get(room_id)
        if not room:
            raise NotFound("Номер не найден")
        self._check_hotel(actor, room["hotel_id"])
        number = v.as_str(data.get("number", room["number"]), "number", 10)
        floor = v.as_int(data.get("floor", room["floor"]), "floor", 0, 200)
        rtype = v.validate_room_type(data.get("type", room["type"]))
        price = v.as_float(data.get("price_per_day", room["price_per_day"]), "price_per_day", 0)
        return self.rooms.update(room_id, number, floor, rtype, capacity_for_type(rtype), price)

    def delete(self, actor, room_id):
        room = self.rooms.get(room_id)
        if not room:
            raise NotFound("Номер не найден")
        self._check_hotel(actor, room["hotel_id"])
        self.rooms.delete(room_id)


class EmployeeService:
    """Служащие гостиницы + приём/увольнение (операция администратора/селлера)."""

    def __init__(self):
        self.employees = EmployeeRepository()
        self.schedules = ScheduleRepository()
        self.hotels = HotelRepository()

    def _check_hotel(self, actor, hotel_id):
        hotel = self.hotels.get(hotel_id)
        if not hotel:
            raise NotFound("Отель не найден")
        if actor["role"] != "admin" and hotel["owner_id"] != actor["uid"]:
            raise Forbidden("Это не ваш отель")
        return hotel

    def _decorate(self, emp):
        emp = dict(emp)
        emp["schedule"] = self.schedules.by_employee(emp["id"])
        return emp

    def list_for(self, actor, hotel_id=None):
        if actor["role"] == "user":
            raise Forbidden()
        if hotel_id is not None:
            self._check_hotel(actor, hotel_id)
            rows = self.employees.by_hotel(hotel_id)
        elif actor["role"] == "seller":
            rows = []
            for h in self.hotels.by_owner(actor["uid"]):
                rows.extend(self.employees.by_hotel(h["id"]))
        else:
            rows = self.employees.all()
        return [self._decorate(e) for e in rows]

    def _parse_schedule(self, raw):
        entries = []
        for item in raw or []:
            floor = v.as_int(item.get("floor"), "floor", 0, 200)
            weekday = v.validate_weekday(item.get("weekday"))
            entries.append((floor, weekday))
        return entries

    def hire(self, actor, data):
        """Приём служащего на работу."""
        if actor["role"] not in ("seller", "admin"):
            raise Forbidden()
        hotel_id = v.as_int(v.require(data, "hotel_id"), "hotel_id")
        self._check_hotel(actor, hotel_id)
        full_name = v.as_str(v.require(data, "full_name"), "full_name")
        entries = self._parse_schedule(data.get("schedule"))
        emp = self.employees.create(hotel_id, full_name)
        self.schedules.replace_for_employee(emp["id"], entries)
        return self._decorate(emp)

    def update(self, actor, employee_id, data):
        emp = self.employees.get(employee_id)
        if not emp:
            raise NotFound("Служащий не найден")
        self._check_hotel(actor, emp["hotel_id"])
        if "full_name" in data:
            emp = self.employees.update_name(employee_id, v.as_str(data["full_name"], "full_name"))
        if "schedule" in data:
            self.schedules.replace_for_employee(employee_id, self._parse_schedule(data["schedule"]))
        return self._decorate(emp)

    def fire(self, actor, employee_id):
        """Увольнение служащего (удаление из списка)."""
        emp = self.employees.get(employee_id)
        if not emp:
            raise NotFound("Служащий не найден")
        self._check_hotel(actor, emp["hotel_id"])
        self.employees.delete(employee_id)


class BookingService:
    def __init__(self):
        self.bookings = BookingRepository()
        self.rooms = RoomRepository()
        self.hotels = HotelRepository()

    def list_for(self, actor):
        if actor["role"] == "admin":
            return self.bookings.all_detailed()
        if actor["role"] == "seller":
            rows = []
            for h in self.hotels.by_owner(actor["uid"]):
                rows.extend(self.bookings.by_hotel(h["id"]))
            return rows
        return self.bookings.by_user(actor["uid"])

    def book(self, actor, data):
        """Бронирование места в номере гостем."""
        room_id = v.as_int(v.require(data, "room_id"), "room_id")
        room = self.rooms.get(room_id)
        if not room:
            raise NotFound("Номер не найден")
        passport = v.validate_passport(v.require(data, "passport_number"))
        city = v.as_str(v.require(data, "city"), "city")
        arrival = v.validate_date(v.require(data, "arrival_date"))
        days = v.as_int(v.require(data, "days"), "days", 1, 365)

        taken = self.bookings.occupied_place_indexes(room_id)
        free_place = next((i for i in range(1, room["capacity"] + 1) if i not in taken), None)
        if free_place is None:
            raise Conflict("В номере нет свободных мест")

        strategy = PricingFactory.for_type(room["type"])
        payment = strategy.total(room["price_per_day"], days)
        booking = self.bookings.create(
            room_id, actor["uid"], passport, city, free_place, arrival, days, payment
        )
        return dict(booking)

    def cancel(self, actor, booking_id):
        booking = self.bookings.get(booking_id)
        if not booking:
            raise NotFound("Бронь не найдена")
        if actor["role"] == "user" and booking["user_id"] != actor["uid"]:
            raise Forbidden("Это не ваша бронь")
        if actor["role"] == "seller":
            room = self.rooms.get(booking["room_id"])
            hotel = self.hotels.get(room["hotel_id"])
            if hotel["owner_id"] != actor["uid"]:
                raise Forbidden("Эта бронь не в вашем отеле")
        self.bookings.delete(booking_id)


class ReportService:
    """Шесть аналитических запросов из задания «Гостиница»."""

    def __init__(self):
        self.rooms = RoomRepository()
        self.hotels = HotelRepository()
        self.bookings = BookingRepository()
        self.schedules = ScheduleRepository()

    def _hotel_scope(self, actor, hotel_id):
        """Список id отелей, доступных актору (для ограничения отчётов)."""
        if hotel_id is not None:
            hotel = self.hotels.get(hotel_id)
            if not hotel:
                raise NotFound("Отель не найден")
            if actor["role"] == "seller" and hotel["owner_id"] != actor["uid"]:
                raise Forbidden("Это не ваш отель")
            return [hotel_id]
        if actor["role"] == "seller":
            return [h["id"] for h in self.hotels.by_owner(actor["uid"])]
        return [h["id"] for h in self.hotels.all()]

    # 1. Стоимость места для заданного этажа и номера
    def place_cost(self, actor, hotel_id, floor, number):
        self._hotel_scope(actor, hotel_id)
        room = self.rooms.find(hotel_id, floor, number)
        if not room:
            raise NotFound("Номер не найден")
        strategy = PricingFactory.for_type(room["type"])
        return {
            "hotel_id": hotel_id,
            "floor": floor,
            "number": number,
            "type": room["type"],
            "price_per_day": room["price_per_day"],
            "price_per_place": strategy.price_per_place(room["price_per_day"]),
        }

    # 2. Список клиентов, прибывших из заданного города
    def clients_by_city(self, actor, city):
        scope = self._hotel_scope(actor, None)
        result = []
        for hid in scope:
            for b in self.bookings.by_hotel(hid):
                if b["city"].lower() == city.strip().lower():
                    result.append(b)
        return result

    # 3. Кто из служащих убирал номер указанного клиента в заданный день недели
    def who_cleaned(self, actor, booking_id, weekday):
        booking = self.bookings.get(booking_id)
        if not booking:
            raise NotFound("Бронь не найдена")
        room = self.rooms.get(booking["room_id"])
        self._hotel_scope(actor, room["hotel_id"])
        cleaners = self.schedules.cleaners_for(room["hotel_id"], room["floor"], weekday)
        return {
            "booking_id": booking_id,
            "room_number": room["number"],
            "floor": room["floor"],
            "weekday": weekday,
            "cleaners": cleaners,
        }

    # 4. Сколько в гостинице свободных мест и свободных номеров
    def availability(self, actor, hotel_id):
        scope = self._hotel_scope(actor, hotel_id)
        free_places = free_rooms = total_rooms = 0
        for hid in scope:
            for room in self.rooms.by_hotel(hid):
                total_rooms += 1
                occupied = self.rooms.occupied_places(room["id"])
                free_places += room["capacity"] - occupied
                if occupied == 0:
                    free_rooms += 1
        return {"total_rooms": total_rooms, "free_rooms": free_rooms, "free_places": free_places}

    # 5. Клиенты, проживающие в одноместных номерах
    def single_room_clients(self, actor):
        scope = self._hotel_scope(actor, None)
        result = []
        for hid in scope:
            for b in self.bookings.by_hotel(hid):
                if b["type"] == "single":
                    result.append(b)
        return result

    # 6. Общая сумма, выплаченная всеми клиентами
    def total_revenue(self, actor, hotel_id=None):
        scope = self._hotel_scope(actor, hotel_id)
        total = 0.0
        count = 0
        for hid in scope:
            for b in self.bookings.by_hotel(hid):
                total += b["payment"]
                count += 1
        return {"total_revenue": round(total, 2), "bookings": count}
