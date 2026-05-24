import os
import sqlite3
from datetime import datetime, date
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, g, abort
)
from werkzeug.security import generate_password_hash, check_password_hash


# --- конфіг ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "hotel.db")

# дозволені статуси номерів - тримаємо в константах щоб не плутатись
ROOM_STATUSES = ("free", "booked", "occupied", "cleaning", "maintenance")
ROOM_TYPES = ("single", "double", "suite")
BOOKING_STATUSES = ("booked", "checked_in", "checked_out", "cancelled")
PAYMENT_STATUSES = ("unpaid", "paid")
USER_ROLES = ("admin", "manager", "staff")


def create_app(db_path=None):
    app = Flask(__name__)
    app.secret_key = "dev-secret-please-change-in-prod"  # для прода поміняти

    # дозволяємо передати кастомний шлях до БД
    app.config["DB_PATH"] = db_path or DB_PATH

    # БД
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
            # вмикаємо foreign keys, бо sqlite за замовч. їх ігнорить
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(error):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        cur = db.cursor()
        cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'staff',
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT UNIQUE NOT NULL,
            room_type TEXT NOT NULL,
            price_per_night REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'free',
            amenities TEXT
        );

        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            check_in_date TEXT NOT NULL,
            check_out_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'booked',
            extra_services_amount REAL NOT NULL DEFAULT 0,
            discount_amount REAL NOT NULL DEFAULT 0,
            payment_status TEXT NOT NULL DEFAULT 'unpaid',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id),
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        );
        """)
        db.commit()

    def seed_users():
        db = get_db()
        cur = db.execute("SELECT COUNT(*) AS c FROM users")
        if cur.fetchone()["c"] == 0:
            users = [
                ("admin", "admin123", "admin"),
                ("manager", "manager123", "manager"),
                ("staff", "staff123", "staff"),
            ]
            for u, p, r in users:
                db.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                    (u, generate_password_hash(p), r)
                )
            db.commit()

    def seed_demo_data():
        db = get_db()
        if db.execute("SELECT COUNT(*) AS c FROM rooms").fetchone()["c"] == 0:
            rooms = [
                ("101", "single", 800, "free", "Wi-Fi, ТВ"),
                ("102", "single", 850, "free", "Wi-Fi, ТВ, мінібар"),
                ("201", "double", 1400, "free", "Wi-Fi, ТВ, кондиціонер"),
                ("202", "double", 1500, "free", "Wi-Fi, ТВ, балкон"),
                ("301", "suite", 2800, "free", "Wi-Fi, ТВ, джакузі, балкон"),
            ]
            db.executemany(
                "INSERT INTO rooms (room_number, room_type, price_per_night, status, amenities)"
                " VALUES (?,?,?,?,?)", rooms
            )
        if db.execute("SELECT COUNT(*) AS c FROM customers").fetchone()["c"] == 0:
            customers = [
                ("Шевченко Тарас Іванович", "+380501112233", "taras@example.com", ""),
                ("Франко Іван Якович", "+380672223344", "ivan@example.com", "VIP"),
                ("Українка Леся", "+380933334455", "lesya@example.com", ""),
            ]
            db.executemany(
                "INSERT INTO customers (full_name, phone, email, notes) VALUES (?,?,?,?)",
                customers
            )
        db.commit()

    # автоматично готуємо БД при старті
    with app.app_context():
        init_db()
        seed_users()
        seed_demo_data()

    #  допоміжні штуки для авторизації
    def current_user():
        uid = session.get("user_id")
        if not uid:
            return None
        row = get_db().execute(
            "SELECT id, username, role FROM users WHERE id = ?", (uid,)
        ).fetchone()
        return row

    def login_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if current_user() is None:
                flash("Спочатку увійдіть у систему", "error")
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapper

    def role_required(*allowed_roles):
        def deco(view):
            @wraps(view)
            def wrapper(*args, **kwargs):
                user = current_user()
                if user is None:
                    flash("Спочатку увійдіть у систему", "error")
                    return redirect(url_for("login"))
                if user["role"] not in allowed_roles:
                    flash("Недостатньо прав для цієї дії", "error")
                    return redirect(url_for("dashboard"))
                return view(*args, **kwargs)
            return wrapper
        return deco

    @app.context_processor
    def inject_user():
        # робимо current_user доступним у всіх шаблонах
        return {"user": current_user()}

    # АВТОРИЗАЦІЯ
    @app.route("/")
    def index():
        if current_user():
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""
            # параметризований запит - захист від SQLi
            row = get_db().execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if row and check_password_hash(row["password_hash"], password):
                session.clear()
                session["user_id"] = row["id"]
                flash("Вхід виконано", "success")
                return redirect(url_for("dashboard"))
            flash("Невірний логін або пароль", "error")
        return render_template("login.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""
            role = request.form.get("role") or "staff"

            if not username or not password:
                flash("Логін і пароль обовʼязкові", "error")
                return render_template("register.html")
            if role not in USER_ROLES:
                role = "staff"
            if len(password) < 4:
                flash("Пароль занадто короткий", "error")
                return render_template("register.html")

            db = get_db()
            exists = db.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()
            if exists:
                flash("Такий користувач вже існує", "error")
                return render_template("register.html")

            db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), role)
            )
            db.commit()
            flash("Реєстрація успішна, увійдіть", "success")
            return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Ви вийшли з системи", "success")
        return redirect(url_for("login"))

    # DASHBOARD
    @app.route("/dashboard")
    @login_required
    def dashboard():
        db = get_db()
        stats = {
            "rooms_total": db.execute("SELECT COUNT(*) c FROM rooms").fetchone()["c"],
            "rooms_occupied": db.execute(
                "SELECT COUNT(*) c FROM rooms WHERE status = 'occupied'"
            ).fetchone()["c"],
            "rooms_cleaning": db.execute(
                "SELECT COUNT(*) c FROM rooms WHERE status = 'cleaning'"
            ).fetchone()["c"],
            "active_bookings": db.execute(
                "SELECT COUNT(*) c FROM bookings WHERE status IN ('booked','checked_in')"
            ).fetchone()["c"],
        }
        active = db.execute("""
            SELECT b.*, c.full_name, r.room_number
            FROM bookings b
            JOIN customers c ON c.id = b.customer_id
            JOIN rooms r ON r.id = b.room_id
            WHERE b.status IN ('booked','checked_in')
            ORDER BY b.check_in_date DESC LIMIT 10
        """).fetchall()
        cleaning_rooms = db.execute(
            "SELECT * FROM rooms WHERE status = 'cleaning' ORDER BY room_number"
        ).fetchall()
        return render_template(
            "dashboard.html", stats=stats, active=active, cleaning_rooms=cleaning_rooms
        )

    # ============================================================
    # НОМЕРИ
    # ============================================================
    @app.route("/rooms")
    @login_required
    def rooms_list():
        rooms = get_db().execute("SELECT * FROM rooms ORDER BY room_number").fetchall()
        return render_template("rooms.html", rooms=rooms)

    @app.route("/rooms/new", methods=["GET", "POST"])
    @role_required("admin", "manager")
    def room_new():
        if request.method == "POST":
            err = _save_room(None)
            if err:
                flash(err, "error")
                return render_template("room_form.html", room=None)
            flash("Номер створено", "success")
            return redirect(url_for("rooms_list"))
        return render_template("room_form.html", room=None)

    @app.route("/rooms/<int:room_id>/edit", methods=["GET", "POST"])
    @login_required
    def room_edit(room_id):
        user = current_user()
        db = get_db()
        room = db.execute("SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()
        if not room:
            abort(404)

        # staff може тільки міняти статус, тому обмежимо форму
        if request.method == "POST":
            if user["role"] == "staff":
                # дозволяємо тільки зміну статусу на cleaning/free/maintenance
                new_status = request.form.get("status")
                if new_status not in ("cleaning", "free", "maintenance"):
                    flash("Staff може встановити лише cleaning/free/maintenance", "error")
                    return render_template("room_form.html", room=room)
                db.execute("UPDATE rooms SET status = ? WHERE id = ?", (new_status, room_id))
                db.commit()
                flash("Статус оновлено", "success")
                return redirect(url_for("rooms_list"))
            else:
                err = _save_room(room_id)
                if err:
                    flash(err, "error")
                    return render_template("room_form.html", room=room)
                flash("Зміни збережено", "success")
                return redirect(url_for("rooms_list"))
        return render_template("room_form.html", room=room)

    @app.route("/rooms/<int:room_id>/delete", methods=["POST"])
    @role_required("admin", "manager")
    def room_delete(room_id):
        db = get_db()
        # не даємо знести номер, на який є активне бронювання
        has_active = db.execute(
            "SELECT 1 FROM bookings WHERE room_id = ? AND status IN ('booked','checked_in')",
            (room_id,)
        ).fetchone()
        if has_active:
            flash("Не можна видалити номер з активним бронюванням", "error")
            return redirect(url_for("rooms_list"))
        db.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
        db.commit()
        flash("Номер видалено", "success")
        return redirect(url_for("rooms_list"))

    def _save_room(room_id):
        room_number = (request.form.get("room_number") or "").strip()
        room_type = request.form.get("room_type") or ""
        price_raw = request.form.get("price_per_night") or ""
        status = request.form.get("status") or "free"
        amenities = (request.form.get("amenities") or "").strip()

        if not room_number:
            return "Номер кімнати обовʼязковий"
        if room_type not in ROOM_TYPES:
            return "Невірний тип номера"
        if status not in ROOM_STATUSES:
            return "Невірний статус"
        try:
            price = float(price_raw)
        except (TypeError, ValueError):
            return "Ціна має бути числом"
        if price <= 0:
            return "Ціна має бути більше 0"

        db = get_db()
        # перевірка унікальності
        if room_id is None:
            dup = db.execute(
                "SELECT id FROM rooms WHERE room_number = ?", (room_number,)
            ).fetchone()
        else:
            dup = db.execute(
                "SELECT id FROM rooms WHERE room_number = ? AND id != ?",
                (room_number, room_id)
            ).fetchone()
        if dup:
            return "Номер з таким room_number вже існує"

        if room_id is None:
            db.execute(
                "INSERT INTO rooms (room_number, room_type, price_per_night, status, amenities)"
                " VALUES (?,?,?,?,?)",
                (room_number, room_type, price, status, amenities)
            )
        else:
            db.execute(
                "UPDATE rooms SET room_number=?, room_type=?, price_per_night=?, "
                "status=?, amenities=? WHERE id=?",
                (room_number, room_type, price, status, amenities, room_id)
            )
        db.commit()
        return None

    # КЛІЄНТИ
    @app.route("/customers")
    @login_required
    def customers_list():
        # простий пошук по імені
        q = (request.args.get("q") or "").strip()
        db = get_db()
        if q:
            # параметризація - захист від SQLi
            customers = db.execute(
                "SELECT * FROM customers WHERE full_name LIKE ? OR phone LIKE ? OR email LIKE ? "
                "ORDER BY full_name",
                (f"%{q}%", f"%{q}%", f"%{q}%")
            ).fetchall()
        else:
            customers = db.execute("SELECT * FROM customers ORDER BY full_name").fetchall()
        return render_template("customers.html", customers=customers, q=q)

    @app.route("/customers/new", methods=["GET", "POST"])
    @role_required("admin", "manager")
    def customer_new():
        if request.method == "POST":
            err = _save_customer(None)
            if err:
                flash(err, "error")
                return render_template("customer_form.html", customer=None)
            flash("Клієнта додано", "success")
            return redirect(url_for("customers_list"))
        return render_template("customer_form.html", customer=None)

    @app.route("/customers/<int:cid>/edit", methods=["GET", "POST"])
    @role_required("admin", "manager")
    def customer_edit(cid):
        db = get_db()
        customer = db.execute("SELECT * FROM customers WHERE id = ?", (cid,)).fetchone()
        if not customer:
            abort(404)
        if request.method == "POST":
            err = _save_customer(cid)
            if err:
                flash(err, "error")
                return render_template("customer_form.html", customer=customer)
            flash("Зміни збережено", "success")
            return redirect(url_for("customers_list"))
        return render_template("customer_form.html", customer=customer)

    @app.route("/customers/<int:cid>/delete", methods=["POST"])
    @role_required("admin", "manager")
    def customer_delete(cid):
        db = get_db()
        # не даємо знести клієнта з активним бронюванням
        has_active = db.execute(
            "SELECT 1 FROM bookings WHERE customer_id = ? AND status IN ('booked','checked_in')",
            (cid,)
        ).fetchone()
        if has_active:
            flash("Клієнт має активне бронювання", "error")
            return redirect(url_for("customers_list"))
        db.execute("DELETE FROM customers WHERE id = ?", (cid,))
        db.commit()
        flash("Клієнта видалено", "success")
        return redirect(url_for("customers_list"))

    def _save_customer(cid):
        full_name = (request.form.get("full_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        email = (request.form.get("email") or "").strip()
        notes = (request.form.get("notes") or "").strip()

        if not full_name:
            return "ПІБ обовʼязкове"
        if email and not _looks_like_email(email):
            return "Невалідний email"

        db = get_db()
        if cid is None:
            db.execute(
                "INSERT INTO customers (full_name, phone, email, notes) VALUES (?,?,?,?)",
                (full_name, phone, email, notes)
            )
        else:
            db.execute(
                "UPDATE customers SET full_name=?, phone=?, email=?, notes=? WHERE id=?",
                (full_name, phone, email, notes, cid)
            )
        db.commit()
        return None

    # БРОНЮВАННЯ
    @app.route("/bookings")
    @login_required
    def bookings_list():
        rows = get_db().execute("""
            SELECT b.*, c.full_name, r.room_number, r.price_per_night
            FROM bookings b
            JOIN customers c ON c.id = b.customer_id
            JOIN rooms r ON r.id = b.room_id
            ORDER BY b.check_in_date DESC
        """).fetchall()
        # додамо обрахунок суми
        items = []
        for r in rows:
            total = calc_final_total(
                r["check_in_date"], r["check_out_date"], r["price_per_night"],
                r["extra_services_amount"], r["discount_amount"]
            )
            items.append({"row": r, "total": total})
        return render_template("bookings.html", items=items)

    @app.route("/bookings/new", methods=["GET", "POST"])
    @role_required("admin", "manager")
    def booking_new():
        db = get_db()
        customers = db.execute("SELECT * FROM customers ORDER BY full_name").fetchall()
        rooms = db.execute(
            "SELECT * FROM rooms WHERE status != 'maintenance' ORDER BY room_number"
        ).fetchall()

        if request.method == "POST":
            err = _save_booking(None)
            if err:
                flash(err, "error")
                return render_template(
                    "booking_form.html", booking=None,
                    customers=customers, rooms=rooms
                )
            flash("Бронювання створено", "success")
            return redirect(url_for("bookings_list"))
        return render_template(
            "booking_form.html", booking=None, customers=customers, rooms=rooms
        )

    @app.route("/bookings/<int:bid>/edit", methods=["GET", "POST"])
    @role_required("admin", "manager")
    def booking_edit(bid):
        db = get_db()
        booking = db.execute("SELECT * FROM bookings WHERE id = ?", (bid,)).fetchone()
        if not booking:
            abort(404)
        customers = db.execute("SELECT * FROM customers ORDER BY full_name").fetchall()
        rooms = db.execute("SELECT * FROM rooms ORDER BY room_number").fetchall()
        if request.method == "POST":
            err = _save_booking(bid)
            if err:
                flash(err, "error")
                return render_template(
                    "booking_form.html", booking=booking,
                    customers=customers, rooms=rooms
                )
            flash("Бронювання оновлено", "success")
            return redirect(url_for("bookings_list"))
        return render_template(
            "booking_form.html", booking=booking, customers=customers, rooms=rooms
        )

    @app.route("/bookings/<int:bid>/delete", methods=["POST"])
    @role_required("admin", "manager")
    def booking_delete(bid):
        db = get_db()
        booking = db.execute("SELECT * FROM bookings WHERE id = ?", (bid,)).fetchone()
        if not booking:
            abort(404)
        db.execute("DELETE FROM bookings WHERE id = ?", (bid,))
        # перерахуємо статус номера
        _recalc_room_status(booking["room_id"])
        db.commit()
        flash("Бронювання видалено", "success")
        return redirect(url_for("bookings_list"))

    @app.route("/bookings/<int:bid>/checkin", methods=["POST"])
    @role_required("admin", "manager")
    def booking_checkin(bid):
        db = get_db()
        b = db.execute("SELECT * FROM bookings WHERE id = ?", (bid,)).fetchone()
        if not b:
            abort(404)
        if b["status"] != "booked":
            flash("Чек-ін можливий лише для статусу booked", "error")
            return redirect(url_for("bookings_list"))
        db.execute("UPDATE bookings SET status = 'checked_in' WHERE id = ?", (bid,))
        db.execute("UPDATE rooms SET status = 'occupied' WHERE id = ?", (b["room_id"],))
        db.commit()
        flash("Заїзд оформлено", "success")
        return redirect(url_for("bookings_list"))

    @app.route("/bookings/<int:bid>/checkout", methods=["POST"])
    @role_required("admin", "manager")
    def booking_checkout(bid):
        db = get_db()
        b = db.execute("SELECT * FROM bookings WHERE id = ?", (bid,)).fetchone()
        if not b:
            abort(404)
        if b["status"] != "checked_in":
            flash("Виїзд можливий лише для статусу checked_in", "error")
            return redirect(url_for("bookings_list"))
        db.execute("UPDATE bookings SET status = 'checked_out' WHERE id = ?", (bid,))
        # після виїзду - на прибирання
        db.execute("UPDATE rooms SET status = 'cleaning' WHERE id = ?", (b["room_id"],))
        db.commit()
        flash("Виїзд оформлено", "success")
        return redirect(url_for("bookings_list"))

    @app.route("/bookings/<int:bid>/cancel", methods=["POST"])
    @role_required("admin", "manager")
    def booking_cancel(bid):
        db = get_db()
        b = db.execute("SELECT * FROM bookings WHERE id = ?", (bid,)).fetchone()
        if not b:
            abort(404)
        if b["status"] in ("checked_out", "cancelled"):
            flash("Цей статус не можна скасувати", "error")
            return redirect(url_for("bookings_list"))
        db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (bid,))
        _recalc_room_status(b["room_id"])
        db.commit()
        flash("Бронювання скасовано", "success")
        return redirect(url_for("bookings_list"))

    @app.route("/bookings/<int:bid>/pay", methods=["POST"])
    @role_required("admin", "manager")
    def booking_pay(bid):
        # mock payment - просто перемикаємо статус
        db = get_db()
        b = db.execute("SELECT * FROM bookings WHERE id = ?", (bid,)).fetchone()
        if not b:
            abort(404)
        new_status = "paid" if b["payment_status"] == "unpaid" else "unpaid"
        db.execute("UPDATE bookings SET payment_status = ? WHERE id = ?", (new_status, bid))
        db.commit()
        flash(f"Статус оплати: {new_status}", "success")
        return redirect(url_for("bookings_list"))

    @app.route("/bookings/<int:bid>/receipt")
    @login_required
    def booking_receipt(bid):
        db = get_db()
        b = db.execute("""
            SELECT b.*, c.full_name, c.phone, c.email,
                   r.room_number, r.room_type, r.price_per_night
            FROM bookings b
            JOIN customers c ON c.id = b.customer_id
            JOIN rooms r ON r.id = b.room_id
            WHERE b.id = ?
        """, (bid,)).fetchone()
        if not b:
            abort(404)
        nights = nights_between(b["check_in_date"], b["check_out_date"])
        base_total = nights * b["price_per_night"]
        final_total = calc_final_total(
            b["check_in_date"], b["check_out_date"], b["price_per_night"],
            b["extra_services_amount"], b["discount_amount"]
        )
        return render_template(
            "receipt.html", b=b,
            nights=nights, base_total=base_total, final_total=final_total
        )

    def _save_booking(bid):
        try:
            customer_id = int(request.form.get("customer_id") or 0)
            room_id = int(request.form.get("room_id") or 0)
        except ValueError:
            return "Невірні ID клієнта або номера"
        check_in = (request.form.get("check_in_date") or "").strip()
        check_out = (request.form.get("check_out_date") or "").strip()
        status = request.form.get("status") or "booked"
        try:
            extra = float(request.form.get("extra_services_amount") or 0)
            discount = float(request.form.get("discount_amount") or 0)
        except ValueError:
            return "Сума додаткових послуг і знижки мають бути числами"
        payment_status = request.form.get("payment_status") or "unpaid"

        if customer_id <= 0 or room_id <= 0:
            return "Оберіть клієнта і номер"
        if not _is_valid_date(check_in) or not _is_valid_date(check_out):
            return "Невірний формат дати"
        # checkout > checkin
        if check_out <= check_in:
            return "Дата виїзду має бути пізніше дати заїзду"
        if status not in BOOKING_STATUSES:
            return "Невірний статус бронювання"
        if payment_status not in PAYMENT_STATUSES:
            return "Невірний статус оплати"
        if extra < 0 or discount < 0:
            return "Додаткові послуги і знижка не можуть бути відʼємними"

        db = get_db()
        # перевірка перетину дат - тільки активні бронювання блокують
        if has_date_conflict(db, room_id, check_in, check_out, exclude_id=bid):
            return "Дати конфліктують з існуючим бронюванням цього номера"

        if bid is None:
            db.execute(
                "INSERT INTO bookings (customer_id, room_id, check_in_date, check_out_date, "
                "status, extra_services_amount, discount_amount, payment_status) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (customer_id, room_id, check_in, check_out, status, extra, discount, payment_status)
            )
        else:
            db.execute(
                "UPDATE bookings SET customer_id=?, room_id=?, check_in_date=?, "
                "check_out_date=?, status=?, extra_services_amount=?, "
                "discount_amount=?, payment_status=? WHERE id=?",
                (customer_id, room_id, check_in, check_out, status, extra, discount,
                 payment_status, bid)
            )
        # переводимо номер у booked якщо це активне бронювання
        if status == "booked":
            db.execute(
                "UPDATE rooms SET status = 'booked' WHERE id = ? AND status = 'free'",
                (room_id,)
            )
        elif status == "checked_in":
            db.execute("UPDATE rooms SET status = 'occupied' WHERE id = ?", (room_id,))
        elif status == "checked_out":
            db.execute("UPDATE rooms SET status = 'cleaning' WHERE id = ?", (room_id,))
        elif status == "cancelled":
            _recalc_room_status(room_id)
        db.commit()
        return None

    def _recalc_room_status(room_id):
        """Перераховує статус номера, якщо він був у booked/occupied
        але активних бронювань більше нема - повертаємо у free."""
        db = get_db()
        room = db.execute("SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()
        if not room:
            return
        # не чіпаємо maintenance і cleaning - їх ставить персонал
        if room["status"] in ("maintenance", "cleaning"):
            return
        has_active = db.execute(
            "SELECT 1 FROM bookings WHERE room_id = ? AND status IN ('booked','checked_in')",
            (room_id,)
        ).fetchone()
        if not has_active:
            db.execute("UPDATE rooms SET status = 'free' WHERE id = ?", (room_id,))

    # ЗВІТИ
    @app.route("/reports")
    @login_required
    def reports():
        db = get_db()
        total = db.execute("SELECT COUNT(*) c FROM rooms").fetchone()["c"]
        by_status = {}
        for st in ROOM_STATUSES:
            by_status[st] = db.execute(
                "SELECT COUNT(*) c FROM rooms WHERE status = ?", (st,)
            ).fetchone()["c"]

        # occupancy - відсоток зайнятих + заброньованих
        occupied_like = by_status.get("occupied", 0) + by_status.get("booked", 0)
        occupancy = round(occupied_like / total * 100, 1) if total else 0.0

        active_bookings = db.execute(
            "SELECT COUNT(*) c FROM bookings WHERE status IN ('booked','checked_in')"
        ).fetchone()["c"]

        # дохід по paid - повна сума з усіх таких бронювань
        paid_rows = db.execute("""
            SELECT b.check_in_date, b.check_out_date, b.extra_services_amount,
                   b.discount_amount, r.price_per_night
            FROM bookings b JOIN rooms r ON r.id = b.room_id
            WHERE b.payment_status = 'paid'
        """).fetchall()
        revenue_paid = 0
        for row in paid_rows:
            revenue_paid += calc_final_total(
                row["check_in_date"], row["check_out_date"], row["price_per_night"],
                row["extra_services_amount"], row["discount_amount"]
            )

        unpaid_rows = db.execute("""
            SELECT b.check_in_date, b.check_out_date, b.extra_services_amount,
                   b.discount_amount, r.price_per_night
            FROM bookings b JOIN rooms r ON r.id = b.room_id
            WHERE b.payment_status = 'unpaid' AND b.status != 'cancelled'
        """).fetchall()
        revenue_expected = 0
        for row in unpaid_rows:
            revenue_expected += calc_final_total(
                row["check_in_date"], row["check_out_date"], row["price_per_night"],
                row["extra_services_amount"], row["discount_amount"]
            )

        needs_attention = db.execute(
            "SELECT * FROM rooms WHERE status IN ('cleaning','maintenance') ORDER BY room_number"
        ).fetchall()

        return render_template(
            "reports.html",
            total=total, by_status=by_status, occupancy=occupancy,
            active_bookings=active_bookings,
            revenue_paid=revenue_paid, revenue_expected=revenue_expected,
            needs_attention=needs_attention
        )

    # КОРИСТУВАЧІ (тільки admin)
    @app.route("/users")
    @role_required("admin")
    def users_list():
        users = get_db().execute(
            "SELECT id, username, role, created_at FROM users ORDER BY username"
        ).fetchall()
        return render_template("users.html", users=users)

    @app.route("/users/<int:uid>/delete", methods=["POST"])
    @role_required("admin")
    def user_delete(uid):
        # не дозволяємо вбити самого себе
        if current_user()["id"] == uid:
            flash("Не можна видалити свій акаунт", "error")
            return redirect(url_for("users_list"))
        db = get_db()
        db.execute("DELETE FROM users WHERE id = ?", (uid,))
        db.commit()
        flash("Користувача видалено", "success")
        return redirect(url_for("users_list"))

    # 404 хендлер
    @app.errorhandler(404)
    def not_found(e):
        return render_template("base.html", not_found=True), 404

    return app


# ЧИСТО ОБЧИСЛЮВАЛЬНІ ФУНКЦІЇ
# Виносимо окремо щоб тестувати без БД
def _is_valid_date(s):
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


def _looks_like_email(s):
    # навмисно простий чек, бо повна валідація через regex - велика тема
    if not s:
        return False
    if " " in s:
        return False
    if s.count("@") != 1:
        return False
    local, domain = s.split("@")
    if not local or not domain:
        return False
    if "." not in domain:
        return False
    return True


def nights_between(check_in, check_out):
    if isinstance(check_in, str):
        check_in = datetime.strptime(check_in, "%Y-%m-%d").date()
    if isinstance(check_out, str):
        check_out = datetime.strptime(check_out, "%Y-%m-%d").date()
    diff = (check_out - check_in).days
    return max(diff, 0)


def calc_base_total(check_in, check_out, price_per_night):
    nights = nights_between(check_in, check_out)
    return nights * float(price_per_night)


def calc_final_total(check_in, check_out, price_per_night, extras=0, discount=0):
    base = calc_base_total(check_in, check_out, price_per_night)
    total = base + float(extras or 0) - float(discount or 0)
    # фінальна сума не може бути відʼємною
    return max(total, 0)


def date_ranges_overlap(a_start, a_end, b_start, b_end):
    # нормалізація
    if isinstance(a_start, str):
        a_start = datetime.strptime(a_start, "%Y-%m-%d").date()
    if isinstance(a_end, str):
        a_end = datetime.strptime(a_end, "%Y-%m-%d").date()
    if isinstance(b_start, str):
        b_start = datetime.strptime(b_start, "%Y-%m-%d").date()
    if isinstance(b_end, str):
        b_end = datetime.strptime(b_end, "%Y-%m-%d").date()
    return a_start < b_end and b_start < a_end


def has_date_conflict(db, room_id, check_in, check_out, exclude_id=None):
    rows = db.execute(
        "SELECT id, check_in_date, check_out_date FROM bookings "
        "WHERE room_id = ? AND status IN ('booked','checked_in')",
        (room_id,)
    ).fetchall()
    for r in rows:
        if exclude_id is not None and r["id"] == exclude_id:
            continue
        if date_ranges_overlap(check_in, check_out, r["check_in_date"], r["check_out_date"]):
            return True
    return False


# точка входу
app = create_app()

if __name__ == "__main__":
    # дебаг тільки для розробки
    app.run(debug=True, host="127.0.0.1", port=5000)
