"""Shared database connection and supplementary form helpers."""

from contextlib import contextmanager
from flask import request
from database import transaction

TABLES = (
    "administrators",
    "brands",
    "product_categories",
    "products",
    "product_variants",
    "sales_channels",
    "product_inventory",
    "membership_tiers",
    "calculation_rules",
    "members",
    "membership_history",
    "transactions",
    "transaction_items",
    "refunds",
    "points_ledger",
    "point_grants",
    "point_allocations",
    "rewards",
    "discounts",
    "redeemed_rewards",
    "redeemed_discounts",
    "membership_cards",
    "user_accounts",
    "staff",
    "staff_shifts",
    "staff_tasks",
    "workflow_events",
    "activity_log",
    "messages",
    "program_settings",
)


@contextmanager
def connection():
    with transaction() as db:
        yield db.cursor


def rows(c, sql, args=()):
    c.execute(sql, args)
    return c.fetchall()


def one(c, sql, args=()):
    c.execute(sql, args)
    return c.fetchone()


def insert(c, table, values):
    if table not in TABLES:
        raise ValueError("Unknown table.")
    keys = tuple(values)
    c.execute(
        f"INSERT INTO `{table}` ({','.join('`'+k+'`' for k in keys)}) "
        f"VALUES ({','.join(['%s'] * len(keys))})",
        tuple(values.values()),
    )
    return c.lastrowid


def lock_program(c):
    if not one(c, "SELECT id FROM program_settings WHERE id=1 FOR UPDATE"):
        raise ValueError("Program settings are missing.")


def field(name, limit=150):
    value = request.form.get(name, "").strip()
    if not value or len(value) > limit:
        raise ValueError("Enter a valid " + name.replace("_", " ") + ".")
    return value


def number(name):
    try:
        value = int(request.form.get(name, ""))
    except ValueError:
        raise ValueError("Enter a valid " + name.replace("_", " ") + ".") from None
    if value < 1 or value > 1000000:
        raise ValueError("Number is outside the allowed range.")
    return value
