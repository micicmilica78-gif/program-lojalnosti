"""Shared ORM session and supplementary form helpers."""

from contextlib import contextmanager

from flask import request
from sqlalchemy import select

from database import transaction
from models import ProgramSettings
from orm import add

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
        yield db.session


def insert(c, model, values):
    if model.__tablename__ not in TABLES:
        raise ValueError("Unknown table.")
    obj = add(c, model, **values)
    return getattr(obj, model.__mapper__.primary_key[0].key)


def lock_program(c):
    if not c.scalar(
        select(ProgramSettings.id).where(ProgramSettings.id == 1).with_for_update()
    ):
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
