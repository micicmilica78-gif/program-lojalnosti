"""Supplementary approvals and reports backed by the shared V2.5 program."""

from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import uuid4

import pymysql
from flask import abort, flash, redirect, render_template, request, session, url_for
from course_data import connection, field, insert, number, one, rows
from course_service import complete, program, selected
from loyalty import check
from program_actions import (
    _apply_rule,
    _approve_promotion,
    _simulate_rule,
    correct_balance,
)

EVENTS = {
    "rules": "rule_change",
    "adjustments": "point_adjustment",
    "payments": "payment_incident",
    "reviews": "product_review",
}


def decimal_field(name, maximum, places):
    try:
        value = Decimal(field(name, 32))
    except InvalidOperation:
        raise ValueError("Enter a valid number.") from None
    check(
        value.is_finite()
        and 0 < value <= maximum
        and value.as_tuple().exponent >= -places,
        "Invalid " + name + ".",
    )
    return value


def campaign(d, tier):
    sku = request.form.get("sku", "").strip()
    check(
        not sku or (sku in d.goods and d.goods[sku]["eligible"]),
        "Select eligible merchandise.",
    )
    channel = {
        "All": "All",
        "Store": "Retail Store",
        "Online": "Online Store",
        "Mobile": "Mobile",
    }.get(field("channel"))
    start, end = date.fromisoformat(field("start")), date.fromisoformat(field("end"))
    check(channel and start <= end, "Check the channel and date range.")
    pct = decimal_field("percentage", 100, 2)
    promo = dict(
        id="C-" + str(len(d.promos) + 1),
        name=field("name"),
        sku=sku,
        tier=tier,
        category="",
        exclude="",
        start=start.isoformat(),
        end=end.isoformat(),
        channel=channel,
        payment="All",
        version=1,
        pct=int(pct),
        rate_bps=int(pct * 100),
        budget=int(decimal_field("budget", 1000000000, 0)),
        description="",
        threshold=0,
        priority=1,
        limit=1000000,
        compatible=False,
        held=0,
        spent=0,
        status="Draft",
        author=d.actor,
        admin_id=d.operator_id,
    )
    d.promos.append(promo)
    d.log("Campaign drafted", promo["id"], promo["name"])


def review(c, store, d, section):
    event = one(
        c,
        "SELECT * FROM event_details WHERE event_id=%s AND event_type=%s FOR UPDATE",
        (number("id"), EVENTS[section]),
    )
    check(
        event and event["status"] == "Pending" and event["admin_id"] != d.operator_id,
        "A different administrator must review a pending request.",
    )
    decision, reason = field("decision"), field("reason", 1000)
    check(decision in ("Approved", "Rejected"), "Choose a valid decision.")
    ref = event["source_ref"]
    approved = decision == "Approved"
    if section == "payments":
        order = selected(d.orders, "key", ref)
        check(order["reservation"] == "Checking", "Payment already resolved.")
        if approved:
            complete(d, order)
        else:
            d.cancel(order, reason="Failed")
    elif section == "reviews":
        entry = selected(d.reviews, "id", ref)
        check(entry["status"] == "In review", "Review already handled.")
        d.moderate(entry, decision, reason)
    elif section == "rules":
        proposal = selected(d.rule_changes, "id", ref)
        check(proposal["status"] == "Pending", "Rule already reviewed.")
        if approved:
            _apply_rule(d, dict(ref=ref), reason)
        else:
            proposal.update(status="Rejected", approver=d.actor, decision=reason)
    elif approved:
        correct_balance(
            d,
            store.by_id[event["member_id"]],
            dict(id=ref, amount=event["requested_points"], reason=event["reason"]),
        )
    c.execute(
        """UPDATE workflow_events SET status=%s,reviewed_by=%s,reviewed_at=%s,decision_reason=%s
                 WHERE event_id=%s""",
        (decision, d.operator_id, d.now()[:19], reason, event["event_id"]),
    )
    d.log("Request " + decision, ref, reason)


def submit(c, store, d, section):
    action = field("action")
    base = dict(occurred_at=d.now()[:19], admin_id=d.operator_id, status="Pending")
    if action == "review" and section in EVENTS:
        review(c, store, d, section)
    elif action == "campaign_decision" and section == "campaigns":
        ref, decision = field("id"), field("decision")
        check(
            selected(d.promos, "id", ref)["status"] == "Draft"
            and decision in ("Approved", "Rejected"),
            "Invalid campaign decision.",
        )
        _approve_promotion(
            d,
            dict(ref=ref, status="Approved" if decision == "Approved" else "Cancelled"),
        )
    elif (section, action) in (("campaigns", "campaign"), ("rules", "simulate")):
        tid = number("tier")
        check(tid in store.tier_index, "Select a valid tier.")
        if section == "campaigns":
            return campaign(d, store.tier_index[tid])
        rate, reason = decimal_field("rate", 1, 4), field("reason", 1000)
        # Apply the model's rounding once per eligible basket.
        sample = one(
            c,
            """SELECT COALESCE(SUM(n),0) AS n,COALESCE(SUM(amount),0) AS volume,
                COALESCE(SUM(FLOOR(amount*%s)),0) AS points FROM (
                SELECT i.transaction_id, COUNT(*) AS n, SUM(i.eligible) AS amount
                FROM item_amounts i JOIN transactions t USING(transaction_id) JOIN members m USING(member_id)
                WHERE m.membership_tier_id=%s AND i.unit_state='Delivered' AND i.eligible>0
                AND i.delivered_at >= DATE_SUB(%s,INTERVAL 90 DAY)
                GROUP BY i.transaction_id) AS baskets""",
            (rate, tid, d.stamp),
        )
        _simulate_rule(
            d,
            dict(
                rate=int(rate * 10000),
                volume=max(1, int(sample["volume"])),
                level=store.tier_index[tid],
                threshold=field("threshold"),
                birthday=field("birthday"),
                use="100",
            ),
            reason,
        )
        proposal = d.rule_changes[0]
        from offers_store import save_versions

        save_versions(store.ref, d, lambda *keys: "rule_changes" in keys)
        insert(
            c,
            "workflow_events",
            dict(
                base,
                event_type="rule_change",
                proposal_code=proposal["id"],
                reason=reason,
                sample_count=sample["n"],
                estimated_points=sample["points"],
            ),
        )
    elif (section, action) in (("adjustments", "adjustment"), ("messages", "message")):
        mid = number("member")
        account = store.by_id.get(mid)
        check(account and account["status"] == "Active", "Select an active member.")
        ref = "REQ-" + uuid4().hex
        if section == "messages":
            d.notify(account, "Account", ref, field("body", 2000), "Inbox")
            d.log("Message recorded", ref)
        else:
            points = int(field("points", 10))
            check(0 < abs(points) <= 1000000, "Enter a valid whole point amount.")
            insert(
                c,
                "workflow_events",
                dict(
                    base,
                    event_type="point_adjustment",
                    external_reference=ref,
                    member_id=mid,
                    requested_points=points,
                    reason=field("reason", 1000),
                ),
            )
    else:
        raise ValueError("Unknown action.")


def overview(c, d, section):
    if section == "campaigns":
        return [
            dict(
                offer_id=p["id"],
                name=p["name"],
                sku=p["sku"],
                tier=d.levels[p["tier"]]["name"],
                channel=p["channel"],
                discount_percentage=p.get("rate_bps", p["pct"] * 100) / 100,
                valid_from=p["start"],
                valid_to=p["end"],
                budget_limit=p["budget"],
                spent=p["spent"],
                approval_status={"Draft": "Pending", "Cancelled": "Rejected"}.get(
                    p["status"], p["status"]
                ),
                created_by=p.get("admin_id"),
            )
            for p in reversed(d.promos)
        ], None
    if section == "messages":
        return [
            dict(
                message_ref=m["message_id"],
                member=m["member"],
                body=m["text"],
                status=m["status"],
                created_at=m["date"],
            )
            for m in d.messages[:100]
        ], None
    if section == "reports":
        return rows(
            c,
            "SELECT event_type,COUNT(*) AS total FROM workflow_events GROUP BY event_type ORDER BY total DESC",
        ), {
            "Sales by channel": rows(
                c,
                """SELECT s.channel_name,COUNT(*) AS purchases,COALESCE(SUM(t.amount),0) AS amount
                  FROM transactions t JOIN sales_channels s USING(sales_channel_id)
                  WHERE t.transaction_status='Completed' GROUP BY s.sales_channel_id,s.channel_name""",
            ),
            "Points movements": rows(
                c,
                "SELECT change_type,COUNT(*) AS entries,SUM(points_amount) AS points FROM points_ledger GROUP BY change_type",
            ),
            "Campaign spending": [
                dict(name=x["name"], budget_limit=x["budget"], spent=x["spent"])
                for x in d.promos
            ],
            "Refunds": rows(
                c,
                "SELECT COUNT(*) AS refunds,COALESCE(SUM(refund_amount),0) AS amount FROM refunds",
            ),
        }
    kinds = (
        ("payment_incident", "payment_declined")
        if section == "payments"
        else (EVENTS[section],)
    )
    records = rows(
        c,
        """SELECT event_id,admin_id,related_member AS member_id,related_transaction AS transaction_id,
        transaction_item_id,membership_tier_id,status,requested_points,proposed_rate,proposed_threshold,
        proposed_birthday,sample_count,estimated_points,estimated_cost,reason,reviewed_by,decision_reason,source_ref
        FROM event_details WHERE event_type IN %s ORDER BY event_id DESC""",
        (kinds,),
    )
    details = {
        x["id"]: x for x in (d.reviews if section == "reviews" else d.rule_changes)
    }
    if section in ("reviews", "rules"):
        for r in records:
            entry = details.get(r["source_ref"])
            if entry:
                if section == "reviews":
                    r.update(review_rating=entry["rating"], review_text=entry["text"])
                if entry["status"] not in ("Pending", "In review"):
                    r["status"] = entry["status"]
    return records, None


def install(app, roles):
    @app.route("/advanced/<section>", methods=["GET", "POST"])
    @roles("admin")
    def advanced(section):
        if section not in {*EVENTS, "campaigns", "messages", "reports"}:
            abort(404)
        error = None
        if request.method == "POST":
            try:
                with connection() as c, program(c) as (store, d):
                    submit(c, store, d, section)
                flash("Saved successfully.")
                return redirect(url_for("advanced", section=section))
            except (ValueError, pymysql.IntegrityError) as exc:
                error = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "A database relation is invalid."
                )
        with connection() as c, program(c, save=False) as (_, d):
            tiers = rows(
                c,
                "SELECT membership_tier_id,tier_name FROM membership_tiers ORDER BY membership_tier_id",
            )
            members = rows(
                c,
                "SELECT member_id,member_first_name,member_last_name FROM members ORDER BY member_id",
            )
            records, report = overview(c, d, section)
        return render_template(
            "course/advanced.html",
            section=section,
            records=records,
            tiers=tiers,
            members=members,
            error=error,
            report=report,
        )

    @app.route("/member/activity", methods=["GET", "POST"])
    @roles("member")
    def member_activity():
        mid = session["identity"]
        error = None
        if request.method == "POST":
            try:
                with connection() as c, program(c) as (store, d):
                    iid = number("item")
                    row = one(
                        c,
                        """SELECT i.unit_ref,t.order_ref FROM transaction_items i
                             JOIN transactions t USING(transaction_id) WHERE i.transaction_item_id=%s AND t.member_id=%s""",
                        (iid, mid),
                    )
                    check(row, "Choose an item from your purchases.")
                    order = selected(d.orders, "id", row["order_ref"])
                    unit = selected(order["units"], "id", row["unit_ref"])
                    check(
                        not any(r["unit"] == unit["id"] for r in d.reviews),
                        "This item already has a review.",
                    )
                    d.review(
                        store.by_id[mid],
                        unit,
                        field("body", 2000),
                        number("rating"),
                        False,
                        False,
                    )
                    from operations_store import save_reviews

                    save_reviews(c, [d.reviews[0]])
                    insert(
                        c,
                        "workflow_events",
                        dict(
                            event_type="product_review",
                            review_code=d.reviews[0]["id"],
                            occurred_at=d.now()[:19],
                            status="Pending",
                        ),
                    )
                flash("Review submitted.")
                return redirect(url_for("member_activity"))
            except (ValueError, pymysql.IntegrityError) as exc:
                error = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "This item already has a review."
                )
        with connection() as c, program(c, save=False) as (store, d):
            ref = store.by_id[mid]["id"]
            messages = [
                dict(body=m["text"], kind=m["kind"], created_at=m["date"])
                for m in d.messages
                if m["member"] == ref
            ]
            items = rows(
                c,
                """SELECT i.transaction_item_id,p.product_name FROM transaction_items i
                  JOIN transactions t USING(transaction_id) JOIN product_variants v USING(variant_id)
                  JOIN products p USING(product_id)
                  WHERE t.member_id=%s AND i.unit_state='Delivered' AND i.unit_ref IS NOT NULL
                  AND i.reward_revision IS NULL AND NOT EXISTS (SELECT 1 FROM reviews r WHERE r.unit_ref=i.unit_ref)
                  ORDER BY i.transaction_item_id DESC""",
                (mid,),
            )
            reviews = [
                dict(
                    review_rating=r["rating"], review_text=r["text"], status=r["status"]
                )
                for r in d.reviews
                if r["member"] == ref
            ]
        return render_template(
            "course/member_activity.html",
            messages=messages,
            items=items,
            reviews=reviews,
            error=error,
        )
