# -*- coding: utf-8 -*-
# Фікстури для pytest. Тут готуємо тестовий клієнт і тимчасову БД.

import os
import sys
import tempfile
import pytest

# щоб тести бачили модуль app.py з кореня проекту
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app


@pytest.fixture
def app(tmp_path):
    """Свіжий застосунок із порожньою тимчасовою БД для кожного тесту."""
    db_file = tmp_path / "test_hotel.db"
    flask_app = create_app(db_path=str(db_file))
    flask_app.config["TESTING"] = True
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


def _login(client, username, password):
    """Хелпер для логіну в тестах."""
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True
    )


@pytest.fixture
def admin_client(client):
    _login(client, "admin", "admin123")
    return client


@pytest.fixture
def manager_client(client):
    _login(client, "manager", "manager123")
    return client


@pytest.fixture
def staff_client(client):
    _login(client, "staff", "staff123")
    return client
