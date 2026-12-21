"""Supplementary workflows use the same domain and database transaction as the main app."""

from contextlib import contextmanager
from uuid import uuid4

from flask import request, session
from sqlalchemy import select, update

from course_data import field, insert, number
from database import Repository
from loyalty import check, member
from loyalty_service import ProgramStore
from models import (
    Member,
    SalesChannel,
    Transaction,
    TransactionItem,
    UserAccount,
    WorkflowEvent,
)
from orm import one


@contextmanager
def program(c, *, save=True):
    admin = session["identity"] if session["role"] == "admin" else None
    store = ProgramStore(Repository(c), admin)
    domain = store.load()
    domain.actor = session["username"]
    yield store, domain
    if save:
        store.save(domain)


def selected(items, key, value):
    result = next((item for item in items if item[key] == value), None)
    check(result is not None, "The selected record is unavailable.")
    return result


def register(c, username, email, password_hash):
    with program(c) as (store, domain):
        check(
            number("tier") == store.tiers[0]["membership_tier_id"],
            "New accounts start at the first tier.",
        )
        mid = "LM-" + uuid4().hex
        first, last = field("first_name", 100), field("last_name", 100)
        m = member(mid, first + " " + last, domain.stamp)
        m.update(
            email=email,
            phone=request.form.get("phone", "").strip()[:40],
            channel="Retail Store",
            tier=0,
            expected=0,
            level=domain.levels[0]["name"],
        )
        check(
            "@" in email
            and all(
                x["email"].casefold() != email.casefold()
                and (not m["phone"] or x["phone"] != m["phone"])
                for x in domain.members.values()
            ),
            "Check the email and phone number.",
        )
        domain.members[mid] = m
        domain.log("Member registered", mid)
    pk = store.ids[mid]
    c.execute(
        update(Member)
        .where(Member.member_id == pk)
        .values(
            member_first_name=first,
            member_last_name=last,
            member_address=request.form.get("address", "")[:255],
        )
    )
    insert(
        c,
        UserAccount,
        dict(
            member_id=pk,
            admin_id=session["identity"],
            username=username,
            password_hash=password_hash,
            created_date=domain.stamp,
        ),
    )


def inventory_channel(c, cid):
    row = one(
        c,
        select(SalesChannel.sales_channel_id).where(
            SalesChannel.sales_channel_id == cid, SalesChannel.channel_type == "Store"
        ),
    )
    check(row, "Select a stocking location.")
    return cid


def reserve(domain, account, store, location, items, reward=""):
    key = "COURSE-" + uuid4().hex
    cashier = next((k for k, v in domain.cashiers.items() if v == store), None)
    check(cashier is not None, "Select an available store.")
    token = ""
    if location == "Retail Store":
        # The classroom checkout simulates the selected member presenting a QR.
        token = domain.issue_card(account)["token"]
        domain.scan(token, key, cashier)
    params = dict(
        mid=account["id"],
        items=items,
        store=store,
        location=location,
        reward=reward,
        delivery="Pickup",
        method="Card",
    )
    return domain.reserve(
        key, params, accepted=bool(reward), scan=token, cashier=cashier, item_limit=100
    )


def complete(domain, order):
    domain.pay(order)
    for unit in order["units"]:
        domain.deliver(order, unit["id"])


def purchase(c):
    outcome = field("payment_result")
    check(
        outcome in ("Successful", "Uncertain", "Declined"), "Unknown payment outcome."
    )
    with program(c) as (store, domain):
        account = store.by_id.get(number("member"))
        check(account and account["status"] == "Active", "Select an active member.")
        pid, cid, qty = number("product"), number("channel"), number("quantity")
        product = selected(store.products.values(), "product_id", pid)
        check(product["sku"] in domain.goods, "Select an active product.")
        channel = selected(store.channels.values(), "sales_channel_id", cid)
        branch = next((k for k, v in store.branch.items() if v == cid), "primary")
        location = {
            "Store": "Retail Store",
            "Online": "Online Store",
            "Mobile": "Mobile",
        }[channel["channel_type"]]
        check(qty <= 100, "Maximum quantity is 100.")
        order = reserve(domain, account, branch, location, [product["sku"]] * qty)
        campaign = request.form.get("campaign", "")
        if campaign:
            check(
                any(u["promo"] == campaign for u in order["units"]),
                "The selected campaign is not the best eligible offer for this purchase.",
            )
        if outcome == "Successful":
            complete(domain, order)
        elif outcome == "Declined":
            domain.cancel(order, reason="Declined")
        else:
            order.update(reservation="Checking", unknown=domain.clock(), deadline=0)
            domain.log("Payment check requested", order["id"])
    if outcome != "Successful":
        insert(
            c,
            WorkflowEvent,
            dict(
                event_type=(
                    "payment_incident" if outcome == "Uncertain" else "payment_declined"
                ),
                occurred_at=domain.now()[:19],
                admin_id=session["identity"],
                transaction_id=store.orders[order["id"]]["transaction_id"],
                status="Pending" if outcome == "Uncertain" else "Declined",
            ),
        )


def refund(c):
    row = one(
        c,
        select(TransactionItem.unit_ref, Transaction.order_ref)
        .join(TransactionItem.transaction)
        .where(TransactionItem.transaction_item_id == number("item")),
    )
    check(row, "Unknown item.")
    with program(c) as (_, domain):
        order = selected(domain.orders, "id", row["order_ref"])
        domain.refund(
            order,
            selected(order["units"], "id", row["unit_ref"]),
            field("reason", 1000),
        )


def redeem(c, reward_id):
    with program(c) as (store, domain):
        account = store.by_id[session["identity"]]
        reward = selected(store.rewards.values(), "reward_id", reward_id)
        order = reserve(domain, account, "primary", "Retail Store", [], reward["sku"])
        complete(domain, order)
