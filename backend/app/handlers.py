"""Обработчики маршрутов REST API.

Каждый обработчик принимает Request и возвращает JsonResponse.
Бизнес-логика делегируется сервисному слою (Facade).
"""
from .services import (
    AuthService,
    BookingService,
    EmployeeService,
    HotelService,
    ReportService,
    RoomService,
)
from .validation import ValidationError, as_int
from .web import JsonResponse, Router, authenticated, role_required

router = Router()

auth_service = AuthService()
hotel_service = HotelService()
room_service = RoomService()
employee_service = EmployeeService()
booking_service = BookingService()
report_service = ReportService()


def _int(value, field):
    return as_int(value, field)


# ---------- Аутентификация ----------
@router.post("/api/auth/register")
def register(req):
    return JsonResponse(auth_service.register(req.body), 201)


@router.post("/api/auth/login")
def login(req):
    return JsonResponse(auth_service.login(req.body))


@router.get("/api/auth/me")
@authenticated
def me(req):
    return JsonResponse(auth_service.me(req.actor["uid"]))


# ---------- Отели ----------
@router.get("/api/hotels")
@authenticated
def list_hotels(req):
    return JsonResponse(hotel_service.list_for(req.actor))


@router.post("/api/hotels")
@role_required("seller", "admin")
def create_hotel(req):
    return JsonResponse(hotel_service.create(req.actor, req.body), 201)


@router.put("/api/hotels/:id")
@role_required("seller", "admin")
def update_hotel(req):
    return JsonResponse(hotel_service.update(req.actor, _int(req.params["id"], "id"), req.body))


@router.delete("/api/hotels/:id")
@role_required("seller", "admin")
def delete_hotel(req):
    hotel_service.delete(req.actor, _int(req.params["id"], "id"))
    return JsonResponse({"deleted": True})


# ---------- Номера ----------
@router.get("/api/rooms")
@authenticated
def list_rooms(req):
    hotel_id = req.q("hotel_id")
    hotel_id = _int(hotel_id, "hotel_id") if hotel_id else None
    return JsonResponse(room_service.list_for(req.actor, hotel_id))


@router.post("/api/rooms")
@role_required("seller", "admin")
def create_room(req):
    return JsonResponse(room_service.create(req.actor, req.body), 201)


@router.put("/api/rooms/:id")
@role_required("seller", "admin")
def update_room(req):
    return JsonResponse(room_service.update(req.actor, _int(req.params["id"], "id"), req.body))


@router.delete("/api/rooms/:id")
@role_required("seller", "admin")
def delete_room(req):
    room_service.delete(req.actor, _int(req.params["id"], "id"))
    return JsonResponse({"deleted": True})


# ---------- Служащие (приём/увольнение) ----------
@router.get("/api/employees")
@role_required("seller", "admin")
def list_employees(req):
    hotel_id = req.q("hotel_id")
    hotel_id = _int(hotel_id, "hotel_id") if hotel_id else None
    return JsonResponse(employee_service.list_for(req.actor, hotel_id))


@router.post("/api/employees")
@role_required("seller", "admin")
def hire_employee(req):
    return JsonResponse(employee_service.hire(req.actor, req.body), 201)


@router.put("/api/employees/:id")
@role_required("seller", "admin")
def update_employee(req):
    return JsonResponse(employee_service.update(req.actor, _int(req.params["id"], "id"), req.body))


@router.delete("/api/employees/:id")
@role_required("seller", "admin")
def fire_employee(req):
    employee_service.fire(req.actor, _int(req.params["id"], "id"))
    return JsonResponse({"fired": True})


# ---------- Брони ----------
@router.get("/api/bookings")
@authenticated
def list_bookings(req):
    return JsonResponse(booking_service.list_for(req.actor))


@router.post("/api/bookings")
@role_required("user")
def create_booking(req):
    return JsonResponse(booking_service.book(req.actor, req.body), 201)


@router.delete("/api/bookings/:id")
@authenticated
def cancel_booking(req):
    booking_service.cancel(req.actor, _int(req.params["id"], "id"))
    return JsonResponse({"cancelled": True})


# ---------- Отчёты (6 запросов задания) ----------
@router.get("/api/reports/place-cost")
@authenticated
def report_place_cost(req):
    hotel_id = _int(req.q("hotel_id"), "hotel_id")
    floor = _int(req.q("floor"), "floor")
    number = req.q("number")
    if number is None:
        raise ValidationError("Укажите номер (number)")
    return JsonResponse(report_service.place_cost(req.actor, hotel_id, floor, number))


@router.get("/api/reports/clients-by-city")
@role_required("seller", "admin")
def report_clients_by_city(req):
    city = req.q("city")
    if not city:
        raise ValidationError("Укажите город (city)")
    return JsonResponse(report_service.clients_by_city(req.actor, city))


@router.get("/api/reports/who-cleaned")
@role_required("seller", "admin")
def report_who_cleaned(req):
    booking_id = _int(req.q("booking_id"), "booking_id")
    weekday = _int(req.q("weekday"), "weekday")
    return JsonResponse(report_service.who_cleaned(req.actor, booking_id, weekday))


@router.get("/api/reports/availability")
@authenticated
def report_availability(req):
    hotel_id = req.q("hotel_id")
    hotel_id = _int(hotel_id, "hotel_id") if hotel_id else None
    return JsonResponse(report_service.availability(req.actor, hotel_id))


@router.get("/api/reports/single-room-clients")
@role_required("seller", "admin")
def report_single_clients(req):
    return JsonResponse(report_service.single_room_clients(req.actor))


@router.get("/api/reports/total-revenue")
@role_required("seller", "admin")
def report_total_revenue(req):
    hotel_id = req.q("hotel_id")
    hotel_id = _int(hotel_id, "hotel_id") if hotel_id else None
    return JsonResponse(report_service.total_revenue(req.actor, hotel_id))
