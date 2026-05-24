# -*- coding: utf-8 -*-
# Тести розрахункових функцій (фінанси) і сторінки квитанції

import sqlite3
import pytest

from app import (
    nights_between, calc_base_total, calc_final_total,
    date_ranges_overlap
)


# --- юніт-тести чистих функцій ---

def test_nights_between_basic():
    assert nights_between("2026-01-01", "2026-01-05") == 4


def test_nights_between_one_night():
    assert nights_between("2026-01-01", "2026-01-02") == 1


def test_nights_between_same_day_is_zero():
    # якщо ті самі дати - 0 ночей (а сума 0)
    assert nights_between("2026-01-01", "2026-01-01") == 0


def test_nights_between_negative_returned_as_zero():
    # якщо чомусь виїзд раніше за заїзд - не повертаємо відʼємне
    assert nights_between("2026-01-10", "2026-01-05") == 0


def test_calc_base_total():
    # 3 ночі * 800 = 2400
    assert calc_base_total("2026-02-01", "2026-02-04", 800) == 2400


def test_calc_final_total_with_extras():
    # 2 ночі * 500 = 1000, +200 додатково = 1200
    assert calc_final_total("2026-03-01", "2026-03-03", 500, 200, 0) == 1200


def test_calc_final_total_with_discount():
    # 2 ночі * 500 = 1000, -300 знижка = 700
    assert calc_final_total("2026-03-01", "2026-03-03", 500, 0, 300) == 700


def test_calc_final_total_extras_and_discount():
    # 2 * 500 = 1000, +200 -100 = 1100
    assert calc_final_total("2026-03-01", "2026-03-03", 500, 200, 100) == 1100


def test_final_total_never_negative():
    # 1 ніч * 100 = 100, знижка 500 - не може бути -400, має бути 0
    assert calc_final_total("2026-03-01", "2026-03-02", 100, 0, 500) == 0


def test_overlap_basic():
    # повний перетин
    assert date_ranges_overlap("2026-01-01", "2026-01-10", "2026-01-05", "2026-01-08") is True


def test_overlap_partial():
    assert date_ranges_overlap("2026-01-01", "2026-01-05", "2026-01-04", "2026-01-10") is True


def test_no_overlap_when_back_to_back():
    # виїзд і заїзд в той самий день - не конфлікт
    assert date_ranges_overlap("2026-01-01", "2026-01-05", "2026-01-05", "2026-01-10") is False


def test_no_overlap_when_completely_apart():
    assert date_ranges_overlap("2026-01-01", "2026-01-05", "2026-01-10", "2026-01-15") is False


# --- інтеграційні тести квитанції ---

def _setup(client):
    client.post("/customers/new", data={
        "full_name": "Фін Тест", "phone": "", "email": "", "notes": ""
    })
    client.post("/rooms/new", data={
        "room_number": "FIN", "room_type": "single",
        "price_per_night": "750", "status": "free", "amenities": ""
    })
    db = sqlite3.connect(client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    cid = db.execute("SELECT id FROM customers WHERE full_name = ?", ("Фін Тест",)).fetchone()["id"]
    rid = db.execute("SELECT id FROM rooms WHERE room_number = ?", ("FIN",)).fetchone()["id"]
    db.close()
    return cid, rid


def test_receipt_page_renders(admin_client):
    cid, rid = _setup(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-04-01", "check_out_date": "2026-04-04",
        "status": "booked",
        "extra_services_amount": "150", "discount_amount": "50",
        "payment_status": "unpaid",
    })
    db = sqlite3.connect(admin_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    bid = db.execute("SELECT id FROM bookings WHERE check_in_date = ?",
                     ("2026-04-01",)).fetchone()["id"]
    db.close()

    r = admin_client.get(f"/bookings/{bid}/receipt")
    assert r.status_code == 200
    # 3 ночі * 750 = 2250
    assert b"2250.00" in r.data
    # фінал: 2250 + 150 - 50 = 2350
    assert b"2350.00" in r.data
    assert "Фін Тест".encode("utf-8") in r.data
    assert b"FIN" in r.data


def test_toggle_payment_status(admin_client):
    cid, rid = _setup(admin_client)
    admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "2026-05-01", "check_out_date": "2026-05-03",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    })
    db = sqlite3.connect(admin_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    bid = db.execute("SELECT id FROM bookings WHERE check_in_date = ?",
                     ("2026-05-01",)).fetchone()["id"]
    db.close()

    admin_client.post(f"/bookings/{bid}/pay")
    db = sqlite3.connect(admin_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    status = db.execute("SELECT payment_status FROM bookings WHERE id = ?",
                        (bid,)).fetchone()["payment_status"]
    db.close()
    assert status == "paid"
