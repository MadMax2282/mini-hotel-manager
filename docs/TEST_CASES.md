# Тест-кейси Mini Hotel Manager

| ID | Назва | Передумови | Вхідні дані | Кроки | Очікуваний результат | Статус |
|----|-------|------------|-------------|-------|----------------------|--------|
| TC-01 | Успішний вхід (admin) | Користувач admin існує | admin / admin123 | 1. Відкрити /login<br>2. Ввести логін і пароль<br>3. Натиснути "Увійти" | Перенаправлення на /dashboard | PASSED |
| TC-02 | Невірний пароль | Користувач admin існує | admin / wrong | 1. /login<br>2. Ввести невірний пароль | Повідомлення "Невірний логін або пароль" | PASSED |
| TC-03 | Логін неіснуючого користувача | — | ghost / 123 | 1. /login<br>2. Спроба входу | Повідомлення про помилку | PASSED |
| TC-04 | Logout | Користувач залогінений | — | 1. Натиснути "Вийти" | Сесію очищено, доступ до /dashboard заблоковано | PASSED |
| TC-05 | Захист маршруту /dashboard | Не залогінений | — | 1. Перейти на /dashboard | Редірект на /login | PASSED |
| TC-06 | Реєстрація нового користувача | — | newbie / secret123 / staff | 1. /register<br>2. Заповнити форму | Користувача створено, можна увійти | PASSED |
| TC-07 | Реєстрація з існуючим логіном | admin вже є | admin / new / staff | 1. /register | Повідомлення "вже існує" | PASSED |
| TC-08 | Реєстрація з коротким паролем | — | user / 1 / staff | 1. /register | Повідомлення "Пароль занадто короткий" | PASSED |
| TC-09 | Створення номера (admin) | Авторизація admin | 999 / single / 100 / free | 1. /rooms/new<br>2. Заповнити форму | Номер створено, видно у списку | PASSED |
| TC-10 | Дублікат номера | 101 вже існує | 101 / single / 100 / free | 1. /rooms/new | Помилка "вже існує" | PASSED |
| TC-11 | Ціна = 0 | Авторизація | 888 / single / 0 / free | 1. /rooms/new | Помилка "Ціна має бути більше 0" | PASSED |
| TC-12 | Ціна < 0 | Авторизація | 887 / single / -100 / free | 1. /rooms/new | Помилка про ціну | PASSED |
| TC-13 | Невалідний статус | Авторизація | 886 / single / 100 / haxxor | 1. /rooms/new | Помилка "Невірний статус" | PASSED |
| TC-14 | Видалення номера (staff заборонено) | Залогінений як staff | id існуючого номера | 1. POST /rooms/{id}/delete | Помилка "Недостатньо прав" | PASSED |
| TC-15 | Створення клієнта | Авторизація admin/manager | "Петренко Петро" | 1. /customers/new | Клієнта створено | PASSED |
| TC-16 | Клієнт без ПІБ | — | full_name = пусто | 1. /customers/new | Помилка "ПІБ обовʼязкове" | PASSED |
| TC-17 | Невалідний email | — | full_name = "Тест", email = "not-email" | 1. /customers/new | Помилка "Невалідний email" | PASSED |
| TC-18 | XSS у ПІБ | — | full_name = `<script>alert()</script>` | 1. /customers/new<br>2. /customers | У HTML є екранований текст `&lt;script&gt;`, скрипт не виконується | PASSED |
| TC-19 | Створення бронювання | Є клієнт і номер | дати, customer_id, room_id | 1. /bookings/new | Бронювання створено, відображається сума | PASSED |
| TC-20 | check_out ≤ check_in | Є клієнт і номер | check_in=2026-06-10, check_out=2026-06-10 | 1. /bookings/new | Помилка "Дата виїзду має бути пізніше" | PASSED |
| TC-21 | Перетин дат для одного номера | Є активне бронювання 01-10 | check_in=05, check_out=15 | 1. /bookings/new | Помилка "конфліктують" | PASSED |
| TC-22 | Те саме на іншому номері | Активне бронювання на номері A | дати, room_id = B | 1. /bookings/new | Бронювання створено | PASSED |
| TC-23 | Back-to-back бронювання | Перше бронювання 01-10 | check_in=10, check_out=15 | 1. /bookings/new | Бронювання створено (10 - не конфлікт) | PASSED |
| TC-24 | Бронювання після cancelled | Скасоване бронювання 01-05 | ті ж дати | 1. /bookings/new | Бронювання створено | PASSED |
| TC-25 | Check-in | Бронювання "booked" | id бронювання | 1. POST /bookings/{id}/checkin | Статус бронювання → checked_in, номер → occupied | PASSED |
| TC-26 | Check-out | Бронювання "checked_in" | id | 1. POST /bookings/{id}/checkout | Статус бронювання → checked_out, номер → cleaning | PASSED |
| TC-27 | Cancel | Бронювання "booked" | id | 1. POST /bookings/{id}/cancel | Статус → cancelled, номер → free | PASSED |
| TC-28 | Розрахунок ночей (4 ночі) | — | 2026-01-01 → 2026-01-05 | unit-функція | Результат 4 | PASSED |
| TC-29 | final_total з знижкою | — | 2 ночі × 500, знижка 300 | unit-функція | Результат 700 | PASSED |
| TC-30 | final_total не від'ємний | — | 1 ніч × 100, знижка 500 | unit-функція | Результат 0 | PASSED |
| TC-31 | Сторінка квитанції | Є бронювання | id | 1. /bookings/{id}/receipt | Сторінка відкривається, видно базову і фінальну суму, клієнта, номер | PASSED |
| TC-32 | Перемикання оплати | Бронювання unpaid | id | 1. POST /bookings/{id}/pay | Статус оплати → paid | PASSED |
| TC-33 | Сторінка звітів | Авторизація | — | 1. /reports | Сторінка відкривається, статистика рахується | PASSED |
| TC-34 | Дохід тільки по paid | Є paid і unpaid бронювання | — | 1. /reports | revenue_paid — сума по paid, revenue_expected — по unpaid | PASSED |
| TC-35 | SQL injection у логіні | — | username = `admin' OR '1'='1` | 1. /login | БД не зламана, користувача не пропускає | PASSED |
| TC-36 | SQL injection у пошуку | Авторизація | q = `' OR 1=1 --` | 1. /customers?q=... | Сторінка відкривається, БД ціла | PASSED |
| TC-37 | XSS у amenities | Авторизація | amenities = `<img src=x onerror=alert(1)>` | 1. /rooms/new<br>2. /rooms | Тег екранований у HTML | PASSED |
| TC-38 | Хешування паролів | Користувачі створені | — | Прочитати password_hash з БД | Не містить відкритий пароль; починається з scrypt: або pbkdf2: | PASSED |
| TC-39 | Manager не має доступу до /users | — | роль manager | 1. /users | "Недостатньо прав" | PASSED |
| TC-40 | Admin має доступ до /users | — | роль admin | 1. /users | Сторінка відкривається | PASSED |
| TC-41 | Staff не може видалити клієнта | — | роль staff | 1. POST /customers/{id}/delete | "Недостатньо прав" | PASSED |
| TC-42 | Staff може змінити статус номера | — | роль staff, status=cleaning | 1. /rooms/{id}/edit | Статус оновлюється на cleaning | PASSED |
| TC-43 | Staff не може поставити occupied | — | роль staff, status=occupied | 1. /rooms/{id}/edit | Помилка "Staff може встановити лише" | PASSED |
| TC-44 | Час відповіді dashboard | Авторизація | — | GET /dashboard | < 2 секунди | PASSED |
| TC-45 | 100 запитів dashboard | Авторизація | — | 100 × GET /dashboard | Середній час < 0.5 с | PASSED |
| TC-46 | Невірний формат дати у бронюванні | Є клієнт і номер | check_in="not-a-date" | 1. /bookings/new | Помилка "Невірний формат дати" | PASSED |
| TC-47 | Видалення клієнта з активним бронюванням | Є активне бронювання | id клієнта | 1. POST /customers/{id}/delete | Помилка "Клієнт має активне бронювання" | PASSED |
| TC-48 | Видалення номера з активним бронюванням | Є активне бронювання | id номера | 1. POST /rooms/{id}/delete | Помилка "Не можна видалити" | PASSED |
| TC-49 | Пошук клієнта за частиною ПІБ | Клієнт існує | q = частина імені | 1. /customers?q=... | Клієнт у результаті | PASSED |
| TC-50 | Заповненість на dashboard | Є дані | — | 1. /reports | occupancy = (occupied + booked) / total * 100 | PASSED |
