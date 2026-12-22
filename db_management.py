"""MariaDB administration for the tables in the loyalty ER model."""

import hmac
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import abort, redirect, render_template, request, session, url_for
from sqlalchemy import delete
from sqlalchemy import exc as sa_exc
from werkzeug.security import generate_password_hash

from account_auth import csrf_token
from database import TABLES, transaction
from models import TABLE_MODELS, Report


def verify_form():
    expected = session.get("csrf", "")
    supplied = request.form.get("csrf", "")
    if not expected or not hmac.compare_digest(expected, supplied):
        abort(400)


def columns(table):
    model = TABLE_MODELS[table.lower()]
    return {
        col.name: {
            "Null": "YES" if col.nullable else "NO",
            "Default": (
                str(col.server_default.arg) if col.server_default is not None else None
            ),
            "Type": str(col.type).lower(),
        }
        for col in model.__table__.columns
    }


# An administrator may not set another administrator's sign-in details: one person
# could then act as two and pass the independent approval checks. Sign-in details
# of other administrators are set with provision_accounts.py.
CREDENTIALS = {"Administrators": ("username", "password_hash")}


def form_fields(table, editing, own):
    """Editable columns. Sign-in details change only on the administrator's own record."""
    key, fields = TABLES[table]
    return [
        f
        for f in fields.split()
        + ([key] if table == "Membership_Cards" and not editing else [])
        if own or f not in CREDENTIALS.get(table, ())
    ]


def parse_fields(table, metadata, editing, own):
    values = {}
    if not own and (
        request.form.get("password")
        or any(request.form.get(f) for f in CREDENTIALS.get(table, ()))
    ):
        raise ValueError("Only an administrator can change their own sign-in details.")
    for field in form_fields(table, editing, own):
        if field == "password_hash":
            password = request.form.get("password", "")
            if password:
                if len(password) < 8:
                    raise ValueError("Password must contain at least 8 characters.")
                values[field] = generate_password_hash(password)
            continue
        value = request.form.get(field, "").strip()
        info = metadata[field]
        if not value:
            if info["Null"] == "YES":
                values[field] = None
            elif info["Default"] is not None and not editing:
                continue
            else:
                raise ValueError("Required field: " + field)
        else:
            kind = info["Type"].lower()
            if kind.startswith(("bigint", "int", "smallint", "tinyint")):
                value = int(value)
            elif kind.startswith(("decimal", "numeric")):
                value = Decimal(value)
                if not value.is_finite():
                    raise ValueError("Invalid number.")
            elif kind.startswith("datetime"):
                value = datetime.fromisoformat(value)
            elif kind.startswith("date"):
                value = date.fromisoformat(value)
            values[field] = value
    return values


REFERENCES = {
    "admin_id": ("Administrators", "admin_email"),
    "member_id": ("Members", "member_email"),
    "membership_tier_id": ("Membership_Tiers", "tier_name"),
    "sales_channel_id": ("Sales_Channels", "channel_name"),
    "transaction_id": ("Transactions", "transaction_status"),
    "rule_id": ("Calculation_Rules", "points_per_unit"),
    "discount_id": ("Discounts", "discount_name"),
    "reward_id": ("Rewards", "reward_name"),
}


def page(table=None):
    from workspace import module_context

    context = module_context(
        "settings",
        "Database Tables",
        "Browse the loyalty database. Only administrators and reports can be edited here.",
    )
    if table:
        context.update(
            page_title=table.replace("_", " "),
            page_description=(
                "Editable table."
                if table in {"Administrators", "Reports"}
                else "Read-only table."
            ),
        )
    return context


def install_management(app):
    @app.get("/manage")
    def database_index():
        return render_template("database_index.html", tables=list(TABLES), **page())

    @app.route("/manage/<table>", methods=["GET", "POST"])
    def database_table(table):
        if table not in TABLES:
            abort(404)
        key, fields = TABLES[table]
        error = None
        editable = table in {"Administrators", "Reports"}
        if not editable and (request.method == "POST" or "edit" in request.args):
            abort(403)
        editing = request.args.get("edit")
        target = request.form.get("record_id") if request.method == "POST" else editing
        own = bool(
            table == "Administrators"
            and target
            and target.isdigit()
            and int(target) == session.get("identity_id")
            and session.get("role") == "admin"
        )
        try:
            with transaction() as db:
                metadata = columns(table) if editable else {}
                if request.method == "POST":
                    verify_form()
                    action = request.form.get("action")
                    record_id = request.form.get("record_id")
                    if action == "delete":
                        if table == "Administrators":
                            abort(403)
                        if request.form.get("confirm") != "yes":
                            raise ValueError("Confirm deletion first.")
                        db.session.execute(
                            delete(Report).where(Report.report_id == record_id)
                        )
                    elif action == "save":
                        values = parse_fields(table, metadata, bool(record_id), own)
                        if record_id:
                            db.update(table, record_id, values)
                        else:
                            db.insert(table, values)
                    else:
                        abort(400)
                    return redirect(url_for("database_table", table=table))
                rows = db.list(table)
                record = db.get(table, editing) if editing else None
                if editing and not record:
                    abort(404)
                names = [key] + [f for f in fields.split() if f != "password_hash"]
                fields_shown = form_fields(table, editing, own) if editable else []
                options = {}
                for field in fields_shown:
                    if field in REFERENCES:
                        target, label = REFERENCES[field]
                        target_key = TABLES[target][0]
                        options[field] = [
                            (row[target_key], row[label]) for row in db.list(target)
                        ]
                return render_template(
                    "database_table.html",
                    options=options,
                    editable=editable,
                    table=table,
                    key=key,
                    names=names,
                    rows=rows,
                    record=record,
                    form_fields=fields_shown,
                    own=own,
                    metadata=metadata,
                    csrf=csrf_token(),
                    error=error,
                    **page(table),
                )
        except (ValueError, InvalidOperation):
            error = "Check required fields and their values."
        except sa_exc.IntegrityError:
            error = "The change conflicts with an existing record or relationship."
        except sa_exc.DBAPIError:
            return "Database unavailable.", 503
        return (
            render_template(
                "database_error.html", error=error, table=table, **page(table)
            ),
            400,
        )
