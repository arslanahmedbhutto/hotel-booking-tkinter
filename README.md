# Hotel Booking System (Python, Tkinter)

A desktop app for running a small hotel's front desk. Staff can manage rooms, search availability for a stay, book guests, take payment, and move each reservation through check-in and check-out. Data is saved to a JSON file after every change.

![Availability and booking](docs/availability.png)

| Reservations and payments | Rooms |
|---|---|
| ![Reservations](docs/reservations.png) | ![Rooms](docs/rooms.png) |

## Features

- **Rooms:** add or edit rooms (type, capacity, price per night), and deactivate a room. The app warns you if the room has upcoming bookings.
- **Availability search:** enter check-in and check-out dates, a minimum capacity and an optional room type. The results show each room's total price including tax. Clicking a room fills in the booking form.
- **Bookings:**
  - Stays are counted from check-in up to, but not including, check-out, so a room can be booked by one guest the day another checks out.
  - Double bookings are rejected, and a cancelled booking frees the room again.
- **Reservation lifecycle:**
  - `CONFIRMED` → `CHECKED_IN` → `CHECKED_OUT`, or `CONFIRMED` → `CANCELLED`.
  - Check-in is only allowed during the stay.
  - Payment can be recorded once, and never for a cancelled booking.
- **Saving:**
  - Every change is written to `hotel_data.json`, through a temporary file so a crash can't corrupt it.
  - The tax rate can be changed under Settings.

## Design

| File | Role |
|---|---|
| `hotel.py` | Domain model (dataclasses `Room`, `Customer`, `Payment`, `Reservation`) and the `Hotel` class that holds the booking rules. It has no GUI code, so it is fully testable. |
| `app.py` | The Tkinter / ttk interface (three tabs). It only calls `Hotel` methods. |
| `tests/test_hotel.py` | 16 pytest tests covering pricing, overlap rules, filters, the status lifecycle, payments, validation and save/load. |

## Run it

Needs Python 3.9+ (Tkinter is included in the standard Windows and macOS installers).

```bash
python app.py
```

The first run creates four demo rooms.

```bash
pip install pytest
pytest -q
```

## Changes from the first version

The original was a single 640-line file. While splitting it into a domain module and a GUI module, I fixed these bugs:

- Room numbers were never shown in the Rooms table or the availability results, so you had to guess which room was which.
- The "Add / Update Room" form couldn't update a room.
- You could cancel a reservation after the guest had checked out, check a guest out without checking them in, and record payment for a cancelled booking.
- Data was only saved if you remembered to press Save before closing.
- Rooms could be created with zero capacity or a zero or negative price.
