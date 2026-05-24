# -*- coding: utf-8 -*-
# Тести розмежування прав доступу (Role-Based Access Control)

import sqlite3


def _get_first_id(client, table):
    db = sqlite3.connect(client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute(f"SELECT id FROM {table} LIMIT 1").fetchone()
    db.close()
    return row["id"] if row else None


def test_admin_can_access_users(admin_client):
    r = admin_client.get("/users")
    assert r.status_code == 200


def test_manager_cannot_access_users(manager_client):
    r = manager_client.get("/users", follow_redirects=True)
    # за вимогою - менеджер не має доступу до керування користувачами
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_cannot_access_users(staff_client):
    r = staff_client.get("/users", follow_redirects=True)
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_cannot_create_customer(staff_client):
    r = staff_client.get("/customers/new", follow_redirects=True)
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_cannot_delete_customer(staff_client):
    # створимо клієнта руками через БД щоб точно був
    db = sqlite3.connect(staff_client.application.config["DB_PATH"])
    db.execute(
        "INSERT INTO customers (full_name, phone, email, notes) VALUES (?, '', '', '')",
        ("Test Cust",)
    )
    db.commit()
    row = db.execute("SELECT id FROM customers WHERE full_name = ?", ("Test Cust",)).fetchone()
    cid = row[0]
    db.close()

    r = staff_client.post(f"/customers/{cid}/delete", follow_redirects=True)
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_cannot_create_booking(staff_client):
    r = staff_client.get("/bookings/new", follow_redirects=True)
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_cannot_delete_booking(staff_client):
    # створимо бронювання напряму
    db = sqlite3.connect(staff_client.application.config["DB_PATH"])
    db.execute(
        "INSERT INTO customers (full_name) VALUES ('Booking Test')"
    )
    db.execute(
        "INSERT INTO rooms (room_number, room_type, price_per_night, status) "
        "VALUES ('BK', 'single', 100, 'free')"
    )
    cid = db.execute("SELECT id FROM customers WHERE full_name = ?",
                     ("Booking Test",)).fetchone()[0]
    rid = db.execute("SELECT id FROM rooms WHERE room_number = ?", ("BK",)).fetchone()[0]
    db.execute(
        "INSERT INTO bookings (customer_id, room_id, check_in_date, check_out_date, status) "
        "VALUES (?, ?, '2026-01-01', '2026-01-03', 'booked')",
        (cid, rid)
    )
    db.commit()
    bid = db.execute("SELECT id FROM bookings LIMIT 1").fetchone()[0]
    db.close()

    r = staff_client.post(f"/bookings/{bid}/delete", follow_redirects=True)
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_can_view_rooms(staff_client):
    r = staff_client.get("/rooms")
    assert r.status_code == 200


def test_staff_can_change_room_status_only(staff_client):
    # staff відкриває форму для номера, але форма обмежить тільки статусом
    rid = _get_first_id(staff_client, "rooms")
    r = staff_client.get(f"/rooms/{rid}/edit")
    assert r.status_code == 200
    # пробуємо змінити статус на cleaning - має пройти
    r2 = staff_client.post(f"/rooms/{rid}/edit", data={
        "room_number": "anything",  # це поле має ігноруватись для staff
        "room_type": "single",
        "price_per_night": "1",
        "status": "cleaning",
        "amenities": "ignored",
    }, follow_redirects=True)
    assert r2.status_code == 200
    # перевіримо в БД
    db = sqlite3.connect(staff_client.application.config["DB_PATH"])
    row = db.execute("SELECT status FROM rooms WHERE id = ?", (rid,)).fetchone()
    db.close()
    assert row[0] == "cleaning"


def test_staff_cannot_set_invalid_status(staff_client):
    rid = _get_first_id(staff_client, "rooms")
    r = staff_client.post(f"/rooms/{rid}/edit", data={
        "room_number": "x", "room_type": "single",
        "price_per_night": "1", "status": "occupied", "amenities": "",
    }, follow_redirects=True)
    # staff не може ставити occupied
    assert "Staff може встановити лише".encode("utf-8") in r.data


def test_manager_can_create_room(manager_client):
    r = manager_client.post("/rooms/new", data={
        "room_number": "MGR-1", "room_type": "single",
        "price_per_night": "300", "status": "free", "amenities": ""
    }, follow_redirects=True)
    assert b"MGR-1" in r.data


def test_manager_can_create_customer(manager_client):
    r = manager_client.post("/customers/new", data={
        "full_name": "Manager Client", "phone": "", "email": "", "notes": ""
    }, follow_redirects=True)
    assert b"Manager Client" in r.data
