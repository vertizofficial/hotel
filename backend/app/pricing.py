"""Расчёт стоимости места в номере.

По заданию: «Оплата за место составляет долю от стоимости номера
в зависимости от количества мест».

Паттерн Strategy: для каждого типа номера — своя стратегия расчёта
цены за место. Паттерн Factory: PricingFactory подбирает стратегию
по типу номера. Это позволяет легко добавлять новые типы/правила
(например, скидки) не меняя остальной код.
"""
from abc import ABC, abstractmethod


# Вместимость (число мест) по типу номера
TYPE_CAPACITY = {"single": 1, "double": 2, "triple": 3}


def capacity_for_type(room_type: str) -> int:
    if room_type not in TYPE_CAPACITY:
        raise ValueError(f"Неизвестный тип номера: {room_type}")
    return TYPE_CAPACITY[room_type]


class PricingStrategy(ABC):
    """Абстрактная стратегия расчёта цены за одно место в сутки."""

    capacity: int = 1

    @abstractmethod
    def price_per_place(self, room_price_per_day: float) -> float:
        ...

    def total(self, room_price_per_day: float, days: int) -> float:
        return round(self.price_per_place(room_price_per_day) * days, 2)


class SinglePricing(PricingStrategy):
    capacity = 1

    def price_per_place(self, room_price_per_day: float) -> float:
        return round(room_price_per_day / self.capacity, 2)


class DoublePricing(PricingStrategy):
    capacity = 2

    def price_per_place(self, room_price_per_day: float) -> float:
        return round(room_price_per_day / self.capacity, 2)


class TriplePricing(PricingStrategy):
    capacity = 3

    def price_per_place(self, room_price_per_day: float) -> float:
        return round(room_price_per_day / self.capacity, 2)


class PricingFactory:
    """Фабрика стратегий ценообразования по типу номера."""

    _registry = {
        "single": SinglePricing,
        "double": DoublePricing,
        "triple": TriplePricing,
    }

    @classmethod
    def for_type(cls, room_type: str) -> PricingStrategy:
        if room_type not in cls._registry:
            raise ValueError(f"Неизвестный тип номера: {room_type}")
        return cls._registry[room_type]()
