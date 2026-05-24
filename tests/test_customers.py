# -*- coding: utf-8 -*-
# Тести роботи з клієнтами

import sqlite3


def _get_customer_id(client, full_name):
    db = sqlite3.connect(client.application.config["DB_PATH"])
    db.row_factory = sqlite3.Row
    row = db.execute(
        "SELECT id FROM customers WHERE full_name = ?", (full_name,)
    ).fetchone()
    db.close()
    return row["id"] if row else None


def test_customers_list_opens(admin_client):
    r = admin_client.get("/customers")
    assert r.status_code == 200


def test_create_customer(admin_client):
    r = admin_client.post(
        "/customers/new",
        data={
            "full_name": "Петренко Петро Петрович",
            "phone": "+380501234567",
            "email": "petro@example.com",
            "notes": "",
        },
        follow_redirects=True
    )
    assert r.status_code == 200
    assert "Петренко Петро Петрович".encode("utf-8") in r.data


def test_create_customer_empty_name(admin_client):
    r = admin_client.post(
        "/customers/new",
        data={"full_name": "  ", "phone": "", "email": "", "notes": ""},
        follow_redirects=True
    )
    assert "ПІБ обовʼязкове".encode("utf-8") in r.data


def test_create_customer_invalid_email(admin_client):
    r = admin_client.post(
        "/customers/new",
        data={
            "full_name": "Тест",
            "phone": "",
            "email": "not-an-email",
            "notes": ""
        },
        follow_redirects=True
    )
    assert "Невалідний email".encode("utf-8") in r.data


def test_edit_customer(admin_client):
    admin_client.post("/customers/new", data={
        "full_name": "Сидоров Іван", "phone": "", "email": "", "notes": ""
    })
    cid = _get_customer_id(admin_client, "Сидоров Іван")
    r = admin_client.post(f"/customers/{cid}/edit", data={
        "full_name": "Сидоров Іван Олександрович",
        "phone": "+380501112233",
        "email": "",
        "notes": "VIP"
    }, follow_redirects=True)
    assert r.status_code == 200
    assert "Сидоров Іван Олександрович".encode("utf-8") in r.data


def test_delete_customer(admin_client):
    admin_client.post("/customers/new", data={
        "full_name": "Тимчасовий Клієнт", "phone": "", "email": "", "notes": ""
    })
    cid = _get_customer_id(admin_client, "Тимчасовий Клієнт")
    r = admin_client.post(f"/customers/{cid}/delete", follow_redirects=True)
    assert "Тимчасовий Клієнт".encode("utf-8") not in r.data


def test_xss_in_customer_name_is_escaped(admin_client):
    # пробуємо вставити скрипт - у HTML він має бути екранований Jinja автоматично
    payload = "<script>alert('xss')</script>"
    admin_client.post("/customers/new", data={
        "full_name": payload, "phone": "", "email": "", "notes": ""
    })
    r = admin_client.get("/customers")
    # сирий тег <script> не має зʼявитись в HTML
    assert b"<script>alert('xss')</script>" not in r.data
    # але екранований варіант має бути
    assert b"&lt;script&gt;" in r.data


def test_search_by_name(admin_client):
    admin_client.post("/customers/new", data={
        "full_name": "УнікальнеПрізвищеТест", "phone": "", "email": "", "notes": ""
    })
    r = admin_client.get("/customers?q=УнікальнеПрізвищеТест")
    assert "УнікальнеПрізвищеТест".encode("utf-8") in r.data
