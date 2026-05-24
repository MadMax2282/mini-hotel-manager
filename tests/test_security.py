# -*- coding: utf-8 -*-
# Тести з безпеки: SQL injection, XSS, захист маршрутів, хешування паролів

import sqlite3


def test_sql_injection_in_login(client):
    # пробуємо класичний SQLi
    r = client.post("/login", data={
        "username": "admin' OR '1'='1",
        "password": "anything"
    }, follow_redirects=True)
    # БД має не зламатись і просто не пустити
    assert "Невірний логін або пароль".encode("utf-8") in r.data


def test_sql_injection_in_search(admin_client):
    # пошук клієнтів повинен витримати спецсимволи
    r = admin_client.get("/customers?q=' OR 1=1 -- ")
    assert r.status_code == 200
    # БД має бути ціла - перевіримо що інша сторінка теж відкривається
    r2 = admin_client.get("/rooms")
    assert r2.status_code == 200
    # сидовані номери ще на місці
    assert b"101" in r2.data


def test_xss_in_room_amenities(admin_client):
    payload = "<img src=x onerror=alert(1)>"
    admin_client.post("/rooms/new", data={
        "room_number": "XSS",
        "room_type": "single",
        "price_per_night": "100",
        "status": "free",
        "amenities": payload,
    })
    r = admin_client.get("/rooms")
    # сирий <img onerror> у відповіді бути не повинен
    assert b"<img src=x onerror=alert(1)>" not in r.data
    # екранований варіант - повинен
    assert b"&lt;img" in r.data


def test_xss_in_customer_notes(admin_client):
    payload = "<script>alert('hack')</script>"
    admin_client.post("/customers/new", data={
        "full_name": "Тест XSS",
        "phone": "",
        "email": "",
        "notes": payload,
    })
    r = admin_client.get("/customers")
    assert b"<script>alert('hack')</script>" not in r.data


def test_dashboard_protected(client):
    r = client.get("/dashboard", follow_redirects=False)
    # без авторизації - редірект
    assert r.status_code in (301, 302)


def test_rooms_protected(client):
    r = client.get("/rooms", follow_redirects=False)
    assert r.status_code in (301, 302)


def test_bookings_protected(client):
    r = client.get("/bookings", follow_redirects=False)
    assert r.status_code in (301, 302)


def test_reports_protected(client):
    r = client.get("/reports", follow_redirects=False)
    assert r.status_code in (301, 302)


def test_passwords_are_hashed_in_db(app):
    # підключаємось напряму до БД і перевіряємо що пароль не у відкритому вигляді
    db = sqlite3.connect(app.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT username, password_hash FROM users").fetchall()
    db.close()
    assert len(rows) > 0
    for r in rows:
        # пароль 'admin123' не має бути присутнім у відкритому вигляді
        assert "admin123" not in r["password_hash"]
        assert "manager123" not in r["password_hash"]
        assert "staff123" not in r["password_hash"]
        # стандартний werkzeug хеш починається з 'scrypt:' або 'pbkdf2:'
        assert ("scrypt:" in r["password_hash"]) or ("pbkdf2:" in r["password_hash"])


def test_invalid_date_format_rejected(admin_client):
    # пробуємо подати кривий формат дати
    admin_client.post("/customers/new", data={
        "full_name": "Тест Дата", "phone": "", "email": "", "notes": ""
    })
    admin_client.post("/rooms/new", data={
        "room_number": "DT", "room_type": "single",
        "price_per_night": "100", "status": "free", "amenities": ""
    })
    db = sqlite3.connect(admin_client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    cid = db.execute("SELECT id FROM customers WHERE full_name = ?",
                     ("Тест Дата",)).fetchone()["id"]
    rid = db.execute("SELECT id FROM rooms WHERE room_number = ?",
                     ("DT",)).fetchone()["id"]
    db.close()

    r = admin_client.post("/bookings/new", data={
        "customer_id": cid, "room_id": rid,
        "check_in_date": "not-a-date",
        "check_out_date": "2026-01-01",
        "status": "booked",
        "extra_services_amount": "0", "discount_amount": "0",
        "payment_status": "unpaid",
    }, follow_redirects=True)
    assert "Невірний формат дати".encode("utf-8") in r.data
