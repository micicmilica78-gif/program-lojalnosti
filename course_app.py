"""Supplementary screens mounted at /course/."""

import os
import secrets
from datetime import datetime
from decimal import Decimal
from functools import wraps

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
from sqlalchemy import exc as sa_exc
from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from course_data import (
    TABLES,
    connection,
    field,
    insert,
    lock_program,
    number,
)
from course_service import (
    inventory_channel,
    program,
    purchase,
    redeem,
    refund,
    register,
)
from database import Repository
from loyalty import wallet
from models import (
    MODELS,
    Administrator,
    Brand,
    Campaign,
    Member,
    MembershipCard,
    MembershipTier,
    Product,
    ProductCategory,
    ProductInventory,
    Refund,
    SalesChannel,
    Staff,
    StaffShift,
    StaffTask,
    Transaction,
    TransactionItem,
    UserAccount,
)
from orm import attributes, one, rows
from staff_accounts import STAFF_ROLES, assignments, create_staff, finish_task


def password_hash():
    password = request.form.get("password", "")
    if not 8 <= len(password) <= 1024:
        raise ValueError("Use a password of at least 8 characters.")
    return generate_password_hash(password)


def ensure_login_available(c, username, email):
    values = (username, email)
    admins = select(Administrator.admin_id).where(
        Administrator.username.in_(values) | Administrator.admin_email.in_(values)
    )
    staff = select(Staff.staff_id).where(
        Staff.username.in_(values) | Staff.email.in_(values)
    )
    members = (
        select(Member.member_id)
        .outerjoin(UserAccount, UserAccount.member_id == Member.member_id)
        .where(UserAccount.username.in_(values) | Member.member_email.in_(values))
    )
    if c.scalar(admins.union_all(staff, members).limit(1)) is not None:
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
                            select(Administrator.password_hash).where(
                                Administrator.admin_id == ident,
                                Administrator.password_hash.is_not(None),
                            ),
                        )
                    elif role == "staff":
                        valid = one(
                            c,
                            select(Staff.password_hash).where(
                                Staff.staff_id == ident, Staff.status == "Active"
                            ),
                        )
                    else:
                        valid = one(
                            c,
                            select(UserAccount.password_hash)
                            .join(UserAccount.member)
                            .where(
                                Member.member_id == ident,
                                Member.member_status == "Active",
                                UserAccount.password_hash.is_not(None),
                            ),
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

    @app.errorhandler(sa_exc.DBAPIError)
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

    @app.errorhandler(sa_exc.IntegrityError)
    def database_conflict(error):
        app.logger.warning(
            "Course change rejected by a constraint: %s", error.orig.args[0]
        )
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
                                select(
                                    Administrator.admin_id.label("id"),
                                    Administrator.username,
                                    Administrator.password_hash,
                                )
                                .where(
                                    (Administrator.username == username)
                                    | (Administrator.admin_email == username)
                                )
                                .limit(1),
                            ),
                        ),
                        (
                            "staff",
                            one(
                                c,
                                select(
                                    Staff.staff_id.label("id"),
                                    Staff.username,
                                    Staff.password_hash,
                                )
                                .where(
                                    Staff.username == username, Staff.status == "Active"
                                )
                                .limit(1),
                            ),
                        ),
                        (
                            "member",
                            one(
                                c,
                                select(
                                    Member.member_id.label("id"),
                                    UserAccount.username,
                                    UserAccount.password_hash,
                                )
                                .join(UserAccount.member)
                                .where(
                                    (UserAccount.username == username)
                                    | (Member.member_email == username),
                                    Member.member_status == "Active",
                                )
                                .limit(1),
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
                    select(
                        Member.member_first_name,
                        Member.member_last_name,
                        Member.member_email,
                        MembershipTier.tier_name,
                        MembershipCard.card_number,
                    )
                    .join(Member.membership_tier)
                    .outerjoin(
                        MembershipCard, MembershipCard.member_id == Member.member_id
                    )
                    .where(Member.member_id == ident),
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
                    select(
                        Transaction.transaction_id,
                        Transaction.transaction_date,
                        Transaction.amount,
                        Transaction.transaction_status,
                    )
                    .where(Transaction.member_id == ident)
                    .order_by(Transaction.transaction_id.desc()),
                )
                return render_template(
                    "course/page.html",
                    title="Member account",
                    records=[profile, balance],
                    orders=orders,
                    offers=offers,
                )
            if role == "staff":
                tasks, shifts = assignments(c, ident)
                return render_template(
                    "course/page.html",
                    title="Employee account",
                    tasks=tasks,
                    shifts=shifts,
                )
            counts = [
                {
                    "table": t,
                    "count": c.scalar(select(func.count()).select_from(MODELS[t])),
                }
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
            if not finish_task(c, task_id, session["identity"]):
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
            hidden = ("password", "secret", "token", "recovery", "hash")
            columns = [
                attr
                for attr in attributes(MODELS[table])
                if not any(h in attr.key.lower() for h in hidden)
            ]
            if not columns:
                abort(404)
            records = rows(
                c,
                select(*columns).order_by(columns[0]).limit(50).offset((page - 1) * 50),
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
                        if c.get(MembershipTier, tier) is None:
                            raise ValueError("Unknown membership tier.")
                        username = field("username")
                        email = field("email", 254)
                        ensure_login_available(c, username, email)
                        register(c, username, email, password_hash())
                    elif kind == "products":
                        category = number("category")
                        if c.get(ProductCategory, category) is None:
                            raise ValueError("Unknown category.")
                        price = money("price")
                        brand = request.form.get("brand", type=int)
                        if brand and c.get(Brand, brand) is None:
                            raise ValueError("Unknown brand.")
                        pid = insert(
                            c,
                            Product,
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
                            ProductInventory,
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
                        if c.get(Staff, staff) is None:
                            raise ValueError("Unknown employee.")
                        insert(
                            c,
                            StaffTask,
                            dict(
                                staff_id=staff,
                                title=field("title"),
                                description=field("description", 2000),
                                status="Open",
                            ),
                        )
                    elif kind == "shifts":
                        staff = number("staff")
                        if c.get(Staff, staff) is None:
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
                            select(StaffShift.shift_id).where(
                                StaffShift.staff_id == staff,
                                StaffShift.starts_at < end,
                                StaffShift.ends_at > start,
                            ),
                        ):
                            raise ValueError("This shift overlaps an existing shift.")
                        insert(
                            c,
                            StaffShift,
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
            except (ValueError, sa_exc.IntegrityError) as exc:
                error = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "A unique value or database relation is invalid."
                )
        with connection() as c:
            choices = dict(
                members=rows(
                    c,
                    select(
                        Member.member_id,
                        Member.member_first_name,
                        Member.member_last_name,
                    )
                    .where(Member.member_status == "Active")
                    .order_by(Member.member_id),
                ),
                products=rows(
                    c,
                    select(Product.product_id, Product.product_name, Product.sku)
                    .where(Product.status == "Active")
                    .order_by(Product.product_id),
                ),
                channels=rows(
                    c,
                    select(SalesChannel.sales_channel_id, SalesChannel.channel_name)
                    .where(
                        (SalesChannel.channel_type == "Store") | (kind == "purchase")
                    )
                    .order_by(SalesChannel.sales_channel_id),
                ),
                tiers=rows(
                    c,
                    select(MembershipTier.membership_tier_id, MembershipTier.tier_name)
                    .order_by(MembershipTier.minimum_spend)
                    .limit(1),
                ),
                categories=rows(
                    c,
                    select(
                        ProductCategory.category_id, ProductCategory.category_name
                    ).order_by(ProductCategory.category_id),
                ),
                brands=rows(
                    c, select(Brand.brand_id, Brand.brand_name).order_by(Brand.brand_id)
                ),
                staff=rows(
                    c,
                    select(Staff.staff_id, Staff.first_name, Staff.last_name).order_by(
                        Staff.staff_id
                    ),
                ),
                campaigns=campaign_choices(c),
                refundable=rows(
                    c,
                    select(
                        TransactionItem.transaction_item_id,
                        TransactionItem.unit_ref,
                        Transaction.order_ref,
                    )
                    .join(TransactionItem.transaction)
                    .outerjoin(Refund, Refund.unit_ref == TransactionItem.unit_ref)
                    .where(
                        Transaction.order_ref.is_not(None),
                        TransactionItem.unit_state == "Delivered",
                        Refund.refund_id.is_(None),
                    )
                    .order_by(TransactionItem.transaction_item_id.desc())
                    .limit(200),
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
        return [
            dict(offer_id=x["id"], name=x["name"])
            for x in rows(
                c,
                select(
                    Campaign.campaign_code.label("id"), Campaign.name, Campaign.status
                ).where(Campaign.archive_position.is_(None)),
            )
            if x["status"] == "Approved"
        ]

    from course_advanced import install

    install(app, roles)
    return app


app = create_course_app()
