"""Tier settings and item-level refunds."""

from datetime import datetime
from records import stamp


def save(cursor, key, value):
    if key == "refunds":
        for position, item in enumerate(value):
            cursor.execute(
                """SELECT i.transaction_id,i.delivered_at,t.order_ref
                FROM transaction_items i JOIN transactions t ON t.transaction_id=i.transaction_id
                WHERE i.unit_ref=%s""",
                (item["unit"],),
            )
            unit = cursor.fetchone()
            if (
                not unit
                or unit["order_ref"] != item["order"]
                or stamp(unit["delivered_at"]) != item["original"]
            ):
                raise ValueError("Refund does not match its delivered unit")
            when = datetime.fromisoformat(item["date"]).replace(tzinfo=None)
            cursor.execute(
                "SELECT refund_id,transaction_id,refund_amount,refund_date,reason FROM refund_details WHERE unit_ref=%s",
                (item["unit"],),
            )
            existing = cursor.fetchone()
            if existing:
                if (
                    existing["transaction_id"] != unit["transaction_id"]
                    or existing["refund_amount"] != item["cash"]
                    or existing["refund_date"] != when
                    or existing["reason"] != item["reason"]
                ):
                    raise ValueError("Refund differs from its payment record")
                cursor.execute(
                    """UPDATE refunds SET return_ref=%s,gift_amount=%s,within_window=%s,
                    program_position=%s WHERE refund_id=%s""",
                    (
                        item["id"],
                        item["gift"],
                        item["window"],
                        position,
                        existing["refund_id"],
                    ),
                )
            else:
                cursor.execute(
                    """INSERT INTO refunds(refund_date,refund_amount,unit_ref,reason,
                    return_ref,gift_amount,within_window,program_position) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        when,
                        item["cash"],
                        item["unit"],
                        item["reason"],
                        item["id"],
                        item["gift"],
                        item["window"],
                        position,
                    ),
                )
        return
    if key == "levels":
        cursor.execute(
            "SELECT membership_tier_id FROM membership_tiers ORDER BY membership_tier_id"
        )
        tiers = cursor.fetchall()
        if len(tiers) != len(value):
            raise ValueError("Unexpected number of membership tiers")
        cursor.executemany(
            "UPDATE membership_tiers SET birthday_bonus=%s WHERE membership_tier_id=%s",
            [(v["birthday"], t["membership_tier_id"]) for v, t in zip(value, tiers)],
        )
        return
    raise KeyError(key)


def load(cursor, key):
    if key == "refunds":
        cursor.execute(
            """SELECT f.return_ref,f.refund_date,f.refund_amount,f.unit_ref,f.reason,
            f.gift_amount,f.within_window,t.order_ref,i.delivered_at
            FROM refund_details f JOIN transactions t ON t.transaction_id=f.transaction_id
            JOIN transaction_items i ON i.unit_ref=f.unit_ref
            WHERE f.return_ref IS NOT NULL ORDER BY f.program_position,f.refund_id"""
        )
        return [
            dict(
                id=x["return_ref"],
                original=stamp(x["delivered_at"]),
                date=stamp(x["refund_date"]),
                unit=x["unit_ref"],
                order=x["order_ref"],
                reason=x["reason"],
                cash=int(x["refund_amount"]),
                gift=x["gift_amount"],
                window=bool(x["within_window"]),
            )
            for x in cursor.fetchall()
        ]
    if key == "levels":
        from loyalty import LEVELS

        cursor.execute(
            """SELECT t.tier_name,t.minimum_spend,t.birthday_bonus,r.points_per_unit
            FROM membership_tiers t JOIN calculation_rules r ON r.rule_id=(
                SELECT MAX(x.rule_id) FROM calculation_rules x
                WHERE x.membership_tier_id=t.membership_tier_id)
            ORDER BY t.membership_tier_id"""
        )
        return [
            dict(
                id=base["id"],
                name=row["tier_name"],
                spend_threshold_rsd=row["minimum_spend"],
                rate_bps=int(row["points_per_unit"] * 10000),
                birthday=row["birthday_bonus"],
            )
            for base, row in zip(LEVELS, cursor.fetchall())
        ]
    raise KeyError(key)
