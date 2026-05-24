# -*- coding: utf-8 -*-
# Тести модуля авторизації

def test_login_page_opens(client):
    # сторінка логіну має просто відкритись
    r = client.get("/login")
    assert r.status_code == 200


def test_login_with_correct_password(client):
    r = client.post(
        "/login",
        data={"username": "admin", "password": "admin123"},
        follow_redirects=True
    )
    assert r.status_code == 200
    # після успішного логіну має відкритись дашборд
    assert "Головна панель".encode("utf-8") in r.data


def test_login_with_wrong_password(client):
    r = client.post(
        "/login",
        data={"username": "admin", "password": "wrong_pass"},
        follow_redirects=True
    )
    assert r.status_code == 200
    # має повернутися на форму логіну з помилкою
    assert "Невірний логін або пароль".encode("utf-8") in r.data


def test_login_nonexistent_user(client):
    r = client.post(
        "/login",
        data={"username": "ghost_user_42", "password": "qwerty"},
        follow_redirects=True
    )
    assert "Невірний логін або пароль".encode("utf-8") in r.data


def test_logout(admin_client):
    r = admin_client.get("/logout", follow_redirects=True)
    assert r.status_code == 200
    # після виходу - перенаправлення на login
    # перевіримо що захищені сторінки знов не доступні
    r2 = admin_client.get("/dashboard", follow_redirects=False)
    assert r2.status_code == 302


def test_dashboard_protected_without_login(client):
    # без логіну має кинути на login
    r = client.get("/dashboard", follow_redirects=False)
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]


def test_registration_new_user(client):
    r = client.post(
        "/register",
        data={"username": "newbie", "password": "secret123", "role": "staff"},
        follow_redirects=True
    )
    # після реєстрації - перехід на login
    assert "Реєстрація успішна".encode("utf-8") in r.data
    # перевіримо що можемо увійти
    r2 = client.post(
        "/login",
        data={"username": "newbie", "password": "secret123"},
        follow_redirects=True
    )
    assert "Головна панель".encode("utf-8") in r2.data


def test_registration_duplicate_username(client):
    # admin вже існує (із seed)
    r = client.post(
        "/register",
        data={"username": "admin", "password": "anypass", "role": "staff"},
        follow_redirects=True
    )
    assert "вже існує".encode("utf-8") in r.data


def test_registration_empty_fields(client):
    r = client.post(
        "/register",
        data={"username": "", "password": "", "role": "staff"},
        follow_redirects=True
    )
    assert "обовʼязкові".encode("utf-8") in r.data


def test_registration_short_password(client):
    r = client.post(
        "/register",
        data={"username": "shorty", "password": "1", "role": "staff"},
        follow_redirects=True
    )
    assert "занадто короткий".encode("utf-8") in r.data
