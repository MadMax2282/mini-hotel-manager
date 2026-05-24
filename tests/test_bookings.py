# -*- coding: utf-8 -*-
# Тести роботи з бронюваннями і життєвим циклом (check-in/check-out/cancel)

import sqlite3


def _get_id(client, table, col, value):
    db = sqlite3.connect(client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute(f"SELECT id FROM {table} WHERE {col} = ?", (value,)).fetchone()
    db.close()
    return row["id"] if row else None


def _get_room_status(client, room_id):
    db = sqlite3.connect(client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute("SELECT status FROM rooms WHERE id = ?", (room_id,)).fetchone()
    db.close()
    return row["status"] if row else None


def _get_booking_status(client, bid):
    db = sqlite3.connect(client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute("SELECT status FROM bookings WHERE id = ?", (bid,)).fetchone()
    db.close()
    return row["status"] if row else None


def _setup_customer_and_room(client):
    """Заводимо одного клієнта і один номер. Повертаємо їх id."""
    client.post("/customers/new", data={
        "full_name": "Тестовий Клієнт", "phone": "", "email": "", "notes": ""
    })
    client.post("/rooms/new", data={
        "room_number": "TST", "room_type": "single",
        "price_per_night": "1000", "status": "free", "amenities": ""
    })
    cid = _get_id(client, "customers", "full_name", "Тестовий Клієнт")
    rid = _get_id(client, "rooms", "room_number", "TST")
    return cid, rid


def test_create_booking(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    r = admin_client.post("/bookings/new", data={
        "customer_id": cid,
        "room_id": rid,
        "check_in_date": "2026-06-01",
        "check_out_date": "2026-06-05",
        "status": "booked",
        "extra_services_amount": "0",
        "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert r.status_code == 200
    # 4 ночі * 1000 = 4000
    assert b"4000.00" in r.data


def test_checkout_must_be_after_checkin(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    r = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-06-10",
        "check_out_date": "2026-06-10",  # та сама дата
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "Дата виїзду має бути пізніше".encode("utf-8") in r.data

    r2 = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-06-10",
        "check_out_date": "2026-06-09",  # раніше
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "Дата виїзду має бути пізніше".encode("utf-8") in r2.data


def test_overlapping_booking_forbidden(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-07-01", "check_out_date": "2026-07-10",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    # тепер пробуємо забронювати з перетином
    r = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-07-05", "check_out_date": "2026-07-15",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "конфліктують".encode("utf-8") in r.data


def test_non_overlapping_other_room_allowed(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    # ще один номер
    admin_client.post("/rooms/new", data={
        "room_number": "TST2", "room_type": "single",
        "price_per_night": "1000", "status": "free", "amenities": ""
    })
    rid2 = _get_id(admin_client, "rooms", "room_number", "TST2")

    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-08-01", "check_out_date": "2026-08-05",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    # на ці ж дати, але інший номер - має пройти
    r = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid2,
        "check_in_date": "2026-08-01", "check_out_date": "2026-08-05",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "конфліктують".encode("utf-8") not in r.data


def test_booking_after_cancelled_allowed(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-09-01", "check_out_date": "2026-09-05",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    bid = _get_id(admin_client, "bookings", "check_in_date", "2026-09-01")
    # відмінимо
    admin_client.post(f"/bookings/{bid}/cancel")

    # бронюємо ті самі дати - має пройти
    r = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-09-01", "check_out_date": "2026-09-05",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "конфліктують".encode("utf-8") not in r.data


def test_checkin_changes_statuses(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-10-01", "check_out_date": "2026-10-05",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    bid = _get_id(admin_client, "bookings", "check_in_date", "2026-10-01")

    admin_client.post(f"/bookings/{bid}/checkin")
    assert _get_booking_status(admin_client, bid) == "checked_in"
    assert _get_room_status(admin_client, rid) == "occupied"


def test_checkout_changes_statuses(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-10-10", "check_out_date": "2026-10-12",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    bid = _get_id(admin_client, "bookings", "check_in_date", "2026-10-10")
    admin_client.post(f"/bookings/{bid}/checkin")
    admin_client.post(f"/bookings/{bid}/checkout")

    assert _get_booking_status(admin_client, bid) == "checked_out"
    assert _get_room_status(admin_client, rid) == "cleaning"


def test_cancel_changes_statuses(admin_client):
    cid, rid = _setup_customer_and_room(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-11-01", "check_out_date": "2026-11-03",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    bid = _get_id(admin_client, "bookings", "check_in_date", "2026-11-01")
    admin_client.post(f"/bookings/{bid}/cancel")
    assert _get_booking_status(admin_client, bid) == "cancelled"
    # номер має звільнитись
    assert _get_room_status(admin_client, rid) == "free"


def test_back_to_back_dates_allowed(admin_client):
    """Якщо одне бронювання виходить 10-го, можна бронювати з 10-го - конфлікту нема."""
    cid, rid = _setup_customer_and_room(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-12-01", "check_out_date": "2026-12-10",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    r = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-12-10", "check_out_date": "2026-12-15",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "конфліктують".encode("utf-8") not in r.data
