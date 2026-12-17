from datetime import date

import pytest

from hotel import Customer, Hotel

D = date(2026, 3, 1)


def d(day):
    return date(2026, 3, day)


@pytest.fixture
def hotel(tmp_path):
    h = Hotel("Test", tax_rate=0.1, data_path=str(tmp_path / "data.json"))
    h.add_room(101, "Single", 1, 1000.0)
    h.add_room(102, "Double", 2, 2000.0)
    return h


def guest():
    return Customer("Ali", "0300", "ali@example.com")


def test_price_includes_tax(hotel):
    assert hotel.compute_price(101, d(1), d(4)) == 3300.0


def test_overlapping_booking_rejected_but_back_to_back_allowed(hotel):
    hotel.create_reservation(101, guest(), d(1), d(4))
    with pytest.raises(ValueError):
        hotel.create_reservation(101, guest(), d(3), d(5))
    hotel.create_reservation(101, guest(), d(4), d(6))  # checkout day = next check-in day


def test_availability_filters(hotel):
    hotel.create_reservation(101, guest(), d(1), d(4))
    assert [r.number for r in hotel.available_rooms(d(2), d(3))] == [102]
    assert [r.number for r in hotel.available_rooms(d(5), d(6), min_capacity=2)] == [102]
    assert [r.number for r in hotel.available_rooms(d(5), d(6), room_type="single")] == [101]


def test_cancelled_booking_frees_the_room(hotel):
    res = hotel.create_reservation(101, guest(), d(1), d(4))
    hotel.cancel_reservation(res.reservation_id)
    hotel.create_reservation(101, guest(), d(1), d(4))


def test_inactive_room_not_bookable(hotel):
    hotel.set_room_active(101, False)
    with pytest.raises(ValueError):
        hotel.create_reservation(101, guest(), d(1), d(2))


@pytest.mark.parametrize("ci,co", [(d(4), d(4)), (d(5), d(4))])
def test_zero_or_negative_nights_rejected(hotel, ci, co):
    with pytest.raises(ValueError):
        hotel.create_reservation(101, guest(), ci, co)


def test_blank_guest_name_rejected(hotel):
    with pytest.raises(ValueError):
        hotel.create_reservation(101, Customer("  ", "", ""), d(1), d(2))


def test_status_lifecycle(hotel):
    res = hotel.create_reservation(101, guest(), d(1), d(4))
    rid = res.reservation_id
    with pytest.raises(ValueError):
        hotel.check_out(rid)                       # can't check out before checking in
    with pytest.raises(ValueError):
        hotel.check_in(rid, today=d(5))            # outside the stay
    hotel.check_in(rid, today=d(2))
    with pytest.raises(ValueError):
        hotel.cancel_reservation(rid)              # can't cancel a guest who is in the room
    hotel.check_out(rid)
    assert res.status == "CHECKED_OUT"
    with pytest.raises(ValueError):
        hotel.cancel_reservation(rid)


def test_payment_rules(hotel):
    res = hotel.create_reservation(101, guest(), d(1), d(2))
    hotel.record_payment(res.reservation_id, "cash at desk")
    with pytest.raises(ValueError):
        hotel.record_payment(res.reservation_id)   # no double payment
    other = hotel.create_reservation(102, guest(), d(1), d(2))
    hotel.cancel_reservation(other.reservation_id)
    with pytest.raises(ValueError):
        hotel.record_payment(other.reservation_id)


def test_update_room_keeps_booked_price(hotel):
    res = hotel.create_reservation(101, guest(), d(1), d(3))
    hotel.update_room(101, "Single", 1, 5000.0)
    assert res.total_price == 2200.0
    assert hotel.compute_price(101, d(1), d(3)) == 11000.0


@pytest.mark.parametrize("cap,price", [(0, 1000.0), (1, 0.0), (1, -5.0)])
def test_invalid_room_values(hotel, cap, price):
    with pytest.raises(ValueError):
        hotel.add_room(301, "Suite", cap, price)


def test_upcoming_reservations(hotel):
    hotel.create_reservation(101, guest(), d(10), d(12))
    assert hotel.has_upcoming_reservations(101, today=d(1))
    assert not hotel.has_upcoming_reservations(101, today=d(12))
    assert not hotel.has_upcoming_reservations(102, today=d(1))


def test_save_and_load_round_trip(hotel):
    res = hotel.create_reservation(102, guest(), d(1), d(3))
    hotel.record_payment(res.reservation_id, "card")
    hotel.save()
    again = Hotel("x", data_path=hotel.data_path)
    again.load()
    loaded = again.get_reservation(res.reservation_id)
    assert loaded.total_price == res.total_price and loaded.payment.paid and loaded.check_in == d(1)
    assert again.tax_rate == 0.1
    new = again.create_reservation(101, guest(), d(1), d(2))
    assert new.reservation_id == res.reservation_id + 1   # ids keep counting after a reload
