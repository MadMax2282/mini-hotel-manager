# -*- coding: utf-8 -*-
# Тести роботи з номерами

def test_rooms_list_opens(admin_client):
    r = admin_client.get("/rooms")
    assert r.status_code == 200
    # сидовані номери мають бути присутні
    assert b"101" in r.data


def test_create_room(admin_client):
    r = admin_client.post(
        "/rooms/new",
        data={
            "room_number": "999",
            "room_type": "double",
            "price_per_night": "1234.50",
            "status": "free",
            "amenities": "Wi-Fi",
        },
        follow_redirects=True
    )
    assert r.status_code == 200
    assert b"999" in r.data


def test_create_duplicate_room_forbidden(admin_client):
    # 101 вже є з сідів
    r = admin_client.post(
        "/rooms/new",
        data={
            "room_number": "101",
            "room_type": "single",
            "price_per_night": "500",
            "status": "free",
            "amenities": "",
        },
        follow_redirects=True
    )
    assert "вже існує".encode("utf-8") in r.data


def test_create_room_zero_price_forbidden(admin_client):
    r = admin_client.post(
        "/rooms/new",
        data={
            "room_number": "888",
            "room_type": "single",
            "price_per_night": "0",
            "status": "free",
            "amenities": "",
        },
        follow_redirects=True
    )
    assert "Ціна має бути більше 0".encode("utf-8") in r.data


def test_create_room_negative_price_forbidden(admin_client):
    r = admin_client.post(
        "/rooms/new",
        data={
            "room_number": "887",
            "room_type": "single",
            "price_per_night": "-100",
            "status": "free",
            "amenities": "",
        },
        follow_redirects=True
    )
    assert "Ціна має бути більше 0".encode("utf-8") in r.data


def test_create_room_invalid_status_forbidden(admin_client):
    r = admin_client.post(
        "/rooms/new",
        data={
            "room_number": "886",
            "room_type": "single",
            "price_per_night": "100",
            "status": "haxxor",
            "amenities": "",
        },
        follow_redirects=True
    )
    assert "Невірний статус".encode("utf-8") in r.data


def test_edit_room(admin_client):
    # створимо
    admin_client.post("/rooms/new", data={
        "room_number": "555", "room_type": "single",
        "price_per_night": "100", "status": "free", "amenities": ""
    })
    # знайдемо id
    from app import create_app
    # простіше - через парсинг сторінки rooms
    r = admin_client.get("/rooms")
    assert b"555" in r.data
    # отримаємо id через SQL
    with admin_client.application.app_context():
        from flask import g
        import sqlite3
        db = sqlite3.connect(admin_client.application.config["DB_PATH"])
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT id FROM rooms WHERE room_number = ?", ("555",)).fetchone()
        rid = row["id"]
        db.close()

    # редагуємо
    r2 = admin_client.post(f"/rooms/{rid}/edit", data={
        "room_number": "555", "room_type": "double",
        "price_per_night": "200", "status": "free", "amenities": "TV"
    }, follow_redirects=True)
    assert r2.status_code == 200
    assert b"double" in r2.data


def test_delete_room_as_admin(admin_client):
    admin_client.post("/rooms/new", data={
        "room_number": "444", "room_type": "single",
        "price_per_night": "100", "status": "free", "amenities": ""
    })
    import sqlite3
    db = sqlite3.connect(admin_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute("SELECT id FROM rooms WHERE room_number = ?", ("444",)).fetchone()
    rid = row["id"]
    db.close()

    r = admin_client.post(f"/rooms/{rid}/delete", follow_redirects=True)
    assert r.status_code == 200
    assert b"444" not in r.data


def test_delete_room_as_manager(manager_client):
    manager_client.post("/rooms/new", data={
        "room_number": "443", "room_type": "single",
        "price_per_night": "100", "status": "free", "amenities": ""
    })
    import sqlite3
    db = sqlite3.connect(manager_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute("SELECT id FROM rooms WHERE room_number = ?", ("443",)).fetchone()
    rid = row["id"]
    db.close()
    r = manager_client.post(f"/rooms/{rid}/delete", follow_redirects=True)
    assert r.status_code == 200
    assert b"443" not in r.data


def test_delete_room_as_staff_forbidden(staff_client):
    # staff не має права створювати взагалі - спробуємо видалити seed-номер
    import sqlite3
    db = sqlite3.connect(staff_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute("SELECT id FROM rooms LIMIT 1").fetchone()
    rid = row["id"]
    db.close()

    r = staff_client.post(f"/rooms/{rid}/delete", follow_redirects=True)
    # має бути redirect на dashboard з помилкою
    assert "Недостатньо прав".encode("utf-8") in r.data


def test_staff_cannot_create_room(staff_client):
    r = staff_client.get("/rooms/new", follow_redirects=True)
    # має бути redirect на dashboard з повідомленням про права
    assert "Недостатньо прав".encode("utf-8") in r.data
