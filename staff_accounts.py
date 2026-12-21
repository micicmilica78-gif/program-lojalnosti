"""Separate employee identities and individually assigned work."""

from hashlib import sha256

from flask import abort, redirect, render_template, request, session, url_for
from sqlalchemy import exc as sa_exc
from sqlalchemy import inspect, select, update
from werkzeug.security import check_password_hash, generate_password_hash

from database import transaction
from models import Administrator, Staff, StaffRole, StaffShift, StaffTask, UserAccount
from orm import add, one, rows

STAFF_ROLES = (
    "Cashier",
    "Inventory Associate",
    "Customer Support",
    "Store Manager",
    "Finance",
    "Marketing",
)


def table_exists(db, table):
    return inspect(db.session.connection()).has_table(table)


def authenticate_staff(db, username, password):
    if not table_exists(db, "staff") or not table_exists(db, "staff_roles"):
        return None
    row = one(
        db.session,
        select(Staff.staff_id, Staff.username, Staff.password_hash).where(
            Staff.username == username,
            Staff.status == "Active",
            Staff.password_hash.is_not(None),
        ),
    )
    if row and check_password_hash(row["password_hash"], password):
        return dict(
            role="staff",
            id=row["staff_id"],
            username=row["username"],
            revision=sha256(row["password_hash"].encode()).hexdigest(),
        )
    return None


def valid_staff(db, ident):
    password = db.session.scalar(
        select(Staff.password_hash).where(
            Staff.staff_id == ident, Staff.status == "Active"
        )
    )
    return bool(
        password
        and session.get("staff_revision") == sha256(password.encode()).hexdigest()
    )


def create_staff(db, first, last, email, phone, username, password, role):
    if (
        role not in STAFF_ROLES
        or not all((first, last, email, username))
        or len(password) < 8
    ):
        raise ValueError(
            "Enter all required fields and a password of at least 8 characters."
        )
    if (
        len(username) > 150
        or len(email) > 254
        or len(first) > 100
        or len(last) > 100
        or len(phone) > 40
    ):
        raise ValueError("A field is too long.")
    c = db.session
    if (
        c.scalar(
            select(Administrator.admin_id).where(
                (Administrator.username == username)
                | (Administrator.admin_email == email)
            )
        )
        is not None
    ):
        raise ValueError("This login is already in use.")
    if (
        c.scalar(select(UserAccount.account_id).where(UserAccount.username == username))
        is not None
    ):
        raise ValueError("This login is already in use.")
    job = c.scalar(select(StaffRole).where(StaffRole.role_name == role))
    if job is None:
        job = StaffRole(role_name=role)
    return add(
        c,
        Staff,
        first_name=first,
        last_name=last,
        email=email,
        phone=phone,
        username=username,
        password_hash=generate_password_hash(password),
        role=job,
        status="Active",
    ).staff_id


def staff_query():
    return select(
        Staff.staff_id,
        Staff.first_name,
        Staff.last_name,
        Staff.email,
        Staff.phone,
        Staff.username,
        StaffRole.role_name.label("job_role"),
    ).join(Staff.role)


def assignments(c, ident):
    tasks = rows(
        c,
        select(
            StaffTask.task_id, StaffTask.title, StaffTask.description, StaffTask.status
        )
        .where(StaffTask.staff_id == ident)
        .order_by(StaffTask.task_id.desc()),
    )
    shifts = rows(
        c,
        select(StaffShift.starts_at, StaffShift.ends_at)
        .where(StaffShift.staff_id == ident)
        .order_by(StaffShift.starts_at.desc()),
    )
    return tasks, shifts


def finish_task(c, task_id, ident):
    return c.execute(
        update(StaffTask)
        .where(
            StaffTask.task_id == task_id,
            StaffTask.staff_id == ident,
            StaffTask.status == "Open",
        )
        .values(status="Completed")
    ).rowcount


def install_staff(app):
    @app.get("/employee")
    def employee_home():
        if session.get("role") != "staff":
            abort(403)
        ident = session["identity_id"]
        with transaction() as db:
            person = one(
                db.session,
                staff_query().where(Staff.staff_id == ident, Staff.status == "Active"),
            )
            if not person:
                abort(403)
            tasks, shifts = assignments(db.session, ident)
        return render_template(
            "staff_portal.html", person=person, tasks=tasks, shifts=shifts, admin=False
        )

    @app.post("/employee/tasks/<int:task_id>/complete")
    def employee_complete(task_id):
        if session.get("role") != "staff":
            abort(403)
        with transaction() as db:
            if not finish_task(db.session, task_id, session["identity_id"]):
                abort(404)
        return redirect(url_for("employee_home"))

    @app.route("/staff-accounts", methods=["GET", "POST"])
    def staff_accounts_admin():
        if session.get("role") != "admin":
            abort(403)
        error = None
        with transaction() as db:
            if not table_exists(db, "staff") or table_exists(db, "staff_accounts"):
                return "Normalize employee accounts first.", 503
            if request.method == "POST":
                action = request.form.get("action")
                try:
                    with db.session.begin_nested():
                        if action == "create":
                            create_staff(
                                db,
                                *(
                                    request.form.get(k, "").strip()
                                    for k in (
                                        "first_name",
                                        "last_name",
                                        "email",
                                        "phone",
                                        "username",
                                    )
                                ),
                                request.form.get("password", ""),
                                request.form.get("job_role", "")
                            )
                        elif action in ("disable", "enable", "task", "password"):
                            ident = int(request.form.get("staff_id", ""))
                            employee = db.session.get(Staff, ident)
                            if employee is None:
                                raise ValueError("Employee not found.")
                            if action == "task":
                                title = request.form.get("title", "").strip()
                                description = request.form.get(
                                    "description", ""
                                ).strip()
                                if (
                                    not title
                                    or len(title) > 150
                                    or len(description) > 2000
                                ):
                                    raise ValueError(
                                        "Enter a valid task title and description."
                                    )
                                add(
                                    db.session,
                                    StaffTask,
                                    staff_id=ident,
                                    title=title,
                                    description=description,
                                    status="Open",
                                )
                            elif action == "password":
                                password = request.form.get("password", "")
                                if len(password) < 8:
                                    raise ValueError(
                                        "Password must contain at least 8 characters."
                                    )
                                employee.password_hash = generate_password_hash(
                                    password
                                )
                            else:
                                employee.status = (
                                    "Active" if action == "enable" else "Inactive"
                                )
                        else:
                            raise ValueError("Unknown action.")
                except ValueError as exc:
                    error = str(exc)
                except sa_exc.IntegrityError:
                    error = "Username or email is already in use."
                if not error:
                    return redirect(url_for("staff_accounts_admin"))
            staff = rows(
                db.session,
                staff_query()
                .add_columns((Staff.status == "Active").label("active"))
                .order_by(Staff.staff_id),
            )
        from workspace import module_context

        return render_template(
            "staff_accounts.html",
            staff=staff,
            roles=STAFF_ROLES,
            error=error,
            **module_context(
                "staff",
                "Employee Accounts",
                "Create employee sign-ins, reset passwords and assign tasks.",
            )
        )
