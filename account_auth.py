"""Database-backed authentication and member visibility."""
import hmac
import os
import secrets
from datetime import datetime

import pymysql
from flask import abort, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database import transaction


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
        db.cursor.execute(
            "SELECT admin_id, username, password_hash FROM Administrators "
            "WHERE (username=%s OR admin_email=%s) AND username IS NOT NULL AND password_hash IS NOT NULL",
            (username, username),
        )
        admin = db.cursor.fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            return dict(role="admin", id=admin["admin_id"], username=admin["username"])
        accounts = db.list("User_Accounts", {"username": username})
        if not accounts:
            members = db.list("Members", {"member_email": username})
            if members:
                accounts = db.list("User_Accounts", {"member_id": members[0]["member_id"]})
        for account in accounts:
            member = db.get("Members", account["member_id"])
            if (member and member["account_status"] == "Active"
                    and member["membership_status"] == "Active"
                    and check_password_hash(account["password_hash"], password)):
                db.update("User_Accounts", account["account_id"], {"last_login_date": datetime.now()})
                return dict(role="member", id=member["member_id"], username=account["username"])
    return None


def login_view():
    error = None
    if request.method == "POST":
        try:
            identity = authenticate()
        except pymysql.MySQLError:
            return render_template("auth/login.html", error="Database unavailable.", csrf=csrf_token()), 503
        if identity:
            session.clear()
            session.update(username=identity["username"], role=identity["role"], identity_id=identity["id"])
            session.permanent = bool(request.form.get("remember"))
            return redirect(url_for("account_home"))
        error = "Invalid username or password."
    return render_template("auth/login.html", error=error, csrf=csrf_token())


def install_auth(app):
    @app.before_request
    def enforce_access():
        endpoint = request.endpoint
        if endpoint is None or endpoint == "static":
            return
        if endpoint in {"login", "forgot_password", "logout"}:
            return
        role = session.get("role")
        ident = session.get("identity_id")
        if role not in {"admin", "member"} or not isinstance(ident, int):
            return redirect(url_for("login"))
        try:
            with transaction() as db:
                if role == "admin":
                    db.cursor.execute("SELECT admin_id FROM Administrators WHERE admin_id=%s AND username IS NOT NULL AND password_hash IS NOT NULL", (ident,))
                    valid = db.cursor.fetchone() is not None
                else:
                    member = db.get("Members", ident)
                    valid = bool(member and member["account_status"] == "Active"
                                 and member["membership_status"] == "Active")
        except pymysql.MySQLError:
            return "Database unavailable.", 503
        if not valid:
            session.clear()
            return redirect(url_for("login"))
        if role == "member" and endpoint != "account_home":
            abort(403)
        if role == "admin" and endpoint in {"customer_directory_page", "customer_profiles_page"}:
            return redirect(url_for("account_home"))

    @app.get("/account")
    def account_home():
        role = session["role"]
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
            tiers = {t["membership_tier_id"]: t["tier_name"] for t in db.list("Membership_Tiers")}
            records = []
            for member in members:
                records.append(dict(
                    name=member["member_first_name"] + " " + member["member_last_name"],
                    email=member["member_email"], phone=member["member_phone"],
                    tier=tiers.get(member["membership_tier_id"], ""),
                    status=member["membership_status"], member_id=member["member_id"],
                    balance=db.points_balance(member["member_id"]),
                    transactions=db.list("Transactions", {"member_id": member["member_id"]})
                        if role == "member" or selected is not None else [],
                    cards=db.list("Membership_Cards", {"member_id": member["member_id"]})
                        if role == "member" or selected is not None else [],
                    ledger=db.list("Points_Ledger", {"member_id": member["member_id"]})
                        if role == "member" or selected is not None else [],
                ))
        return render_template("account_directory.html", records=records, role=role,
                               username=session["username"], selected=selected if role == "admin" else None)
