"""Database-backed authentication and member visibility."""

import hmac
import secrets
from datetime import datetime

from flask import abort, redirect, render_template, request, session, url_for
from sqlalchemy import exc as sa_exc
from sqlalchemy import func, select
from werkzeug.security import check_password_hash

from database import transaction
from models import Administrator, PointsLedger
from orm import one
from staff_accounts import authenticate_staff, valid_staff


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def authenticate():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    token = request.form.get("csrf", "")
    if not session.get("csrf") or not hmac.compare_digest(session["csrf"], token):
        abort(400)
    if not username or len(username) > 254 or len(password) > 1024:
        return None
    with transaction() as db:
        admin = one(
            db.session,
            select(
                Administrator.admin_id,
                Administrator.username,
                Administrator.password_hash,
            ).where(
                (Administrator.username == username)
                | (Administrator.admin_email == username),
                Administrator.username.is_not(None),
                Administrator.password_hash.is_not(None),
            ),
        )
        if admin and check_password_hash(admin["password_hash"], password):
            return dict(role="admin", id=admin["admin_id"], username=admin["username"])
        accounts = db.list("User_Accounts", {"username": username})
        if not accounts:
            members = db.list("Members", {"member_email": username})
            if members:
                accounts = db.list(
                    "User_Accounts", {"member_id": members[0]["member_id"]}
                )
        for account in accounts:
            member = db.get("Members", account["member_id"])
            if (
                member
                and member["member_status"] == "Active"
                and check_password_hash(account["password_hash"], password)
            ):
                db.update(
                    "User_Accounts",
                    account["account_id"],
                    {"last_login_date": datetime.now()},
                )
                return dict(
                    role="member", id=member["member_id"], username=account["username"]
                )
        return authenticate_staff(db, username, password)


def login_view():
    error = None
    if request.method == "POST":
        try:
            identity = authenticate()
        except sa_exc.DBAPIError:
            return (
                render_template(
                    "auth/login.html", error="Database unavailable.", csrf=csrf_token()
                ),
                503,
            )
        if identity:
            session.clear()
            session.update(
                username=identity["username"],
                role=identity["role"],
                identity_id=identity["id"],
            )
            if identity["role"] == "staff":
                session["staff_revision"] = identity["revision"]
            csrf_token()
            session.permanent = bool(request.form.get("remember"))
            destination = {
                "admin": "welcome_page",
                "member": "account_home",
                "staff": "employee_home",
            }
            return redirect(url_for(destination[identity["role"]]))
        error = "Invalid username or password."
    return render_template(
        "auth/login.html", error=error, invalid_login=bool(error), csrf=csrf_token()
    )


def install_auth(app):
    @app.before_request
    def enforce_access():
        if app.testing and app.config.get("TEST_PROGRAM"):
            return app.config["TEST_AUTH"]()
        endpoint = request.endpoint
        if endpoint is None or endpoint == "static":
            return
        if endpoint in {"login", "forgot_password", "logout"}:
            return
        if request.method == "POST" and (
            not session.get("csrf")
            or not hmac.compare_digest(
                session["csrf"].encode(), request.form.get("csrf", "").encode()
            )
        ):
            abort(400)
        role = session.get("role")
        ident = session.get("identity_id")
        if role not in {"admin", "member", "staff"} or not isinstance(ident, int):
            return redirect(url_for("login"))
        try:
            with transaction() as db:
                if role == "admin":
                    valid = (
                        db.session.scalar(
                            select(Administrator.admin_id).where(
                                Administrator.admin_id == ident,
                                Administrator.username.is_not(None),
                                Administrator.password_hash.is_not(None),
                            )
                        )
                        is not None
                    )
                elif role == "staff":
                    valid = valid_staff(db, ident)
                else:
                    member = db.get("Members", ident)
                    valid = bool(member and member["member_status"] == "Active")
        except sa_exc.DBAPIError:
            return "Database unavailable.", 503
        if not valid:
            session.clear()
            return redirect(url_for("login"))
        if role == "member" and endpoint not in {"account_home", "qr_image"}:
            abort(403)
        if role == "staff" and endpoint not in {"employee_home", "employee_complete"}:
            abort(403)

    @app.get("/account")
    def account_home():
        role = session["role"]
        if role == "member":
            from flask import g

            from loyalty import wallet
            from workspace import current

            d = current()
            m = g.store.by_id[session["identity_id"]]
            d.issue_card(m)
            return render_template(
                "member_account.html",
                m=m,
                w=wallet(m),
                transactions=[t for t in d.transactions() if t["member_id"] == m["id"]],
                events=[e for e in d.events if e["member_id"] == m["id"]],
            )
        with transaction() as db:
            selected = request.args.get("member_id")
            if role == "admin":
                if selected is None:
                    members = db.list("Members")
                else:
                    try:
                        member_id = int(selected)
                    except ValueError:
                        abort(400)
                    member = db.get("Members", member_id)
                    if not member:
                        abort(404)
                    members = [member]
            else:
                members = [db.get("Members", session["identity_id"])]
            tiers = {
                t["membership_tier_id"]: t["tier_name"]
                for t in db.list("Membership_Tiers")
            }
            balances = dict(
                db.session.execute(
                    select(
                        PointsLedger.member_id, func.sum(PointsLedger.points_amount)
                    ).group_by(PointsLedger.member_id)
                ).all()
            )
            records = []
            for member in members:
                records.append(
                    dict(
                        name=member["member_first_name"]
                        + " "
                        + member["member_last_name"],
                        email=member["member_email"],
                        phone=member["member_phone"],
                        tier=tiers.get(member["membership_tier_id"], ""),
                        status=member["member_status"],
                        member_id=member["member_id"],
                        balance=balances.get(member["member_id"], 0),
                        transactions=(
                            db.list("Transactions", {"member_id": member["member_id"]})
                            if role == "member" or selected is not None
                            else []
                        ),
                        cards=(
                            db.list(
                                "Membership_Cards", {"member_id": member["member_id"]}
                            )
                            if role == "member" or selected is not None
                            else []
                        ),
                        ledger=(
                            db.list("Points_Ledger", {"member_id": member["member_id"]})
                            if role == "member" or selected is not None
                            else []
                        ),
                    )
                )
        from workspace import module_context

        page = module_context(
            "customers",
            "Member Directory",
            "Member accounts with level, status and points balance.",
        )
        if selected is not None and records:
            page["page_title"] = records[0]["name"]
            page["page_description"] = " · ".join(
                x for x in (records[0]["email"], records[0]["phone"]) if x
            )
        return render_template(
            "account_directory.html",
            records=records,
            role=role,
            selected=selected if role == "admin" else None,
            **page,
        )
