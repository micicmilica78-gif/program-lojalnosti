"""Supplementary screens mounted at /course/."""

import os
import secrets
from datetime import datetime
from decimal import Decimal
from functools import wraps
from database import Repository
from loyalty import wallet
from course_service import (
    inventory_channel,
    program,
    purchase,
    refund,
    redeem,
    register,
)
from staff_accounts import STAFF_ROLES, create_staff

import pymysql
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from course_data import (
    TABLES,
    connection,
    field,
    insert,
    lock_program,
    number,
    one,
    rows,
)


def password_hash():
    password = request.form.get("password", "")
    if not 8 <= len(password) <= 1024:
        raise ValueError("Use a password of at least 8 characters.")
    return generate_password_hash(password)


def ensure_login_available(c, username, email):
    if one(
        c,
        """SELECT admin_id FROM administrators WHERE username IN (%s,%s) OR admin_email IN (%s,%s)
        UNION ALL SELECT staff_id FROM staff WHERE username IN (%s,%s) OR email IN (%s,%s)
        UNION ALL SELECT member_id FROM members LEFT JOIN user_accounts USING(member_id) WHERE username IN (%s,%s) OR member_email IN (%s,%s)
        LIMIT 1""",
        (username, email, username, email) * 3,
    ):
        raise ValueError("This username or email is already in use.")


def create_course_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("LOYALTY_SESSION_SECRET") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

    def csrf():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    app.jinja_env.globals.update(csrf=csrf, tables=TABLES, staff_roles=STAFF_ROLES)

    @app.before_request
    def protect():
        if request.method == "POST":
            token = request.form.get("csrf", "")
            if not session.get("csrf") or not secrets.compare_digest(
                session["csrf"].encode(), token.encode()
            ):
                abort(400)

    def roles(*allowed):
        def decorate(fn):
            @wraps(fn)
            def wrapped(*args, **kwargs):
                role, ident = session.get("role"), session.get("identity")
                if role not in allowed or not isinstance(ident, int):
                    if not role:
                        return redirect(url_for("login"))
                    abort(403)
                with connection() as c:
                    if role == "admin":
                        valid = one(
                            c,
                            "SELECT password_hash FROM administrators WHERE admin_id=%s AND password_hash IS NOT NULL",
                            (ident,),
                        )
                    elif role == "staff":
                        valid = one(
                            c,
                            "SELECT password_hash FROM staff WHERE staff_id=%s AND status='Active'",
                            (ident,),
                        )
                    else:
                        valid = one(
                            c,
                            "SELECT password_hash FROM members JOIN user_accounts USING(member_id) WHERE member_id=%s AND member_status='Active' AND password_hash IS NOT NULL",
                            (ident,),
                        )
                    if valid and not secrets.compare_digest(
                        session.get("revision", ""), revision(valid["password_hash"])
                    ):
                        valid = None
                    if not valid:
                        session.clear()
                        return redirect(url_for("login"))
                return fn(*args, **kwargs)

            return wrapped

        return decorate

    def revision(value):
        from hashlib import sha256

        return sha256((value or "").encode()).hexdigest()

    @app.errorhandler(pymysql.MySQLError)
    def database_error(error):
        app.logger.error("Course database error: %s", type(error).__name__)
        return (
            render_template(
                "course/page.html",
                title="Database unavailable",
                error="Check that MariaDB is running and the V2.5 database is installed.",
            ),
            503,
        )

    @app.errorhandler(pymysql.IntegrityError)
    def database_conflict(error):
        app.logger.warning("Course change rejected by a constraint: %s", error.args[0])
        return (
            render_template(
                "course/page.html",
                title="Unable to save",
                error="The change conflicts with related records. Nothing was saved.",
            ),
            409,
        )

    @app.route("/", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if username and len(username) <= 254 and len(password) <= 1024:
                with connection() as c:
                    candidates = (
                        (
                            "admin",
                            one(
                                c,
                                "SELECT admin_id AS id,username,password_hash FROM administrators WHERE username=%s OR admin_email=%s LIMIT 1",
                                (username, username),
                            ),
                        ),
                        (
                            "staff",
                            one(
                                c,
                                "SELECT staff_id AS id,username,password_hash FROM staff WHERE username=%s AND status='Active' LIMIT 1",
                                (username,),
                            ),
                        ),
                        (
                            "member",
                            one(
                                c,
                                "SELECT member_id AS id,username,password_hash FROM members JOIN user_accounts USING(member_id) WHERE (username=%s OR member_email=%s) AND member_status='Active' LIMIT 1",
                                (username, username),
                            ),
                        ),
                    )
                    for role, row in candidates:
                        if (
                            row
                            and row["password_hash"]
                            and check_password_hash(row["password_hash"], password)
                        ):
                            session.clear()
                            session.update(
                                role=role,
                                identity=row["id"],
                                username=row["username"],
                                revision=revision(row["password_hash"]),
                            )
                            return redirect(url_for("home"))
            error = "Invalid username or password."
        return render_template(
            "course/page.html", title="Sign in", login=True, error=error
        )

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/home")
    @roles("admin", "staff", "member")
    def home():
        role, ident = session["role"], session["identity"]
        with connection() as c:
            if role == "member":
                profile = one(
                    c,
                    """SELECT m.member_first_name,m.member_last_name,m.member_email,
                    t.tier_name,k.card_number FROM members m JOIN membership_tiers t USING(membership_tier_id)
                    LEFT JOIN membership_cards k USING(member_id) WHERE m.member_id=%s""",
                    (ident,),
                )
                with program(c) as (store, d):
                    account = store.by_id[ident]
                    balance = dict(points=wallet(account)["available"])
                    offers = [
                        dict(
                            offer_id=store.rewards[sku]["reward_id"],
                            name=r["name"],
                            points_required=r["points"],
                        )
                        for sku, r in d.rewards.items()
                        if r["active"]
                        and r["tier"] <= account["tier"]
                        and r["start"] <= d.stamp <= r["end"]
                        and r["channel"] in ("All", "Retail Store")
                    ]
                orders = rows(
                    c,
                    "SELECT transaction_id,transaction_date,amount,transaction_status FROM transactions WHERE member_id=%s ORDER BY transaction_id DESC",
                    (ident,),
                )
                return render_template(
                    "course/page.html",
                    title="Member account",
                    records=[profile, balance],
                    orders=orders,
                    offers=offers,
                )
            if role == "staff":
                tasks = rows(
                    c,
                    "SELECT task_id,title,description,status FROM staff_tasks WHERE staff_id=%s ORDER BY task_id DESC",
                    (ident,),
                )
                shifts = rows(
                    c,
                    "SELECT starts_at,ends_at FROM staff_shifts WHERE staff_id=%s ORDER BY starts_at DESC",
                    (ident,),
                )
                return render_template(
                    "course/page.html",
                    title="Employee account",
                    tasks=tasks,
                    shifts=shifts,
                )
            counts = [
                {"table": t, "count": one(c, f"SELECT COUNT(*) AS n FROM `{t}`")["n"]}
                for t in (
                    "members",
                    "products",
                    "transactions",
                    "staff",
                    "refunds",
                    "points_ledger",
                )
            ]
            return render_template(
                "course/page.html", title="Dashboard", records=counts
            )

    @app.post("/tasks/<int:task_id>/complete")
    @roles("staff")
    def complete_task(task_id):
        with connection() as c:
            c.execute(
                "UPDATE staff_tasks SET status='Completed' WHERE task_id=%s AND staff_id=%s AND status='Open'",
                (task_id, session["identity"]),
            )
            if not c.rowcount:
                abort(404)
        return redirect(url_for("home"))

    @app.post("/rewards/<int:offer_id>/redeem")
    @roles("member")
    def redeem_reward(offer_id):
        try:
            with connection() as c:
                lock_program(c)
                redeem(c, offer_id)
            flash("Reward redeemed.")
        except ValueError as exc:
            flash(str(exc))
        return redirect(url_for("home"))

    @app.get("/tables/<table>")
    @roles("admin")
    def table_view(table):
        if table not in TABLES:
            abort(404)
        page = max(1, request.args.get("page", 1, type=int))
        with connection() as c:
            columns = rows(
                c,
                """SELECT COLUMN_NAME FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s ORDER BY ORDINAL_POSITION""",
                (table,),
            )
            hidden = ("password", "secret", "token", "recovery", "hash")
            names = [
                r["COLUMN_NAME"]
                for r in columns
                if not any(h in r["COLUMN_NAME"].lower() for h in hidden)
            ]
            if not names:
                abort(404)
            projection = ",".join("`" + n + "`" for n in names)
            records = rows(
                c,
                f"SELECT {projection} FROM `{table}` ORDER BY `{names[0]}` LIMIT 50 OFFSET %s",
                ((page - 1) * 50,),
            )
        return render_template(
            "course/page.html", title=table, records=records, page=page, table=table
        )

    @app.route("/manage/<kind>", methods=["GET", "POST"])
    @roles("admin")
    def manage(kind):
        if kind not in (
            "members",
            "products",
            "staff",
            "tasks",
            "shifts",
            "stock",
            "purchase",
            "refund",
        ):
            abort(404)
        error = None
        if request.method == "POST":
            try:
                with connection() as c:
                    lock_program(c)
                    if kind == "members":
                        tier = number("tier")
                        if not one(
                            c,
                            "SELECT membership_tier_id FROM membership_tiers WHERE membership_tier_id=%s",
                            (tier,),
                        ):
                            raise ValueError("Unknown membership tier.")
                        username = field("username")
                        email = field("email", 254)
                        ensure_login_available(c, username, email)
                        register(c, username, email, password_hash())
                    elif kind == "products":
                        category = number("category")
                        if not one(
                            c,
                            "SELECT category_id FROM product_categories WHERE category_id=%s",
                            (category,),
                        ):
                            raise ValueError("Unknown category.")
                        price = money("price")
                        brand = request.form.get("brand", type=int)
                        if brand and not one(
                            c, "SELECT brand_id FROM brands WHERE brand_id=%s", (brand,)
                        ):
                            raise ValueError("Unknown brand.")
                        pid = insert(
                            c,
                            "products",
                            dict(
                                category_id=category,
                                brand_id=brand or None,
                                product_name=field("name", 200),
                                sku=field("sku", 100),
                                price=price,
                                online_price=price,
                                status="Active",
                                eligible=bool(request.form.get("eligible")),
                            ),
                        )
                        channel = inventory_channel(c, number("channel"))
                        insert(
                            c,
                            "product_inventory",
                            dict(
                                product_id=pid,
                                sales_channel_id=channel,
                                quantity=stock_quantity(),
                            ),
                        )
                    elif kind == "staff":
                        role = field("job_role")
                        if role not in STAFF_ROLES:
                            raise ValueError("Unknown role.")
                        username, email = field("username"), field("email", 254)
                        ensure_login_available(c, username, email)
                        create_staff(
                            Repository(c),
                            field("first_name", 100),
                            field("last_name", 100),
                            email,
                            request.form.get("phone", "")[:40],
                            username,
                            request.form.get("password", ""),
                            role,
                        )
                    elif kind == "tasks":
                        staff = number("staff")
                        if not one(
                            c, "SELECT staff_id FROM staff WHERE staff_id=%s", (staff,)
                        ):
                            raise ValueError("Unknown employee.")
                        insert(
                            c,
                            "staff_tasks",
                            dict(
                                staff_id=staff,
                                title=field("title"),
                                description=field("description", 2000),
                                status="Open",
                            ),
                        )
                    elif kind == "shifts":
                        staff = number("staff")
                        if not one(
                            c, "SELECT staff_id FROM staff WHERE staff_id=%s", (staff,)
                        ):
                            raise ValueError("Unknown employee.")
                        try:
                            start = datetime.fromisoformat(field("starts_at"))
                            end = datetime.fromisoformat(field("ends_at"))
                        except ValueError:
                            raise ValueError("Enter valid shift times.") from None
                        if end <= start:
                            raise ValueError("Shift end must follow its start.")
                        if one(
                            c,
                            "SELECT shift_id FROM staff_shifts WHERE staff_id=%s AND starts_at<%s AND ends_at>%s",
                            (staff, end, start),
                        ):
                            raise ValueError("This shift overlaps an existing shift.")
                        insert(
                            c,
                            "staff_shifts",
                            dict(staff_id=staff, starts_at=start, ends_at=end),
                        )
                    elif kind == "stock":
                        pid = number("product")
                        channel = inventory_channel(c, number("channel"))
                        with program(c) as (store, domain):
                            branch = next(
                                k for k, v in store.branch.items() if v == channel
                            )
                            sku = next(
                                (
                                    k
                                    for k, v in store.products.items()
                                    if v["product_id"] == pid
                                ),
                                None,
                            )
                            if not sku:
                                raise ValueError("Unknown product.")
                            domain.inventory[branch][sku] = stock_quantity()
                            if domain.available(sku, branch) < 0:
                                raise ValueError(
                                    "Stock cannot be lower than existing reservations."
                                )
                            domain.log("Inventory updated", sku, domain.stores[branch])
                    elif kind == "purchase":
                        purchase(c)
                    else:
                        refund(c)
                flash("Saved successfully.")
                return redirect(url_for("manage", kind=kind))
            except (ValueError, pymysql.IntegrityError) as exc:
                error = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "A unique value or database relation is invalid."
                )
        with connection() as c:
            choices = dict(
                members=rows(
                    c,
                    "SELECT member_id,member_first_name,member_last_name FROM members WHERE member_status='Active' ORDER BY member_id",
                ),
                products=rows(
                    c,
                    "SELECT product_id,product_name,sku FROM products WHERE status='Active' ORDER BY product_id",
                ),
                channels=rows(
                    c,
                    "SELECT sales_channel_id,channel_name FROM sales_channels WHERE channel_type='Store' OR %s ORDER BY sales_channel_id",
                    (kind == "purchase",),
                ),
                tiers=rows(
                    c,
                    "SELECT membership_tier_id,tier_name FROM membership_tiers ORDER BY minimum_spend LIMIT 1",
                ),
                categories=rows(
                    c,
                    "SELECT category_id,category_name FROM product_categories ORDER BY category_id",
                ),
                brands=rows(
                    c, "SELECT brand_id,brand_name FROM brands ORDER BY brand_id"
                ),
                staff=rows(
                    c,
                    "SELECT staff_id,first_name,last_name FROM staff ORDER BY staff_id",
                ),
                campaigns=campaign_choices(c),
                refundable=rows(
                    c,
                    """SELECT i.transaction_item_id,i.unit_ref,t.order_ref FROM transaction_items i
                    JOIN transactions t ON t.transaction_id=i.transaction_id
                    LEFT JOIN refunds f ON f.unit_ref=i.unit_ref WHERE t.order_ref IS NOT NULL AND i.unit_state='Delivered'
                    AND f.refund_id IS NULL ORDER BY i.transaction_item_id DESC LIMIT 200""",
                ),
            )
        return render_template(
            "course/page.html",
            title=kind.title(),
            form=kind,
            choices=choices,
            error=error,
        )

    def money(name):
        try:
            value = Decimal(request.form.get(name, ""))
            if (
                not value.is_finite()
                or value < 0
                or value > Decimal("999999999.99")
                or value != value.to_integral_value()
            ):
                raise ValueError("Invalid price.")
            return value
        except ArithmeticError:
            raise ValueError("Invalid price.") from None

    def stock_quantity():
        try:
            quantity = int(request.form.get("stock", ""))
        except ValueError:
            raise ValueError("Enter a valid stock quantity.") from None
        if not 0 <= quantity <= 1000000:
            raise ValueError("Stock quantity is outside the allowed range.")
        return quantity

    def campaign_choices(c):
        from records import rows

        return [
            dict(offer_id=x["id"], name=x["name"])
            for x in rows(
                c,
                "SELECT campaign_code AS id,name,status FROM campaigns WHERE archive_position IS NULL",
            )
            if x["status"] == "Approved"
        ]

    from course_advanced import install

    install(app, roles)
    return app


app = create_course_app()
