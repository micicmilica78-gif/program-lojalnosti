"""MariaDB administration for the tables in the loyalty ER model."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pymysql
from flask import abort, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from account_auth import csrf_token
from database import TABLES, transaction
import hmac


def verify_form():
    expected = session.get("csrf", "")
    supplied = request.form.get("csrf", "")
    if not expected or not hmac.compare_digest(expected, supplied):
        abort(400)


def columns(db, table):
    db.cursor.execute(f"SHOW COLUMNS FROM `{table}`")
    return {row["Field"]: row for row in db.cursor.fetchall()}


def parse_fields(table, metadata, editing):
    key, fields = TABLES[table]
    values = {}
    for field in fields.split() + ([key] if table == "Membership_Cards" and not editing else []):
        if field == "password_hash":
            password = request.form.get("password", "")
            if password:
                if len(password) < 8:
                    raise ValueError("Password must contain at least 8 characters.")
                values[field] = generate_password_hash(password)
            elif not editing:
                raise ValueError("Password is required.")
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


def install_management(app):
    @app.get("/manage")
    def database_index():
        return render_template("database_index.html", tables=list(TABLES))

    @app.route("/manage/<table>", methods=["GET", "POST"])
    def database_table(table):
        if table not in TABLES:
            abort(404)
        key, fields = TABLES[table]
        error = None
        editing = request.args.get("edit")
        try:
            with transaction() as db:
                metadata = columns(db, table)
                if request.method == "POST":
                    verify_form()
                    action = request.form.get("action")
                    record_id = request.form.get("record_id")
                    if action == "delete":
                        if request.form.get("confirm") != "yes":
                            raise ValueError("Confirm deletion first.")
                        db.cursor.execute(f"DELETE FROM `{table}` WHERE `{key}`=%s", (record_id,))
                    elif action == "save":
                        values = parse_fields(table, metadata, bool(record_id))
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
                form_fields = fields.split() + ([key] if table == "Membership_Cards" and not editing else [])
                options = {}
                for field in form_fields:
                    if field in REFERENCES:
                        target, label = REFERENCES[field]
                        target_key = TABLES[target][0]
                        options[field] = [(row[target_key], row[label]) for row in db.list(target)]
                return render_template(
                    "database_table.html", options=options, table=table, key=key, names=names,
                    rows=rows, record=record, form_fields=form_fields,
                    metadata=metadata, csrf=csrf_token(), error=error,
                )
        except (ValueError, InvalidOperation):
            error = "Check required fields and their values."
        except pymysql.IntegrityError:
            error = "The change conflicts with an existing record or relationship."
        except pymysql.MySQLError:
            return "Database unavailable.", 503
        return render_template("database_error.html", error=error, table=table), 400

    @app.before_request
    def connect_legacy_loyalty_pages():
        endpoint = request.endpoint or ""
        mapping = {
            "customer_directory_page": "Members", "customer_profiles_page": "Members",
            "customer_groups_page": "Membership_Tiers", "customer_activity_page": "Points_Ledger",
            "loyalty_overview_page": "Points_Ledger", "points_issued_page": "Points_Ledger",
            "points_redeemed_page": "Points_Ledger", "outstanding_points_page": "Points_Ledger",
            "reward_redemption_page": "Redeemed_Rewards", "membership_growth_report_page": "Members",
            "membership_distribution_report_page": "Membership_Tiers",
            "register_page": "Members", "portal_page": "Members",
            "membership_level_settings_page": "Membership_Tiers",
            "points_rules_page": "Calculation_Rules", "management_page": "Points_Ledger",
            "catalog_page": "Rewards", "discounts_page": "Discounts",
            "redemption_rules_page": "Rewards", "sales_channels_settings_page": "Sales_Channels",
            "all_transactions_page": "Transactions", "transaction_details_page": "Transactions",
            "refunds_page": "Refunds", "custom_reports_page": "Reports",
        }
        if endpoint in mapping:
            return redirect(url_for("database_table", table=mapping[endpoint]))
