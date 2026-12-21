"""Tier settings and item-level refunds."""

from datetime import datetime

from sqlalchemy import func, select

from models import (
    CalculationRule,
    MembershipTier,
    Refund,
    RefundDetails,
    Transaction,
    TransactionItem,
)
from orm import add, one, projection, rows
from records import stamp


def save(session, key, value):
    if key == "refunds":
        for position, item in enumerate(value):
            unit = one(
                session,
                select(
                    TransactionItem.transaction_id,
                    TransactionItem.delivered_at,
                    Transaction.order_ref,
                )
                .join(TransactionItem.transaction)
                .where(TransactionItem.unit_ref == item["unit"]),
            )
            if (
                not unit
                or unit["order_ref"] != item["order"]
                or stamp(unit["delivered_at"]) != item["original"]
            ):
                raise ValueError("Refund does not match its delivered unit")
            when = datetime.fromisoformat(item["date"]).replace(tzinfo=None)
            existing = one(
                session,
                projection(RefundDetails).where(RefundDetails.unit_ref == item["unit"]),
            )
            details = dict(
                return_ref=item["id"],
                gift_amount=item["gift"],
                within_window=item["window"],
                program_position=position,
            )
            if existing:
                if (
                    existing["transaction_id"] != unit["transaction_id"]
                    or existing["refund_amount"] != item["cash"]
                    or existing["refund_date"] != when
                    or existing["reason"] != item["reason"]
                ):
                    raise ValueError("Refund differs from its payment record")
                refund = session.get(Refund, existing["refund_id"])
                for name, field in details.items():
                    setattr(refund, name, field)
            else:
                add(
                    session,
                    Refund,
                    refund_date=when,
                    refund_amount=item["cash"],
                    unit_ref=item["unit"],
                    reason=item["reason"],
                    **details
                )
        return
    if key == "levels":
        tiers = session.scalars(
            select(MembershipTier).order_by(MembershipTier.membership_tier_id)
        ).all()
        if len(tiers) != len(value):
            raise ValueError("Unexpected number of membership tiers")
        for v, tier in zip(value, tiers):
            tier.birthday_bonus = v["birthday"]
        return
    raise KeyError(key)


def load(session, key):
    if key == "refunds":
        stmt = (
            projection(
                RefundDetails, Transaction.order_ref, TransactionItem.delivered_at
            )
            .join(
                Transaction, Transaction.transaction_id == RefundDetails.transaction_id
            )
            .join(TransactionItem, TransactionItem.unit_ref == RefundDetails.unit_ref)
            .where(RefundDetails.return_ref.is_not(None))
            .order_by(RefundDetails.program_position, RefundDetails.refund_id)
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
            for x in rows(session, stmt)
        ]
    if key == "levels":
        from loyalty import LEVELS

        latest = (
            select(func.max(CalculationRule.rule_id))
            .where(
                CalculationRule.membership_tier_id == MembershipTier.membership_tier_id
            )
            .correlate(MembershipTier)
            .scalar_subquery()
        )
        stmt = (
            projection(MembershipTier, CalculationRule.points_per_unit)
            .join(CalculationRule, CalculationRule.rule_id == latest)
            .order_by(MembershipTier.membership_tier_id)
        )
        return [
            dict(
                id=base["id"],
                name=row["tier_name"],
                spend_threshold_rsd=row["minimum_spend"],
                rate_bps=int(row["points_per_unit"] * 10000),
                birthday=row["birthday_bonus"],
            )
            for base, row in zip(LEVELS, rows(session, stmt))
        ]
    raise KeyError(key)
