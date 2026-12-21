"""Reconcile a stable snapshot. No business changes are saved."""

from collections import Counter, defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import Repository, connect
from loyalty import wallet
from loyalty_service import ProgramStore
from models import PointGrant, PointsLedger


def foreign_keys(cursor):
    cursor.execute("""SELECT TABLE_NAME AS child, REFERENCED_TABLE_NAME AS parent,
                  CONSTRAINT_NAME AS fk, COLUMN_NAME AS col, REFERENCED_COLUMN_NAME AS ref
           FROM information_schema.KEY_COLUMN_USAGE
           WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_SCHEMA=DATABASE()
           ORDER BY TABLE_NAME, CONSTRAINT_NAME, ORDINAL_POSITION""")
    links = defaultdict(list)
    for row in cursor.fetchall():
        links[row["child"], row["parent"], row["fk"]].append((row["col"], row["ref"]))
    if not links:
        raise ValueError("No foreign keys found.")
    for (child, parent, fk), columns in links.items():
        join = " AND ".join(f"c.`{col}`=p.`{ref}`" for col, ref in columns)
        present = " AND ".join(f"c.`{col}` IS NOT NULL" for col, _ in columns)
        cursor.execute(
            f"SELECT 1 FROM `{child}` c LEFT JOIN `{parent}` p ON {join} "
            f"WHERE {present} AND p.`{columns[0][1]}` IS NULL LIMIT 1"
        )
        if cursor.fetchone():
            raise ValueError(f"Broken relationship: {child}.{fk}")
    return len(links)


def verify(db):
    # Audit the server's actual constraints independently of the ORM definitions.
    count = foreign_keys(db.cursor)
    session = db.session
    if (
        session.scalar(
            select(PointsLedger.change_id)
            .where(PointsLedger.member_id.is_(None))
            .limit(1)
        )
        is not None
    ):
        raise ValueError("Unassigned point change.")
    if (
        session.scalar(
            select(PointGrant.grant_code)
            .where(PointGrant.source == "Purchase", PointGrant.expires_on.is_not(None))
            .limit(1)
        )
        is not None
    ):
        raise ValueError("A purchase grant has an expiry date.")
    store = ProgramStore(db, None)
    domain = store.load()
    ledger = dict(
        session.execute(
            select(
                PointsLedger.member_id, func.sum(PointsLedger.points_amount)
            ).group_by(PointsLedger.member_id)
        ).all()
    )
    # Account for time-based events from today's unsaved business-day check.
    for change in domain.events[: len(domain.events) - store.event_count]:
        mid = store.ids[change["member_id"]]
        ledger[mid] = ledger.get(mid, 0) + change["points_change"]
    differences = sum(
        wallet(m)["net"] != ledger.get(mid, 0) for mid, m in store.by_id.items()
    )
    issues = Counter(reason for _, reason in domain.reconcile())
    print(
        f"{count} foreign keys checked. {len(store.by_id)} members, {len(domain.events)} changes, {sum(ledger.values())} net points."
    )
    if differences or issues:
        raise ValueError(
            f"{differences} balance differences. Business exceptions: {dict(issues)}"
        )


def main():
    with connect() as conn, Session(conn) as session:
        db = Repository(session)
        db.cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        db.cursor.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT")
        verify(db)
        # Closing the session rolls the verification snapshot back.


if __name__ == "__main__":
    main()
