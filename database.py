"""MariaDB access for the loyalty model. Connections are scoped to transactions."""

import os
from contextlib import contextmanager
from pathlib import Path

import pymysql
import normalized_catalog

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
    return pymysql.connect(
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS if multi else 0,
        unix_socket=os.getenv("LOYALTY_DB_SOCKET"),
        host=os.getenv("LOYALTY_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("LOYALTY_DB_PORT", "3306")),
        user=os.getenv("LOYALTY_DB_USER", "root"),
        password=os.getenv("LOYALTY_DB_PASSWORD", ""),
        database=name or database_name(),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        connect_timeout=5,
        init_command="SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED",
    )


@contextmanager
def transaction():
    connection = connect()
    try:
        with connection.cursor() as cursor:
            yield Repository(cursor)
        connection.commit()
    except Exception:
        try:
            connection.rollback()
        except pymysql.MySQLError:
            pass
        raise
    finally:
        connection.close()


class Repository:
    def __init__(self, cursor):
        self.cursor = cursor

    @staticmethod
    def catalog_projection(table):
        return normalized_catalog.PROJECTIONS.get(table)

    @staticmethod
    def _table(table):
        key, fields = TABLES[table]
        return key, set(fields.split())

    def list(self, table, filters=None):
        key, fields = self._table(table)
        filters = filters or {}
        if not set(filters) <= fields | {key}:
            raise ValueError("Unknown filter")
        clauses = [f"`{field}` <=> %s" for field in filters]
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        projection = self.catalog_projection(table)
        if projection:
            self.cursor.execute(
                f"SELECT * FROM ({projection}) AS catalog{where} ORDER BY `{key}`",
                tuple(filters.values()),
            )
            return self.cursor.fetchall()
        self.cursor.execute(
            f"SELECT * FROM `{table.lower()}`{where} ORDER BY `{key}`",
            tuple(filters.values()),
        )
        return self.cursor.fetchall()

    def get(self, table, key_value, *, for_update=False):
        key, _ = self._table(table)
        suffix = " FOR UPDATE" if for_update else ""
        projection = self.catalog_projection(table)
        if projection:
            self.cursor.execute(
                f"SELECT * FROM ({projection}) AS catalog WHERE `{key}`=%s{suffix}",
                (key_value,),
            )
            return self.cursor.fetchone()
        self.cursor.execute(
            f"SELECT * FROM `{table.lower()}` WHERE `{key}` = %s{suffix}", (key_value,)
        )
        return self.cursor.fetchone()

    def insert(self, table, values):
        key, fields = self._table(table)
        if not values or not set(values) <= fields | (
            {key} if table == "Membership_Cards" else set()
        ):
            raise ValueError("Invalid insert fields")
        if self.catalog_projection(table) and table != "Order_Units":
            return normalized_catalog.write(self.cursor, table, values)
        columns = ", ".join(f"`{field}`" for field in values)
        placeholders = ", ".join(["%s"] * len(values))
        self.cursor.execute(
            f"INSERT INTO `{table.lower()}` ({columns}) VALUES ({placeholders})",
            tuple(values.values()),
        )
        return values[key] if table == "Membership_Cards" else self.cursor.lastrowid

    def update(self, table, key_value, values):
        key, fields = self._table(table)
        if not values or not set(values) <= fields:
            raise ValueError("Invalid update fields")
        if self.catalog_projection(table) and table != "Order_Units":
            return normalized_catalog.write(self.cursor, table, values, key_value)
        assignments = ", ".join(f"`{field}` = %s" for field in values)
        self.cursor.execute(
            f"UPDATE `{table.lower()}` SET {assignments} WHERE `{key}` = %s",
            (*values.values(), key_value),
        )
        return self.cursor.rowcount

    def points_balance(self, member_id):
        self.cursor.execute(
            "SELECT COALESCE(SUM(points_amount), 0) AS balance FROM points_ledger WHERE member_id = %s",
            (member_id,),
        )
        return self.cursor.fetchone()["balance"]


def schema_path():
    return Path(__file__).with_name("database") / "schema.sql"
