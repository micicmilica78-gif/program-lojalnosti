"""V2.5 form actions operating on the workspace copy supplied by render_work.

The caller owns role checks, duplicate submissions, commit and error handling.
Handlers may update the rendering context or return a notice or download.
"""

import json
import re
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from secrets import randbelow, token_urlsafe

from flask import Response, url_for

from access import APPROVERS, employee
from loyalty import (
    check,
    day_of,
    member,
    net_debt,
    shift,
    spend,
    wallet,
)


def integer(f, key, low=0, high=100000000):
    n = int(f.get(key, "0") or 0)
    check(low <= n <= high, "Check the allowed range for " + key + ".")
    return n


def correct_balance(d, m, r):
    check(m["status"] == "Active", "Corrections require an active account.")
    n = r["amount"]
    if n > 0:
        d.grant(m, n, "Manual", r["id"])
    else:
        before = wallet(m)["net"]
        parts = spend(m, -n)
        d.event(m, "Adjustment", n, r["id"], r["reason"], before, parts)


def perform(d, m, f, ctx):
    """Dispatch an authorized form against the selected member and workspace copy."""
    action = f["action"]
    mid = m["id"]
    reason = f.get("reason", "").strip()[:250]
    if action == "advance":
        return _advance_clock(d, f)
    if action == "revoke":
        m["card"] = None
        d.log("Card revoked", mid)
        return "The old card is no longer valid."
    if action in ("quote", "quote_points", "reserve"):
        return _checkout(d, m, mid, f, ctx, action)
    if action in (
        "capture",
        "unknown",
        "fail",
        "deliver",
        "send",
        "cancel",
        "return",
        "exchange",
        "replace",
        "add_reward",
        "sync",
    ):
        return _update_order(d, mid, f, ctx, action, reason)
    if action in ("register", "activate", "contact"):
        return _update_registration(d, m, mid, f, ctx, action)
    if action == "student":
        check(m["status"] == "Active" and reason, "Verification evidence required.")
        m["student_until"] = shift(d.today, 12).isoformat()
        d.grant(m, 2000, "Student", "Verification")
        m.setdefault("student_history", []).insert(
            0, [d.now(), reason, d.actor, m["student_until"]]
        )
        d.log("Student verified", mid, reason)
        return "Verification recorded. The first award can only be issued once."
    if action == "choices":
        return _record_choices(d, m, mid, f)
    if action == "notify":
        return _send_notification(d, m, f, reason)
    if action == "retry":
        msg = next(msg for msg in d.messages if msg["message_id"] == f["ref"])
        d.deliver_message(m, msg, f["outcome"])
        return "Delivery attempt recorded in the demo."
    if action == "review":
        u = next(u for o in d.orders for u in o["units"] if u["id"] == f["unit"])
        d.review(
            m, u, reason, integer(f, "rating", 1, 5), "rewarded" in f, "accept" in f
        )
        return "Review queued for moderation."
    if action in ("moderate", "edit", "remove", "allow_edit"):
        return _update_review(d, m, mid, f, action, reason)
    return administer(d, m, f, ctx, action, reason)


def administer(d, m, f, ctx, action, reason):
    """Dispatch account, report, approval, catalog and program configuration actions."""
    mid = m["id"]
    if action == "extract":
        return _extract_summary(d, f)
    if action == "resolve":
        index = integer(f, "alert", 0, len(d.alarms) - 1)
        check(
            reason and index not in d.decisions, "Enter a decision for an open alert."
        )
        d.decisions[index] = [d.now(), d.actor, reason]
        d.log("Alert closed", str(index + 1), reason)
        return "Investigation recorded."
    if action == "recovery":
        return _recover_access(d, m, mid, f)
    if action == "export":
        return _export_member(d, m, mid)
    if action == "request":
        return _open_request(d, m, mid, f, reason)
    if action == "decide":
        return _decide_request(d, f, reason)
    if action == "catalog":
        return _edit_catalog(d, f, reason)
    if action == "launch":
        return _configure_launch(d, f, reason)
    if action in ("discount", "discount_decision"):
        return _edit_discount(d, f, ctx, action, reason)
    if action == "promo":
        return _draft_promotion(d, f, reason)
    if action == "approve":
        return _approve_promotion(d, f)
    if action == "simulate":
        return _simulate_rule(d, f, reason)
    if action == "apply_rule":
        return _apply_rule(d, f, reason)
    if action == "budget":
        check(reason, "Provide the finance approval note.")
        d.budget = integer(f, "budget", 1)
        if f.get("catalog_budget"):
            d.catalog_budget = integer(f, "catalog_budget", 1)
        d.check_budgets()
        d.log("Budget approval", "Program", reason)
        return "Program budget updated."
    if action == "stock":
        return _adjust_stock(d, f, ctx, reason)
    raise ValueError("Unknown demo action.")


def _advance_clock(demo, form):
    days = integer(form, "days", 0, 366)
    minutes = integer(form, "minutes", 0, 1440)
    hour, minute = map(int, demo.now()[11:16].split(":"))
    rollover = (60 * hour + minute + minutes) // 1440
    for _ in range(days):
        demo.today += timedelta(days=1)
        demo.minutes += 1440
        demo.tick()
        demo.daily()
    demo.minutes += minutes
    if rollover:
        demo.today += timedelta(days=1)
        demo.tick()
        demo.daily()
    demo.tick()
    return "Demo clock updated."


# Checkout and order lifecycle


def _checkout(demo, account, member_id, form, context, action):
    if action in ("quote", "quote_points"):
        key = token_urlsafe(12)
        ident = member_id if form.get("buyer") == "member" else ""
        check(
            member_id or form.get("buyer") != "member",
            "Register or select a member first.",
        )
        pos = form.get("pos") == "yes"
        cashier = form.get("cashier", "TEAM-002")
        scan = ""
        check(
            form.get("buyer") in ("member", "business", "guest"),
            "Select the account type.",
        )
        store = form.get("store", "primary")
        if pos:
            check(
                demo.cashiers.get(cashier) == store,
                "Choose a cashier assigned to this store.",
            )
        if pos and ident:
            scan = (
                demo.issue_card(account)["token"]
                if not demo.operator_id and form.get("simulate")
                else form.get("scan", "").strip()
            )
            ident = demo.scan(scan, key, cashier)
            check(
                ident == member_id,
                "The card belongs to a different member. Select the correct account.",
            )
        pickup_only = "pickup_only" in form
        if pickup_only:
            check(
                pos and ident and form.get("reward") and not form.get("replacement"),
                "Select a member and a reward for store pickup.",
            )
        items = [] if pickup_only else [form["sku"]] * integer(form, "qty", 0, 10)
        if not pickup_only and form.get("second"):
            items += [form["second"]] * integer(form, "qty2", 1, 10)
        params = dict(
            mid=ident,
            store=store,
            items=items,
            location="Retail Store" if pos else form.get("channel", "Online Store"),
            method="Cash" if pickup_only else form["method"],
            delivery=form["delivery"],
            use=action == "quote_points" or "use" in form,
            reward=form.get("reward", ""),
            qty=integer(form, "rewards", 1, 10) if form.get("reward") else 1,
            gift=0 if pickup_only else integer(form, "gift"),
            bank="bank" in form,
            regular=form.get("buyer") != "business",
            replacement=form.get("replacement", ""),
        )
        q = demo.quote(**params)
        demo.drafts[key] = (params, q, scan, cashier)
        context.update(quote=q, key=key, mid=ident or member_id)
        return "Estimate only. Stock and points are checked again at confirmation."
    key = form["key"]
    params, q, scan, cashier = demo.drafts[key]
    if key in demo.done:
        context["redirect"] = url_for("all_orders_page", order=demo.done[key]["id"])
        return
    check(
        demo.quote(**params) == q,
        "Quote changed. Review a fresh estimate and accept it again.",
    )
    purchase = demo.reserve(key, params, "accept" in form, scan, cashier)
    if form.get("outage"):
        check(
            purchase["channel"] == "Retail Store"
            and purchase["member_id"]
            and not (purchase["reward_points"] or purchase["credit"]),
            "Offline spending is unavailable. Only identified earning purchases can be queued.",
        )
        for unit in purchase["units"]:
            unit.update(sync_pending=True, reconnect=form.get("outage") == "retry")
    if "complete" in form and purchase["reservation"] == "Reserved":
        demo.pay(purchase)
        if purchase["channel"] == "Retail Store":
            for line_item in purchase["units"]:
                demo.deliver(purchase, line_item["id"])
    context["redirect"] = url_for("all_orders_page", order=purchase["id"])
    return


def _update_order(demo, member_id, form, context, action, reason):
    purchase = next(
        purchase for purchase in demo.orders if purchase["id"] == form["order"]
    )
    uid = form.get("unit", "")
    line_item = (
        next(line_item for line_item in purchase["units"] if line_item["id"] == uid)
        if uid
        else None
    )
    if action in ("deliver", "send", "return", "exchange", "replace", "sync"):
        check(line_item, "Select an order unit.")
    if purchase["reservation"] == "Checking":
        check(action in ("fail", "capture"), "Resolve the payment incident first.")
    if action == "sync":
        demo.retry_sync(uid)
    elif action == "capture":
        demo.pay(purchase)
        if purchase["channel"] == "Retail Store":
            for unit in purchase["units"]:
                if unit["state"] == "Pending":
                    demo.deliver(purchase, unit["id"])
    elif action == "unknown":
        check(purchase["reservation"] == "Reserved", "Check the current reservation.")
        purchase.update(reservation="Checking", unknown=demo.clock(), checks=1)
        demo.log("Payment check", purchase["id"], "Blocked until resolved")
        if purchase["member_id"]:
            demo.notify(
                demo.members[purchase["member_id"]],
                "Payment check",
                purchase["id"],
                "Points are on hold pending verification.",
            )
    elif action == "fail":
        check(
            purchase["payment"] == "Pending",
            "Payment already settled. Use a cancellation or return.",
        )
        demo.cancel(purchase, reason="Failed")
    elif action == "send":
        check(
            line_item["state"] == "Pending"
            and (purchase["payment"] == "Captured" or purchase["method"] == "COD"),
            "Confirm payment first.",
        )
        check(
            not line_item.get("sent") and purchase["reservation"] != "Checking",
            "Review delivery status.",
        )
        line_item["sent"] = demo.now()
        if purchase["member_id"]:
            demo.notify(
                demo.members[purchase["member_id"]],
                "Dispatch",
                uid,
                "Shipment sent · " + uid,
            )
        demo.log("Shipped", uid)
    elif action == "deliver":
        if purchase["method"] == "COD" and purchase["payment"] == "Pending":
            demo.pay(purchase)
        demo.deliver(purchase, uid)
    elif action == "cancel":
        check(
            purchase["reservation"] != "Checking", "Resolve the payment incident first."
        )
        check(
            str(purchase["revision"])
            == form.get("revision", str(purchase["revision"])),
            "Order changed. Review the new amounts.",
        )
        demo.cancel(
            purchase, uid, reason or "Cancelled", "accept" in form, "merchant" in form
        )
    elif action in ("return", "replace"):
        check(
            action != "replace" or not line_item["reward"],
            "Return a reward separately.",
        )
        demo.refund(purchase, line_item, reason, "restock" in form)
        if action == "replace":
            line_item["replacement_requested"] = True
            context["redirect"] = url_for(
                "pos_page" if purchase["channel"] == "Retail Store" else "cart_page",
                member_id=demo.owner(purchase["member_id"])["id"]
                if purchase["member_id"]
                else member_id,
                replacement=uid,
                store=purchase["store"],
            )
            return
    elif action == "exchange":
        check(
            reason and line_item["state"] == "Delivered", "Provide an exchange reason."
        )
        demo.log("Same SKU exchange", uid, reason + " · unchanged price and points")
    elif action == "add_reward":
        check(
            not any(i.get("sent") or i.get("delivered") for i in purchase["units"])
            and purchase["reservation"] in ("Reserved", "Confirmed")
            and "accept" in form,
            "Accept before packing.",
        )
        extra = demo.quote(
            purchase["member_id"],
            [],
            location=purchase["channel"],
            store=purchase["store"],
            delivery=purchase["delivery"],
            reward=form["reward"],
            addition=True,
        )
        a = extra["units"][0]
        check(
            purchase["channel"] != "Retail Store"
            and purchase["member_id"]
            and str(a["offer_version"]) == form.get("version_" + a["sku"]),
            "Select an offer available for online delivery.",
        )
        a["id"] = purchase["id"] + "-" + str(len(purchase["units"]) + 1)
        a["alloc"] = spend(demo.members[purchase["member_id"]], a["points"], True)
        purchase["units"].append(a)
        purchase["reward_points"] += a["points"]
        purchase["revision"] += 1
        customer = demo.members[purchase["member_id"]]
        demo.event(
            customer,
            "Reserved",
            0,
            a["id"],
            str(a["points"]) + " accepted for extra reward",
            wallet(customer)["net"],
            a["alloc"],
            purchase["channel"],
        )
        demo.check_budgets()
        if purchase["payment"] == "Captured" and purchase["method"] != "COD":
            demo.debit(purchase, a)
        demo.log("Reward added before packing", a["id"], str(a["points"]))
    if (
        action in ("capture", "fail")
        and purchase.get("unknown")
        and purchase["member_id"]
    ):
        demo.log("Payment check resolved", purchase["id"], purchase["payment"])
        demo.notify(
            demo.members[purchase["member_id"]],
            "Payment resolved",
            purchase["id"],
            purchase["payment"] + " · " + purchase["id"],
        )
    context["redirect"] = url_for("all_orders_page", order=purchase["id"])
    return


# Membership, communication and reviews


def _update_registration(demo, account, member_id, form, context, action):
    email = form["email"].strip().lower()
    phone = re.sub(r"[\s()+-]", "", form.get("phone", ""))
    if action == "register" and any(
        x["email"] == email or (phone and x["phone"].lstrip("+") == phone)
        for x in demo.members.values()
    ):
        demo.alarms.append(
            [demo.stamp, demo.actor, "Duplicate registration attempt", "Registration"]
        )
        raise ValueError("Check your details or use account recovery.")
    check(
        re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        and form.get("verify")
        and not any(
            x["email"] == email and (action == "register" or x != account)
            for x in demo.members.values()
        ),
        "Check your details or use account recovery.",
    )
    if action == "register":
        member_id = (
            "LM-" + token_urlsafe(10)
            if demo.operator_id
            else f"LM-{100 + len(demo.members)}"
        )
        account = member(member_id, "Temporary member", demo.stamp, "Temporary")
        check(
            form.get("channel", "Online Store")
            in ("Online Store", "Mobile", "Retail Store"),
            "Check registration source.",
        )
        account.update(
            email=email, dob="", terms="", channel=form.get("channel", "Online Store")
        )
        demo.members[member_id] = account
    if action != "register" or form.get("full"):
        check(
            account["status"] in ("Active", "Temporary")
            and phone.isdigit()
            and 8 <= len(phone) <= 15
            and form["otp"] == "123456"
            and not any(
                x != account and x["phone"].lstrip("+") == phone
                for x in demo.members.values()
            ),
            "Verify the phone or use account recovery.",
        )
        check(
            form["first"].strip()
            and form["last"].strip()
            and form.get("terms")
            and form.get("access"),
            "Complete the membership requirements.",
        )
        dob = account["dob"] if account["verified"] else form["dob"]
        check(
            shift(day_of(dob), 216) <= demo.today,
            "Membership requires age 18 or older.",
        )
        account.update(
            email=email,
            phone="+" + phone,
            display_name=form["first"].strip() + " " + form["last"].strip(),
            dob=dob,
            terms=demo.rules["version"]
            if not account["verified"]
            else account["terms"],
            status="Active",
            verified=True,
            card=None,
        )
        for purchase in demo.orders:
            if purchase["member_id"] == member_id:
                for line_item in purchase["units"]:
                    demo.activate(account, line_item, purchase)
    if action == "register" and account["channel"] == "Retail Store":
        demo.notify(
            account,
            "Privacy choices",
            member_id,
            "Open your member portal to choose communication preferences. All marketing is off until you opt in.",
        )
    demo.refresh(account, "Registration")
    demo.log("Registration or contact verification", member_id, account["status"])
    context["redirect"] = url_for("portal_page", member_id=member_id)
    return


def _record_choices(demo, account, member_id, form):
    check(account["status"] == "Active", "Activate membership first.")
    old = account["choices"]
    account["choices"] = [
        [kind, ch]
        for kind in ("Offers", "Birthday offers", "Review reminders", "Newsletter")
        for ch in ("Email", "SMS", "Push")
        if kind + ch in form
    ]
    for kind, ch in old + account["choices"]:
        if ([kind, ch] in old) != ([kind, ch] in account["choices"]):
            demo.consent_log.insert(
                0,
                [
                    demo.now(),
                    member_id,
                    kind,
                    ch,
                    "Granted" if [kind, ch] in account["choices"] else "Withdrawn",
                    "Member portal",
                    demo.rules["version"],
                ],
            )
    demo.log(
        "Consent v2.5 · member portal", member_id, str(account["choices"]), "Member"
    )
    return "Your communication choices have been saved for this demo."


def _send_notification(demo, account, form, reason):
    check(
        account["status"] == "Active"
        and [form["kind"], form["channel"]] in account["choices"],
        "No consent for this category and channel.",
    )
    check(
        reason and form["campaign"].strip(),
        "A campaign reference and message are required.",
    )
    demo.notify(
        account,
        form["kind"],
        form["campaign"].strip(),
        reason,
        form["channel"],
        True,
        form.get("outcome", "Sent"),
    )
    return "Delivery simulated. Duplicate references are ignored."


def _update_review(demo, account, member_id, form, action, reason):
    entry = next(
        entry
        for entry in demo.reviews
        if entry["id"] == form["review"]
        and (entry["member"] == member_id or demo.owner(entry["member"]) is account)
    )
    if action in ("edit", "remove"):
        check(account["status"] == "Active", "An active membership is required.")
    if action == "allow_edit":
        check(
            entry["status"] == "Rejected" and reason,
            "Record a review exception reason.",
        )
        entry["exception"] = True
        demo.log("Correction window approved", entry["id"], reason)
    elif action == "moderate":
        demo.moderate(entry, form["decision"], reason)
    elif action == "edit":
        check(reason and entry["status"] != "Removed", "Enter new text.")
        line_item = next(
            line_item
            for purchase in demo.orders
            for line_item in purchase["units"]
            if line_item["id"] == entry["unit"]
        )
        check(
            not entry["rewarded"]
            or entry["status"] != "Rejected"
            or entry.get("exception")
            or (demo.today - day_of(line_item["delivered"])).days <= 30,
            "Ask support to reopen the correction window.",
        )
        entry.update(text=reason, status="In review", exception=False)
        demo.log("Review edited", entry["id"])
        entry["history"].append(reason)
    elif entry["awarded"]:
        check(reason and entry["status"] != "Removed", "Provide a reason for removal.")
        entry["history"].append(demo.now() + " · Removal requested · " + reason)
        entry["status"] = "Removal requested"
        demo.log("Removal requested", entry["id"], reason)
    else:
        demo.moderate(entry, "Removed", "Member deletion")
    return "Review updated."


# Exports, recovery and support decisions


def _extract_summary(demo, form):
    channel = form["channel"]
    level = form["tier"]
    start = day_of(form["start"]).isoformat()
    end = day_of(form["end"]).isoformat()
    check(
        start <= end
        and level in ("All", "Non-member", *[tier["name"] for tier in demo.levels])
        and channel in ("All", "Retail Store", "Online Store", "Mobile"),
        "Check the report filters.",
    )
    rows = demo.extract(start, end, channel, level, demo.actor == "Finance")
    demo.log(
        "Aggregate export",
        demo.actor,
        f"{start} to {end} · {channel} · {level} · {len(rows)} rows",
    )
    data = dict(
        start=start,
        end=end,
        channel=channel,
        tier=level,
        as_of=demo.stamp,
        delivered=rows,
    )
    return Response(
        json.dumps(data, indent=2),
        mimetype="application/json",
        headers={
            "Content-Disposition": "attachment; filename=program-summary.json",
            "Cache-Control": "no-store",
        },
    )


def _recover_access(demo, account, member_id, form):
    check(account["status"] == "Active", "Request assistance from support.")
    if form.get("code"):
        check(
            account.get("recovery_deadline", 0) > demo.clock()
            and form["code"] == account.get("recovery_code"),
            "Request a new demo recovery code.",
        )
        account.pop("recovery_code")
        account.update(card=None, recovery_deadline=0)
        demo.log("Demo access reset", member_id, "Other demo sessions revoked")
        demo.notify(
            account, "Access", token_urlsafe(6), "Access reset. Previous card revoked."
        )
        return "Access reset simulated. The code and previous QR are invalid."
    if account.get("recovery_deadline", 0) > demo.clock() + 540:
        raise ValueError("Wait one minute before requesting another demo code.")
    account.update(
        recovery_code=str(randbelow(1000000)).zfill(6),
        recovery_deadline=demo.clock() + 600,
    )
    demo.log("Recovery code requested", member_id)
    return (
        "Demo recovery code · " + account["recovery_code"] + " · valid for ten minutes"
    )


def _export_member(demo, account, member_id):
    check(
        account["status"] in ("Active", "Temporary"),
        "Contact support for an account export.",
    )
    demo.log("Personal export", member_id)
    records = dict(
        profile={
            k: v
            for k, v in account.items()
            if k
            not in ("card", "recovery_code", "recovery_deadline", "staff", "linked")
        },
        points=[x for x in demo.events if demo.owner(x["member_id"]) is account],
        receipts=[
            dict(
                receipt=line_item["receipt"],
                order=purchase["id"],
                sku=line_item["sku"],
                name=line_item["name"],
                paid=line_item["paid"],
                gift=line_item["gift"],
                points=line_item["points"],
                date=line_item["delivered"],
                state=line_item["state"],
            )
            for purchase in demo.orders
            if demo.owner(purchase["member_id"]) is account
            for line_item in purchase["units"]
            if line_item.get("receipt")
        ],
    )
    return Response(
        json.dumps(records, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=member.json"},
    )


def _open_request(demo, account, member_id, form, reason):
    kind = form["kind"]
    check(reason, "Explain the request and include the record reference.")
    n = integer(form, "amount", -1000000, 1000000)
    if kind in (
        "Correction",
        "Merge",
        "Debt removal",
        "Suspend",
        "Reactivate",
        "Restore verified debt",
    ):
        check(form.get("proof", "").strip(), "Record a supporting evidence reference.")
    if kind == "Suspend":
        check(
            day_of(form["deadline"]) > demo.today, "Provide a future review deadline."
        )
    if kind == "Correction" and any(
        x["mid"] == member_id and x["kind"] == kind and x["date"] == demo.stamp
        for x in demo.requests
    ):
        demo.alarms.append([demo.stamp, demo.actor, "Repeated adjustment", member_id])
    if kind == "Correction":
        check(n and form.get("proof"), "Provide the amount and evidence.")
    entry = dict(
        id=f"REQ-{len(demo.requests) + 1}",
        kind=kind,
        mid=member_id,
        reason=reason,
        amount=n,
        proof=form.get("proof", "").strip(),
        actor=demo.actor,
        employee=f"ADMIN-{demo.operator_id}"
        if demo.operator_id
        else employee(demo.actor, form),
        opened=demo.now(),
        date=demo.stamp,
        status="Open",
        target=form.get("target", "").strip(),
        deadline=form.get("deadline", ""),
    )
    if kind == "Merge":
        check(
            form.get("identity_verified")
            and entry["target"] != member_id
            and entry["target"] in demo.members,
            "Support must verify both accounts and prior benefits.",
        )
        entry["identity_verified"] = True
    if kind == "Correction":
        related = [
            x
            for x in demo.requests
            if x["mid"] == member_id
            and x["kind"] == kind
            and x["status"] != "Rejected"
            and x["proof"].casefold() == entry["proof"].casefold()
        ]
        if abs(n) < 1000 and abs(n) + sum(abs(x["amount"]) for x in related) < 1000:
            correct_balance(demo, account, entry)
            entry.update(status="Posted", posted=demo.now())
    demo.requests.insert(0, entry)
    demo.log("Request opened", entry["id"], entry["employee"] + " · " + reason)
    if entry["status"] == "Posted":
        demo.log("Correction posted", entry["id"], entry["employee"] + " · " + reason)
        return "Correction posted. Independent follow-up is pending."
    return "Request recorded for review. No automatic reversal."


def _decide_request(demo, form, reason):
    entry = next(
        entry
        for entry in demo.requests
        if entry["id"] == form["ref"] and entry["status"] in ("Open", "Posted")
    )
    account = demo.members[entry["mid"]]
    kind = entry["kind"]
    reviewer = (
        f"ADMIN-{demo.operator_id}"
        if demo.operator_id
        else employee(demo.actor, form, deciding=True)
    )
    check(
        reviewer != entry["employee"] and reason,
        "A different approver and a reason are required.",
    )
    check(
        demo.actor in APPROVERS[kind] and form["decision"] in ("Approve", "Reject"),
        "Select the authorized reviewer.",
    )
    if entry["status"] == "Posted":
        entry.update(
            status="Reviewed" if form["decision"] == "Approve" else "Flagged",
            reviewer=reviewer,
            decided=demo.now(),
            decision_reason=reason,
        )
        if entry["status"] == "Flagged":
            demo.alarms.append(
                [demo.stamp, reviewer, "Correction flagged", entry["id"]]
            )
        demo.log(
            "Correction " + entry["status"].lower(),
            entry["id"],
            reviewer + " · " + reason,
        )
        return "Follow-up recorded. Any correction needs a new entry."
    if form["decision"] == "Approve":
        check(account["status"] not in ("Anonymized", "Deactivated"), "Account closed.")
        # Keep the same required field check for malformed requests.
        _ = entry["amount"]
        if kind == "Restore verified debt":
            old = demo.closed[entry["target"]]
            check(
                form.get("verified")
                and form.get("lawful")
                and not old.get("applied")
                and account["status"] == "Active",
                "Verify identity and an authorized, unused record.",
            )
            before = wallet(account)["net"]
            account["debt"] += old["debt"]
            account["welcome"] = account["welcome"] or old["welcome"]
            old["applied"] = account["id"]
            net_debt(account)
            demo.event(
                account, "Previous debt", -old["debt"], entry["id"], reason, before
            )
        if kind == "Account recovery":
            account.update(card=None, recovery_deadline=0)
        if kind == "Correction":
            correct_balance(demo, account, entry)
        elif kind == "Debt removal":
            before = wallet(account)["net"]
            account["debt"] = 0
            for grant in account["grants"]:
                grant["uncovered"] = 0
            demo.event(
                account,
                "Adjustment",
                wallet(account)["net"] - before,
                entry["id"],
                reason,
                before,
            )
        elif kind in ("Suspend", "Reactivate"):
            check(
                account["status"] == ("Active" if kind == "Suspend" else "Suspended"),
                "Check current status.",
            )
            account.update(
                status="Suspended" if kind == "Suspend" else "Active",
                card=None,
                review_due=entry["deadline"] if kind == "Suspend" else "",
            )
            if kind == "Reactivate":
                for order in demo.orders:
                    if order["member_id"] == account["id"]:
                        for unit in order["units"]:
                            demo.activate(account, unit, order)
                demo.refresh(account, "Account reactivated")
        elif kind == "Date of birth":
            check(
                shift(day_of(entry["target"]), 216) <= demo.today,
                "Adult membership only.",
            )
            account["dob"] = entry["target"]
        elif kind == "Close account":
            check(
                not any(
                    purchase["member_id"] == account["id"]
                    and any(
                        line_item["state"] == "Pending"
                        for line_item in purchase["units"]
                    )
                    for purchase in demo.orders
                ),
                "Resolve all open obligations first.",
            )
            check(
                not any(
                    line_item.get("sync_pending")
                    for purchase in demo.orders
                    if purchase["member_id"] == account["id"]
                    for line_item in purchase["units"]
                ),
                "Resolve receipt synchronization first.",
            )
            before = wallet(account)["net"]
            if form.get("lawful"):
                demo.closed[account["id"]] = dict(
                    debt=account["debt"], welcome=account["welcome"], ref=entry["id"]
                )
            account["debt"] = 0
            for grant in account["grants"]:
                grant["left"] = 0
            account.update(
                status="Anonymized",
                display_name="Former member",
                ended=demo.stamp,
                verified=False,
                student_until="",
                student_history=[],
                recovery_deadline=0,
                email="",
                phone="",
                dob="",
                choices=[],
                card=None,
            )
            account.pop("recovery_code", None)
            demo.notify(
                account,
                "Closure",
                entry["id"],
                "Membership closed. Contact the store for fiscal records.",
            )
            demo.event(
                account,
                "Closure",
                wallet(account)["net"] - before,
                entry["id"],
                reason,
                before,
            )
        elif kind == "Merge":
            other = demo.members[entry["target"]]
            check(
                form.get("verified")
                and account != other
                and other["status"] == account["status"] == "Active"
                and not any(
                    wallet(x)["reserved"] or x["debt"] or x["expected"]
                    for x in [account, other]
                ),
                "Verify identity, promotions and open obligations first.",
            )
            check(
                not any(
                    purchase["member_id"] in (other["id"], account["id"])
                    and any(
                        line_item["state"] == "Pending"
                        for line_item in purchase["units"]
                    )
                    for purchase in demo.orders
                ),
                "Resolve pending orders first.",
            )
            # Retain grant identifiers for later returns and hold corrections.
            old = wallet(other)["net"]
            before = wallet(account)["net"]
            account["grants"].extend(other["grants"])
            other["grants"] = []
            demo.event(account, "Transfer", old, entry["id"], reason, before)
            demo.event(other, "Transfer", -old, entry["id"], reason, old)
            other.update(
                status="Deactivated",
                card=None,
                ended=demo.stamp,
                merged_into=account["id"],
                choices=[],
            )
            account.setdefault("linked", []).extend(
                [other["id"], *other.get("linked", [])]
            )
            account["student_until"] = max(
                account["student_until"], other["student_until"]
            )
            account["student_history"] = sorted(
                account.get("student_history", []) + other.get("student_history", []),
                reverse=True,
            )
            demo.refresh(account, "Approved duplicate merge")
            account["welcome"] = account["welcome"] or other["welcome"]
            demo.log("Linked duplicate", other["id"], account["id"])
        entry["status"] = "Approved"
    else:
        entry["status"] = "Rejected"
    entry.update(decided=demo.now(), reviewer=reviewer, decision_reason=reason)
    demo.log(
        kind if entry["status"] == "Approved" else entry["status"],
        entry["id"],
        reviewer + " · " + entry["status"] + " · " + reason,
    )
    demo.notify(account, "Support", entry["id"], kind + " · " + entry["status"])
    return "Decision recorded."


# Catalog, campaigns, rules and inventory


def _edit_catalog(demo, form, reason):
    sku = form["sku"]
    entry = demo.rewards.get(sku, {})
    check(
        reason and form["start"] <= form["end"],
        "Enter a valid period and approval reference.",
    )
    check(
        demo.goods[sku]["eligible"]
        and form["channel"] in ("All", "Retail Store", "Online Store", "Mobile")
        and day_of(form["start"]) <= day_of(form["end"]),
        "Choose eligible goods and valid dates.",
    )
    check(
        not form.get("match_sku") or form["match_sku"] in demo.goods,
        "Unknown compatible SKU.",
    )
    check(
        not form.get("match") or form["match"] in demo.category_ids,
        "Unknown compatible category.",
    )
    if entry:
        demo.versions.append(dict(entry, sku=sku))
    demo.rewards[sku] = dict(
        name=demo.goods[sku]["name"],
        points=integer(form, "points", 1),
        tier=integer(form, "tier", 0, 2),
        limit=integer(form, "limit", 1, 100),
        cost=integer(form, "cost"),
        packing=integer(form, "packing"),
        joint=integer(form, "joint"),
        pickup=integer(form, "pickup"),
        description=form.get("description", ""),
        match=form.get("match", ""),
        match_sku=form.get("match_sku", ""),
        version=entry.get("version", 0) + 1,
        start=form["start"],
        end=form["end"],
        active="active" in form,
        channel=form["channel"],
    )
    demo.log("Catalog version approved", sku, reason)
    return "Offer updated. Confirmed orders retain their original price."


def _configure_launch(demo, form, reason):
    p = demo.goods[form["sku"]]
    check(
        p["eligible"]
        and form.get("channel", "All")
        in ("All", "Retail Store", "Online Store", "Mobile"),
        "Check launch merchandise and channel.",
    )
    day_of(form["date"])
    p.update(
        launch=form["date"],
        launch_channel=form.get("channel", "All"),
        hours=integer(form, "hours", 1, 720),
        allowed="allowed" in form,
        limit=integer(form, "limit", 1, 100),
    )
    demo.log("Early access configured", form["sku"], reason)
    return "Launch terms updated."


def _edit_discount(demo, form, context, action, reason):
    if action == "discount_decision":
        record = next(row for row in demo.discounts if row["id"] == form["ref"])
        check(
            (
                record["author"] != demo.actor
                and (not demo.operator_id or record.get("admin_id") != demo.operator_id)
            )
            and form["status"] in ("Active", "Draft"),
            "Independent decision required.",
        )
        demo.versions.append(dict(record))
        record.update(status=form["status"], version=record["version"] + 1)
        demo.log("Retail price " + form["status"], record["id"])
        return "Retail discount updated."
    ref = form.get("ref", "")
    existing = next((row for row in demo.discounts if row["id"] == ref), None)
    if existing:
        demo.versions.append(dict(existing))
        if form.get("archive"):
            demo.discounts.remove(existing)
            demo.log("Discount archived", ref)
            context["redirect"] = url_for("discounts_page")
            return
    try:
        value = Decimal(form["value"])
    except InvalidOperation:
        raise ValueError("Check the discount value.")
    kind = form["type"]
    check(
        value.is_finite()
        and 0 < value <= (100 if kind == "Percentage" else 100000000)
        and kind in ("Percentage", "Fixed amount"),
        "Invalid value.",
    )
    start, end = form.get("start", ""), form.get("end", "")
    channels = form.getlist("discountChannels")
    scope = form["scope"]
    targets = form.getlist("targets")
    check(
        scope in ("all", "categories", "products")
        and (scope == "all" or targets)
        and reason
        and channels,
        "Choose a scope, products and channels.",
    )
    check(
        not (start and end) or day_of(start) <= day_of(end),
        "End date must follow start date.",
    )
    if not existing:
        ref = "DISC-" + token_urlsafe(5)
        existing = dict(id=ref, version=0)
        demo.discounts.insert(0, existing)
    existing.update(
        name=reason,
        status="Draft",
        version=existing["version"] + 1,
        scope=scope,
        targets=targets,
        channels=channels,
        type=kind,
        value=float(value),
        start_date=start,
        end_date=end,
        author=demo.actor,
        admin_id=demo.operator_id,
    )
    demo.log("Retail price submitted", ref, reason)
    context["redirect"] = url_for("promotions_page")
    return


def _draft_promotion(demo, form, reason):
    check(
        form["start"] <= form["end"] and reason,
        "Provide a name and a valid date range.",
    )
    check(
        demo.goods[form["sku"]]["eligible"]
        and form["channel"] in ("All", "Retail Store", "Online Store", "Mobile")
        and form.get("payment", "All") in ("All", "Card", "COD", "Cash", "Installments")
        and day_of(form["start"]) <= day_of(form["end"]),
        "Select eligible merchandise, channel, payment and dates.",
    )
    category = form.get("category", "")
    exclude = form.get("exclude", "")
    check(
        not category or any(p["category"] == category for p in demo.goods.values()),
        "Invalid campaign category.",
    )
    check(not exclude or exclude in demo.goods, "Unknown excluded SKU.")
    c = dict(
        category=category,
        exclude=exclude,
        id="C-" + str(len(demo.promos) + 1),
        name=reason,
        sku=form["sku"],
        channel=form["channel"],
        tier=integer(form, "tier", 0, 2),
        pct=integer(form, "pct", 1, 100),
        payment=form.get("payment", "All"),
        version=1,
        description=form.get("description", ""),
        threshold=integer(form, "threshold"),
        budget=integer(form, "budget", 1),
        priority=integer(form, "priority"),
        limit=integer(form, "limit", 1),
        compatible="compatible" in form,
        start=form["start"],
        end=form["end"],
        status="Draft",
        held=0,
        spent=0,
        author=demo.actor,
        admin_id=demo.operator_id,
    )
    demo.promos.append(c)
    demo.log("Campaign drafted", c["id"], reason)
    return "Draft submitted."


def _approve_promotion(demo, form):
    c = next(c for c in demo.promos if c["id"] == form["ref"])
    check(
        (
            c["author"] != demo.actor
            and (not demo.operator_id or c.get("admin_id") != demo.operator_id)
        ),
        "Independent review required.",
    )
    check(
        form["status"] != "Approved"
        or c["budget"]
        + sum(x["budget"] for x in demo.promos if x != c and x["status"] == "Approved")
        <= demo.budget,
        "Program budget exceeded.",
    )
    check(
        form["status"] in ("Approved", "Paused", "Cancelled")
        and c["status"] != "Cancelled",
        "Check campaign status.",
    )
    demo.versions.append(dict(c))
    c["version"] += 1
    c["status"] = form["status"]
    demo.log("Campaign " + c["status"], c["id"])
    return "Campaign status updated."


def _simulate_rule(demo, form, reason):
    volume = integer(form, "volume", 1, 1000000000)
    rate = integer(form, "rate", 1, 10000)
    cost = volume * rate * integer(form, "use", 0, 100) // 1000000
    check(reason, "Document the forecast assumptions.")
    index = integer(form, "level", 0, 2)
    selected = demo.levels[index]
    threshold = (
        integer(form, "threshold", 0)
        if form.get("threshold")
        else selected["spend_threshold_rsd"]
    )
    birthday = (
        integer(form, "birthday", 1) if form.get("birthday") else selected["birthday"]
    )
    bounds = [level["spend_threshold_rsd"] for level in demo.levels]
    bounds[index] = threshold
    check(
        bounds[0] == 0 and bounds[0] < bounds[1] < bounds[2],
        "Tier 1 starts at zero. Each later threshold must be higher.",
    )
    extra = integer(form, "extra_cost")
    cost += extra
    proposal = dict(
        id=f"SIM-{len(demo.simulations) + 1}",
        author=demo.actor,
        admin_id=demo.operator_id,
        version=demo.rules["version"],
        rate=rate,
        level=index,
        threshold=threshold,
        birthday=birthday,
        extra=extra,
        shipping=(
            integer(form, "shipping", 1)
            if form.get("shipping")
            else demo.rules["shipping"]
        ),
        warranty_for_shipping=(
            form["warranty"] == "Include"
            if "warranty" in form
            else demo.rules["warranty_for_shipping"]
        ),
        assumptions=reason,
        remaining=demo.financials()["remaining"] - cost,
        status="Pending",
    )
    demo.rule_changes.insert(0, proposal)
    demo.simulations.insert(
        0,
        [
            demo.stamp,
            volume,
            rate,
            form["use"],
            cost,
            integer(form, "margin") - cost,
            proposal["remaining"],
            reason,
            proposal["id"],
        ],
    )
    demo.log("Financial simulation", demo.stamp, reason)
    return "Simulation recorded. Live rates remain unchanged."


def _apply_rule(demo, form, reason):
    proposal = next(p for p in demo.rule_changes if p["id"] == form["ref"])
    check(
        (
            proposal["author"] != demo.actor
            and (not demo.operator_id or proposal.get("admin_id") != demo.operator_id)
        )
        and proposal["status"] == "Pending"
        and proposal["version"] == demo.rules["version"]
        and reason,
        "Use a current finance simulation and independent approval.",
    )
    check(
        proposal["remaining"] >= 0
        and demo.financials()["remaining"]
        >= next(row[4] for row in demo.simulations if row[-1] == proposal["id"]),
        "Finance must review budget capacity first.",
    )
    demo.rate_history.append([demo.now(), demo.rules.copy(), deepcopy(demo.levels)])
    demo.rules.update(
        version="2.5." + str(len(demo.rate_history)),
        shipping=proposal["shipping"],
        warranty_for_shipping=proposal["warranty_for_shipping"],
    )
    demo.levels[proposal["level"]].update(
        rate_bps=proposal["rate"],
        spend_threshold_rsd=proposal["threshold"],
        birthday=proposal["birthday"],
    )
    proposal.update(
        status="Approved", approver=demo.actor, approved_at=demo.now(), decision=reason
    )
    for person in demo.members.values():
        if person["status"] == "Active":
            demo.refresh(person, "Program thresholds updated")
            demo.notify(
                person,
                "Program terms",
                demo.rules["version"],
                "Program terms updated · "
                + demo.rules["version"]
                + ". Previous awards and confirmed orders are protected.",
            )
    demo.log("Rule version approved", proposal["id"], reason)
    return "New rule version applies to future calculations."


def _adjust_stock(demo, form, context, reason):
    sku = form["sku"]
    store = form.get("store", "primary")
    n = integer(form, "amount", -10000, 10000)
    check(
        reason and n and demo.available(sku, store) + n >= 0,
        "Keep enough stock for all reservations.",
    )
    demo.inventory[store][sku] += n
    demo.stock_history.insert(
        0,
        dict(
            sku=sku,
            change=n,
            store=store,
            reason=reason,
            note=form.get("note", "")[:250],
            createdAt=demo.now(),
        ),
    )
    if form.get("origin") == "inventory":
        context["redirect"] = url_for("inventory_page", store=store)
    demo.log(
        "Stock adjustment", sku, demo.stores[store] + " · " + str(n) + " " + reason
    )
    return "Stock updated for both channels."
