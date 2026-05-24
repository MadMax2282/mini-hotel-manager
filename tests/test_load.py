# -*- coding: utf-8 -*-
# Простий навантажувальний тест.
# Робимо багато GET-запитів і дивимось, що сервер тримає і середній час відповіді - в адекваті.

import time
import pytest


@pytest.mark.parametrize("path", [
    "/dashboard", "/rooms", "/customers", "/bookings", "/reports"
])
def test_pages_respond_quickly(admin_client, path):
    """Кожна сторінка має відкриватись швидко (одиничний запит)."""
    start = time.time()
    r = admin_client.get(path)
    elapsed = time.time() - start
    assert r.status_code == 200
    # для тестового клієнта це має займати соті секунди, поставимо запас
    assert elapsed < 2.0, f"Сторінка {path} відкрилась за {elapsed:.2f}s - це довго"


def test_dashboard_under_load(admin_client):
    """100 запитів до dashboard - усі мають бути успішні і не повільніше 0.5с в середньому."""
    n = 100
    start = time.time()
    for _ in range(n):
        r = admin_client.get("/dashboard")
        assert r.status_code == 200
    total = time.time() - start
    avg = total / n
    # на тестовому клієнті 0.5с - дуже розслаблений ліміт
    assert avg < 0.5, f"Середній час {avg:.3f}s занадто великий"


def test_mixed_load(admin_client):
    """Імітуємо реальне навантаження - проходимось по основних сторінках по колу."""
    pages = ["/dashboard", "/rooms", "/customers", "/bookings", "/reports"]
    iterations = 20
    start = time.time()
    total_requests = 0
    for _ in range(iterations):
        for p in pages:
            r = admin_client.get(p)
            assert r.status_code == 200
            total_requests += 1
    elapsed = time.time() - start
    avg = elapsed / total_requests
    assert avg < 0.5, f"Середній час {avg:.3f}s - забагато"


def test_login_endpoint_does_not_hang(client):
    """Логін з невірними даними не має зависати."""
    start = time.time()
    for _ in range(20):
        client.post("/login", data={"username": "no", "password": "no"})
    elapsed = time.time() - start
    # 20 невдалих логінів - суто розумний час
    assert elapsed < 10.0
