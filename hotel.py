"""Hotel domain model and booking rules (no GUI code)."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
from datetime import date, datetime
import itertools
import json
import os

# =========================
# Domain Models
# =========================

@dataclass
class Room:
    number: int
    room_type: str          # "Single", "Double", "Suite", etc.
    capacity: int
    price_per_night: float
    is_active: bool = True

@dataclass
class Customer:
    name: str
    phone: str
    email: str

@dataclass
class Payment:
    amount: float
    currency: str = "PKR"
    paid: bool = False
    method: str = "Cash"    # "Cash", "Card", "Online"
    note: str = ""

@dataclass
class Reservation:
    reservation_id: int
    room_number: int
    customer: Customer
    check_in: date
    check_out: date
    total_price: float
    payment: Payment
    status: str = "CONFIRMED"   # "CONFIRMED", "CANCELLED", "CHECKED_IN", "CHECKED_OUT"

    def nights(self) -> int:
        return (self.check_out - self.check_in).days


# =========================
# Business Logic (Service)
# =========================

class Hotel:
    def __init__(self, name: str, tax_rate: float = 0.0, data_path: str = "hotel_data.json"):
        self.name = name
        self.tax_rate = tax_rate
        self._rooms: Dict[int, Room] = {}
        self._reservations: Dict[int, Reservation] = {}
        self._res_id_counter = itertools.count(10001)
        self.data_path = data_path

    # ---------- Persistence ----------
    def save(self) -> None:
        data = {
            "name": self.name,
            "tax_rate": self.tax_rate,
            "rooms": [asdict(r) for r in self._rooms.values()],
            "reservations": [
                {
                    **asdict(res),
                    "check_in": res.check_in.isoformat(),
                    "check_out": res.check_out.isoformat(),
                }
                for res in self._reservations.values()
            ],
            "last_res_id": max([r.reservation_id for r in self._reservations.values()], default=10000)
        }
        tmp = self.data_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.data_path)  # never leave a half-written file behind

    def load(self) -> None:
        if not os.path.exists(self.data_path):
            return
        with open(self.data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.name = data.get("name", self.name)
        self.tax_rate = data.get("tax_rate", self.tax_rate)

        # rooms
        self._rooms = {}
        for r in data.get("rooms", []):
            room = Room(**r)
            self._rooms[room.number] = room

        # reservations
        self._reservations = {}
        for res in data.get("reservations", []):
            cust = Customer(**res["customer"])
            pay = Payment(**res["payment"])
            res_obj = Reservation(
                reservation_id=res["reservation_id"],
                room_number=res["room_number"],
                customer=cust,
                check_in=datetime.fromisoformat(res["check_in"]).date(),
                check_out=datetime.fromisoformat(res["check_out"]).date(),
                total_price=res["total_price"],
                payment=pay,
                status=res.get("status", "CONFIRMED")
            )
            self._reservations[res_obj.reservation_id] = res_obj

        last = data.get("last_res_id", 10000)
        self._res_id_counter = itertools.count(last + 1)

    # ---------- Room Management ----------
    @staticmethod
    def _check_room_values(number: int, capacity: int, price_per_night: float) -> None:
        if number <= 0:
            raise ValueError("Room number must be positive.")
        if capacity < 1:
            raise ValueError("Capacity must be at least 1.")
        if price_per_night <= 0:
            raise ValueError("Price per night must be greater than 0.")

    def add_room(self, number: int, room_type: str, capacity: int, price_per_night: float) -> Room:
        if number in self._rooms:
            raise ValueError("Room number already exists.")
        self._check_room_values(number, capacity, price_per_night)
        room = Room(number, room_type, capacity, price_per_night, True)
        self._rooms[number] = room
        return room

    def update_room(self, number: int, room_type: str, capacity: int, price_per_night: float) -> Room:
        """Change an existing room. Existing reservations keep the price they were booked at."""
        room = self._rooms.get(number)
        if not room:
            raise ValueError("Room not found.")
        self._check_room_values(number, capacity, price_per_night)
        room.room_type, room.capacity, room.price_per_night = room_type, capacity, price_per_night
        return room

    def get_room(self, number: int) -> Optional[Room]:
        return self._rooms.get(number)

    def has_upcoming_reservations(self, number: int, today: Optional[date] = None) -> bool:
        today = today or date.today()
        return any(r.room_number == number and r.status in ("CONFIRMED", "CHECKED_IN") and r.check_out > today
                   for r in self._reservations.values())

    def list_rooms(self, active_only: bool = True) -> List[Room]:
        rooms = list(self._rooms.values())
        return [r for r in rooms if r.is_active] if active_only else rooms

    def set_room_active(self, number: int, active: bool) -> None:
        room = self._rooms.get(number)
        if not room:
            raise ValueError("Room not found.")
        room.is_active = active

    # ---------- Availability & Pricing ----------
    @staticmethod
    def _dates_overlap(a_start: date, a_end: date, b_start: date, b_end: date) -> bool:
        return (a_start < b_end) and (b_start < a_end)  # [start, end)

    def is_room_available(self, room_number: int, check_in: date, check_out: date, exclude_res_id: Optional[int] = None) -> bool:
        room = self._rooms.get(room_number)
        if not room or not room.is_active:
            return False
        for res in self._reservations.values():
            if res.room_number != room_number:
                continue
            if exclude_res_id and res.reservation_id == exclude_res_id:
                continue
            if res.status in ("CANCELLED",):
                continue
            if Hotel._dates_overlap(check_in, check_out, res.check_in, res.check_out):
                return False
        return True

    def available_rooms(self, check_in: date, check_out: date, min_capacity: int = 1, room_type: Optional[str] = None) -> List[Room]:
        results = []
        for room in self.list_rooms(active_only=True):
            if room.capacity < min_capacity:
                continue
            if room_type and room.room_type.lower() != room_type.lower():
                continue
            if self.is_room_available(room.number, check_in, check_out):
                results.append(room)
        return results

    def compute_price(self, room_number: int, check_in: date, check_out: date) -> float:
        room = self._rooms.get(room_number)
        if not room:
            raise ValueError("Room not found.")
        nights = (check_out - check_in).days
        if nights <= 0:
            raise ValueError("Check-out must be after check-in (>=1 night).")
        base = room.price_per_night * nights
        tax = base * self.tax_rate
        return round(base + tax, 2)

    # ---------- Reservations ----------
    def create_reservation(self, room_number: int, customer: Customer, check_in: date, check_out: date, pay_method: str = "Cash") -> Reservation:
        if not customer.name.strip():
            raise ValueError("Guest name is required.")
        if check_out <= check_in:
            raise ValueError("Check-out must be after check-in (>=1 night).")
        if not self.is_room_available(room_number, check_in, check_out):
            raise ValueError("Room not available for the selected dates.")
        total = self.compute_price(room_number, check_in, check_out)
        payment = Payment(amount=total, currency="PKR", paid=False, method=pay_method)
        res_id = next(self._res_id_counter)
        res = Reservation(
            reservation_id=res_id,
            room_number=room_number,
            customer=customer,
            check_in=check_in,
            check_out=check_out,
            total_price=total,
            payment=payment,
            status="CONFIRMED"
        )
        self._reservations[res_id] = res
        return res

    def list_reservations(self, active_only: bool = False) -> List[Reservation]:
        items = list(self._reservations.values())
        if active_only:
            items = [r for r in items if r.status not in ("CANCELLED",)]
        return sorted(items, key=lambda r: (r.check_in, r.room_number))

    def get_reservation(self, res_id: int) -> Optional[Reservation]:
        return self._reservations.get(res_id)

    def cancel_reservation(self, res_id: int) -> None:
        res = self._reservations.get(res_id)
        if not res:
            raise ValueError("Reservation not found.")
        if res.status != "CONFIRMED":
            raise ValueError(f"Only confirmed reservations can be cancelled. Current status: {res.status}")
        res.status = "CANCELLED"

    def record_payment(self, res_id: int, note: str = "") -> None:
        res = self._reservations.get(res_id)
        if not res:
            raise ValueError("Reservation not found.")
        if res.status == "CANCELLED":
            raise ValueError("Cannot take payment for a cancelled reservation.")
        if res.payment.paid:
            raise ValueError("Payment already recorded.")
        res.payment.paid = True
        res.payment.note = note

    def check_in(self, res_id: int, today: Optional[date] = None) -> None:
        res = self._reservations.get(res_id)
        if not res:
            raise ValueError("Reservation not found.")
        if res.status != "CONFIRMED":
            raise ValueError(f"Cannot check-in. Current status: {res.status}")
        today = today or date.today()
        if not (res.check_in <= today < res.check_out):
            raise ValueError("Check-in allowed only during the reservation window.")
        res.status = "CHECKED_IN"

    def check_out(self, res_id: int) -> None:
        res = self._reservations.get(res_id)
        if not res:
            raise ValueError("Reservation not found.")
        if res.status != "CHECKED_IN":
            raise ValueError(f"Only checked-in guests can check out. Current status: {res.status}")
        res.status = "CHECKED_OUT"
