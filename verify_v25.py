"""Reconcile a stable snapshot. No business changes are saved."""

from collections import Counter, defaultdict
from database import Repository, connect
from loyalty import wallet
from loyalty_service import ProgramStore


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


def verify(cursor):
    count = foreign_keys(cursor)
    cursor.execute("SELECT 1 FROM points_ledger WHERE member_id IS NULL LIMIT 1")
    if cursor.fetchone():
        raise ValueError("Unassigned point change.")
    cursor.execute(
        "SELECT 1 FROM point_grants WHERE source='Purchase' AND expires_on IS NOT NULL LIMIT 1"
    )
    if cursor.fetchone():
        raise ValueError("A purchase grant has an expiry date.")
    store = ProgramStore(Repository(cursor), None)
    domain = store.load()
    cursor.execute(
        "SELECT member_id, SUM(points_amount) AS net FROM points_ledger GROUP BY member_id"
    )
    ledger = {r["member_id"]: r["net"] for r in cursor.fetchall()}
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
    with connect() as db:
        try:
            with db.cursor() as cursor:
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
                cursor.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT")
                verify(cursor)
        finally:
            db.rollback()


if __name__ == "__main__":
    main()
