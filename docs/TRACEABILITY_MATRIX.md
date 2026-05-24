# Матриця відповідності вимог (Traceability Matrix)

У таблиці нижче кожна вимога з REQUIREMENTS.md співставлена з місцем у коді,
де вона реалізована, і з тестом / тест-кейсом, який її перевіряє.

## Функціональні вимоги

### Авторизація і користувачі

| Вимога | Модуль / маршрут у `app.py` | Тест-кейс | Pytest |
|--------|------------------------------|-----------|--------|
| FR-AUTH-01 | `register()` | TC-01 | `tests/test_auth.py::test_register_new_user` |
| FR-AUTH-02 | `login()` | TC-02 | `tests/test_auth.py::test_login_with_correct_password` |
| FR-AUTH-03 | `login()` | TC-03 | `tests/test_auth.py::test_login_with_wrong_password` |
| FR-AUTH-04 | `logout()` | TC-04 | `tests/test_auth.py::test_logout` |
| FR-AUTH-05 | `register()`, `init_db()` | TC-05 | `tests/test_security.py::test_password_is_hashed` |
| FR-AUTH-06 | `role_required()`, `init_db()` | TC-06 | `tests/test_rbac.py::test_admin_can_access_users_page` |

### Управління номерами

| Вимога | Модуль / маршрут | Тест-кейс | Pytest |
|--------|------------------|-----------|--------|
| FR-ROOM-01 | `room_new()`, `room_edit()`, `room_delete()` | TC-07, TC-08 | `tests/test_rooms.py::test_create_room`, `test_edit_room`, `test_delete_room_as_admin` |
| FR-ROOM-02 | `room_edit()` (роль staff) | TC-09 | `tests/test_rbac.py::test_staff_cannot_delete_room`, `tests/test_rooms.py::test_staff_can_change_status_to_cleaning` |
| FR-ROOM-03 | `room_new()` (UNIQUE у схемі) | TC-10 | `tests/test_rooms.py::test_duplicate_room_number_forbidden` |
| FR-ROOM-04 | `room_new()` (валідація ціни) | TC-11 | `tests/test_rooms.py::test_price_must_be_positive` |
| FR-ROOM-05 | `room_edit()` (білий список статусів) | TC-12 | `tests/test_rooms.py::test_invalid_status_rejected` |
| FR-ROOM-06 | `room_new()` (білий список типів) | TC-13 | `tests/test_rooms.py::test_invalid_room_type_rejected` |

### Управління клієнтами

| Вимога | Модуль / маршрут | Тест-кейс | Pytest |
|--------|------------------|-----------|--------|
| FR-CUST-01 | `customer_new()`, `customer_edit()`, `customer_delete()` | TC-14, TC-15 | `tests/test_customers.py::test_create_customer`, `test_edit_customer`, `test_delete_customer` |
| FR-CUST-02 | `customer_new()` (валідація) | TC-16 | `tests/test_customers.py::test_full_name_required` |
| FR-CUST-03 | `is_valid_email()` | TC-17 | `tests/test_customers.py::test_invalid_email_rejected` |
| FR-CUST-04 | Jinja2 autoescape | TC-18 | `tests/test_security.py::test_xss_in_customer_name_escaped` |
| FR-CUST-05 | `customers_list()` (пошук) | TC-19 | `tests/test_customers.py::test_search_customer_by_phone` |

### Бронювання

| Вимога | Модуль / маршрут | Тест-кейс | Pytest |
|--------|------------------|-----------|--------|
| FR-BOOK-01 | `booking_new()`, `booking_edit()`, `booking_delete()` | TC-20 | `tests/test_bookings.py::test_create_booking` |
| FR-BOOK-02 | `booking_new()` (`check_out > check_in`) | TC-21 | `tests/test_bookings.py::test_checkout_must_be_after_checkin` |
| FR-BOOK-03 | `has_date_conflict()` | TC-22 | `tests/test_bookings.py::test_overlapping_dates_forbidden` |
| FR-BOOK-04 | `has_date_conflict()` (фільтрує cancelled / checked_out) | TC-23 | `tests/test_bookings.py::test_can_book_after_cancelled` |
| FR-BOOK-05 | `date_ranges_overlap()` (інтервал [start, end)) | TC-24 | `tests/test_bookings.py::test_back_to_back_booking_allowed` |
| FR-BOOK-06 | `booking_check_in()` | TC-25 | `tests/test_bookings.py::test_check_in_updates_statuses` |
| FR-BOOK-07 | `booking_check_out()` | TC-26 | `tests/test_bookings.py::test_check_out_updates_statuses` |
| FR-BOOK-08 | `booking_cancel()` | TC-27 | `tests/test_bookings.py::test_cancel_frees_the_room` |

### Фінанси і квитанція

| Вимога | Модуль / маршрут | Тест-кейс | Pytest |
|--------|------------------|-----------|--------|
| FR-FIN-01 | `nights_between()` | TC-28 | `tests/test_finance.py::test_nights_between_basic` |
| FR-FIN-02 | `calc_base_total()` | TC-29 | `tests/test_finance.py::test_base_total_calculation` |
| FR-FIN-03 | `calc_final_total()` | TC-30 | `tests/test_finance.py::test_final_total_with_extras_and_discount` |
| FR-FIN-04 | `calc_final_total()` (`max(total, 0)`) | TC-31 | `tests/test_finance.py::test_final_total_never_negative` |
| FR-FIN-05 | `receipt()` + `templates/receipt.html` | TC-32 | `tests/test_finance.py::test_receipt_page_contains_required_fields` |
| FR-FIN-06 | `booking_pay()` | TC-33 | `tests/test_finance.py::test_mock_payment_toggle` |

### Звіти і dashboard

| Вимога | Модуль / маршрут | Тест-кейс | Pytest |
|--------|------------------|-----------|--------|
| FR-REP-01..06 | `reports()` + `templates/reports.html` | TC-34, TC-35 | `tests/test_finance.py::test_reports_page_opens`, `tests/test_finance.py::test_revenue_only_counts_paid` |
| FR-DASH-01..03 | `dashboard()` + `templates/dashboard.html` | TC-36 | `tests/test_auth.py::test_dashboard_requires_login`, `tests/test_load.py::test_dashboard_response_time` |

## Нефункціональні вимоги

| Вимога | Як реалізовано | Тест-кейс | Pytest |
|--------|----------------|-----------|--------|
| NFR-01 | Українські рядки в шаблонах і повідомленнях | TC-37 | вручну (UI) |
| NFR-02 | Простий Flask + SQLite, без важких залежностей | TC-38 | `tests/test_load.py::test_dashboard_response_time`, `test_average_response_under_threshold` |
| NFR-03 | `werkzeug.security.generate_password_hash` | TC-05 | `tests/test_security.py::test_password_is_hashed` |
| NFR-04 | Скрізь `cur.execute("... ?", (...))` | TC-39 | `tests/test_security.py::test_sql_injection_in_login`, `test_sql_injection_in_search` |
| NFR-05 | Jinja2 з autoescape за замовчуванням | TC-18 | `tests/test_security.py::test_xss_in_customer_name_escaped`, `test_xss_in_room_amenities_escaped` |
| NFR-06 | Декоратор `login_required` | TC-40 | `tests/test_auth.py::test_dashboard_requires_login`, `tests/test_security.py::test_protected_routes_redirect` |
| NFR-07 | `sqlite3` stdlib, без зовнішніх БД | — | перевіряється запуском |
| NFR-08 | pytest --cov показує 83% | — | `pytest --cov=app` |
| NFR-09 | Перевірки в `room_new()`, `customer_new()`, `booking_new()` | TC-11, TC-16, TC-21 | відповідні тести валідації |
| NFR-10 | Простий шаблон з верхнім меню і таблицями | — | вручну (UI) |
