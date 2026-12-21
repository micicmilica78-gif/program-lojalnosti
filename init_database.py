"""Create or upgrade the selected schema. No sample data is loaded."""

import re
from database import transaction, schema_path, database_name, connect
from schema_upgrade import TARGET_VERSION, UPGRADABLE, upgrade
from loyalty import LEVELS


def initialize():
    name = database_name()
    if not re.fullmatch(r"[a-zA-Z0-9_]{1,64}", name):
        raise ValueError("Invalid database name")
    conn = connect("information_schema", multi=True)
    try:
        with conn.cursor() as c:
            c.execute(
                "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s "
                "AND TABLE_NAME IN ('program_records','loyalty_schema_version')",
                (name,),
            )
            tables = {row["TABLE_NAME"] for row in c.fetchall()}
            if "loyalty_schema_version" in tables:
                c.execute(
                    f"SELECT MAX(version_no) AS v FROM `{name}`.loyalty_schema_version"
                )
                version = c.fetchone()["v"]
                if version in UPGRADABLE:
                    upgrade(c, name)
                elif version != TARGET_VERSION:
                    raise RuntimeError(
                        "Use a fresh database. Existing schema left unchanged."
                    )
            else:
                c.execute(
                    "SELECT 1 FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s LIMIT 1",
                    (name,),
                )
                if c.fetchone():
                    raise RuntimeError(
                        "Existing database left unchanged. Choose a new name."
                    )
            c.execute(
                schema_path()
                .read_text(encoding="utf-8-sig")
                .replace("loyalty_v25_r6", f"`{name}`")
            )
            while c.nextset():
                pass
        conn.commit()
    finally:
        conn.close()
    with transaction() as db:
        tiers = db.list("Membership_Tiers")
        if tiers and len(tiers) != 3:
            raise ValueError("Review the three membership tiers before upgrading.")
        for i, level in enumerate(LEVELS):
            amount = level["spend_threshold_rsd"]
            values = dict(
                minimum_spend=amount,
                birthday_bonus=level["birthday"],
            )
            if tiers:
                tid = tiers[i]["membership_tier_id"]
                if tiers[i]["minimum_spend"] is None:
                    db.update("Membership_Tiers", tid, values)
            else:
                tid = db.insert(
                    "Membership_Tiers", dict(values, tier_name=level["name"])
                )
            if not db.list("Calculation_Rules", dict(membership_tier_id=tid)):
                db.insert(
                    "Calculation_Rules",
                    dict(
                        membership_tier_id=tid,
                        points_per_unit=level["rate_bps"] / 10000,
                    ),
                )
        types = {row["channel_type"] for row in db.list("Sales_Channels")}
        for kind, title in [
            ("Store", "Main Branch"),
            ("Online", "Online Store"),
            ("Mobile", "Mobile"),
        ]:
            if kind not in types:
                db.insert("Sales_Channels", dict(channel_type=kind, channel_name=title))


if __name__ == "__main__":
    initialize()
    print("Schema is ready.")
