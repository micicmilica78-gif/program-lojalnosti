"""SQLAlchemy ORM repository for the loyalty model. One session per transaction."""

import os
from contextlib import contextmanager
from functools import cached_property
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.orm import Session

import models as m
import normalized_catalog
from orm import add, one, projection, rows
from sql_access import Query, engine_for

# Identifiers are selected only from this allowlist.
TABLES = {
    "Products": (
        "product_id",
        "sku name brand category price online_price eligible status",
    ),
    "Product_Categories": ("category_id", "name description icon status"),
    "Stock": ("stock_id", "sales_channel_id sku quantity"),
    "Order_Units": (
        "unit_id",
        "transaction_id unit_ref sku unit_state paid eligible delivered_at",
    ),
    "Administrators": (
        "admin_id",
        "admin_first_name admin_last_name admin_email username password_hash",
    ),
    "Membership_Tiers": (
        "membership_tier_id",
        "tier_name minimum_spend birthday_bonus",
    ),
    "Sales_Channels": (
        "sales_channel_id",
        "channel_name channel_type sales_channel_address",
    ),
    "Members": (
        "member_id",
        "admin_id membership_tier_id member_first_name member_last_name date_of_birth member_email member_phone member_address join_date member_status",
    ),
    "Membership_Cards": ("card_number", "member_id issue_date expiration_date"),
    "User_Accounts": (
        "account_id",
        "member_id admin_id username password_hash created_date last_login_date",
    ),
    "Calculation_Rules": ("rule_id", "membership_tier_id points_per_unit"),
    "Discounts": (
        "discount_id",
        "membership_tier_id discount_name discount_percentage points_required available_from available_to",
    ),
    "Rewards": (
        "reward_id",
        "membership_tier_id reward_name points_required valid_from valid_to",
    ),
    "Transactions": (
        "transaction_id",
        "member_id sales_channel_id transaction_date amount transaction_status",
    ),
    "Points_Ledger": (
        "change_id",
        "member_id transaction_id rule_id change_type points_amount change_date",
    ),
    "Redeemed_Rewards": (
        "redemption_id",
        "member_id reward_id sales_channel_id redemption_date",
    ),
    "Redeemed_Discounts": ("redemption_id", "discount_id transaction_id"),
    "Refunds": ("refund_id", "transaction_id refund_date refund_amount"),
    "Reports": (
        "report_id",
        "admin_id report_type period_from period_to report_created_date",
    ),
}


DATABASE_NAME = "loyalty_v25_r6"


def database_name():
    return os.getenv("LOYALTY_DB_NAME", DATABASE_NAME)


def connect(name=None, *, multi=False):
    return engine_for(name or database_name(), multi=multi).connect()


@contextmanager
def transaction():
    with Session(engine_for(database_name())) as session, session.begin():
        yield Repository(session)


class Repository:
    def __init__(self, session: Session):
        self.session = session

    @cached_property
    def cursor(self):
        """Administrative SQL checks share the session's transaction."""
        return Query(self.session.connection())

    @staticmethod
    def _table(table):
        key, fields = TABLES[table]
        return key, set(fields.split())

    def _select(self, table, filters):
        key, fields = self._table(table)
        if not set(filters) <= fields | {key}:
            raise ValueError("Unknown filter")
        if table in normalized_catalog.PROJECTIONS:
            source = normalized_catalog.PROJECTIONS[table].subquery()
            stmt = sa.select(source)
            columns = source.c
        else:
            model = m.MODELS[table.lower()]
            stmt = projection(model)
            columns = {field: getattr(model, field) for field in fields | {key}}
        for field, value in filters.items():
            stmt = stmt.where(columns[field].is_not_distinct_from(value))
        return stmt.order_by(columns[key])

    def list(self, table, filters=None):
        return rows(self.session, self._select(table, filters or {}))

    def get(self, table, key_value, *, for_update=False):
        key, _ = self._table(table)
        stmt = self._select(table, {key: key_value})
        return one(self.session, stmt.with_for_update() if for_update else stmt)

    def insert(self, table, values):
        key, fields = self._table(table)
        if not values or not set(values) <= fields | (
            {key} if table == "Membership_Cards" else set()
        ):
            raise ValueError("Invalid insert fields")
        if table in normalized_catalog.PROJECTIONS:
            return normalized_catalog.write(self.session, table, values)
        obj = add(self.session, m.TABLE_MODELS[table.lower()], **values)
        return getattr(obj, key)

    def update(self, table, key_value, values):
        key, fields = self._table(table)
        if not values or not set(values) <= fields:
            raise ValueError("Invalid update fields")
        if table in normalized_catalog.PROJECTIONS:
            return normalized_catalog.write(self.session, table, values, key_value)
        model = m.TABLE_MODELS[table.lower()]
        stmt = sa.update(model).where(getattr(model, key) == key_value).values(values)
        return self.session.execute(stmt).rowcount

    def points_balance(self, member_id):
        ledger = m.PointsLedger
        return self.session.scalar(
            sa.select(sa.func.coalesce(sa.func.sum(ledger.points_amount), 0)).where(
                ledger.member_id == member_id
            )
        )


def schema_path():
    return Path(__file__).with_name("database") / "schema.sql"
