"""Supplementary approvals and reports backed by the shared V2.5 program."""

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from flask import abort, flash, redirect, render_template, request, session, url_for
from sqlalchemy import exc as sa_exc
from sqlalchemy import exists, func, select, update

from course_data import connection, field, insert, number
from course_service import complete, program, selected
from loyalty import check
from models import (
    EventDetails,
    ItemAmounts,
    Member,
    MembershipTier,
    PointsLedger,
    Product,
    ProductVariant,
    Refund,
    Review,
    SalesChannel,
    Transaction,
    TransactionItem,
    WorkflowEvent,
)
from orm import one, projection, rows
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
        projection(EventDetails)
        .where(
            EventDetails.event_id == number("id"),
            EventDetails.event_type == EVENTS[section],
        )
        .with_for_update(),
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
        update(WorkflowEvent)
        .where(WorkflowEvent.event_id == event["event_id"])
        .values(
            status=decision,
            reviewed_by=d.operator_id,
            reviewed_at=d.now()[:19],
            decision_reason=reason,
        )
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
        cutoff = date.fromisoformat(d.stamp) - timedelta(days=90)
        baskets = (
            select(
                ItemAmounts.transaction_id,
                func.count().label("n"),
                func.sum(ItemAmounts.eligible).label("amount"),
            )
            .select_from(ItemAmounts)
            .join(Transaction, Transaction.transaction_id == ItemAmounts.transaction_id)
            .join(Transaction.member)
            .where(
                Member.membership_tier_id == tid,
                ItemAmounts.unit_state == "Delivered",
                ItemAmounts.eligible > 0,
                ItemAmounts.delivered_at >= cutoff,
            )
            .group_by(ItemAmounts.transaction_id)
            .subquery()
        )
        sample = one(
            c,
            select(
                func.coalesce(func.sum(baskets.c.n), 0).label("n"),
                func.coalesce(func.sum(baskets.c.amount), 0).label("volume"),
                func.coalesce(func.sum(func.floor(baskets.c.amount * rate)), 0).label(
                    "points"
                ),
            ),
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
            WorkflowEvent,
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
                WorkflowEvent,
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
            select(WorkflowEvent.event_type, func.count().label("total"))
            .group_by(WorkflowEvent.event_type)
            .order_by(func.count().desc()),
        ), {
            "Sales by channel": rows(
                c,
                select(
                    SalesChannel.channel_name,
                    func.count().label("purchases"),
                    func.coalesce(func.sum(Transaction.amount), 0).label("amount"),
                )
                .join(Transaction.sales_channel)
                .where(Transaction.transaction_status == "Completed")
                .group_by(SalesChannel.sales_channel_id, SalesChannel.channel_name),
            ),
            "Points movements": rows(
                c,
                select(
                    PointsLedger.change_type,
                    func.count().label("entries"),
                    func.sum(PointsLedger.points_amount).label("points"),
                ).group_by(PointsLedger.change_type),
            ),
            "Campaign spending": [
                dict(name=x["name"], budget_limit=x["budget"], spent=x["spent"])
                for x in d.promos
            ],
            "Refunds": rows(
                c,
                select(
                    func.count().label("refunds"),
                    func.coalesce(func.sum(Refund.refund_amount), 0).label("amount"),
                ),
            ),
        }
    kinds = (
        ("payment_incident", "payment_declined")
        if section == "payments"
        else (EVENTS[section],)
    )
    e = EventDetails
    records = rows(
        c,
        select(
            e.event_id,
            e.admin_id,
            e.related_member.label("member_id"),
            e.related_transaction.label("transaction_id"),
            e.transaction_item_id,
            e.membership_tier_id,
            e.status,
            e.requested_points,
            e.proposed_rate,
            e.proposed_threshold,
            e.proposed_birthday,
            e.sample_count,
            e.estimated_points,
            e.estimated_cost,
            e.reason,
            e.reviewed_by,
            e.decision_reason,
            e.source_ref,
        )
        .where(e.event_type.in_(kinds))
        .order_by(e.event_id.desc()),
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
            except (ValueError, sa_exc.IntegrityError) as exc:
                error = (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "A database relation is invalid."
                )
        with connection() as c, program(c, save=False) as (_, d):
            tiers = rows(
                c,
                select(
                    MembershipTier.membership_tier_id, MembershipTier.tier_name
                ).order_by(MembershipTier.membership_tier_id),
            )
            members = rows(
                c,
                select(
                    Member.member_id, Member.member_first_name, Member.member_last_name
                ).order_by(Member.member_id),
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
                        select(TransactionItem.unit_ref, Transaction.order_ref)
                        .join(TransactionItem.transaction)
                        .where(
                            TransactionItem.transaction_item_id == iid,
                            Transaction.member_id == mid,
                        ),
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
                        WorkflowEvent,
                        dict(
                            event_type="product_review",
                            review_code=d.reviews[0]["id"],
                            occurred_at=d.now()[:19],
                            status="Pending",
                        ),
                    )
                flash("Review submitted.")
                return redirect(url_for("member_activity"))
            except (ValueError, sa_exc.IntegrityError) as exc:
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
                select(TransactionItem.transaction_item_id, Product.product_name)
                .join(TransactionItem.transaction)
                .join(TransactionItem.variant)
                .join(ProductVariant.product)
                .where(
                    Transaction.member_id == mid,
                    TransactionItem.unit_state == "Delivered",
                    TransactionItem.unit_ref.is_not(None),
                    TransactionItem.reward_revision.is_(None),
                    ~exists().where(Review.unit_ref == TransactionItem.unit_ref),
                )
                .order_by(TransactionItem.transaction_item_id.desc()),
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
