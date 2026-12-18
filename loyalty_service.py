"""Transactional operations for the supplied loyalty model."""

from decimal import Decimal

from database import transaction


def record_purchase(member_id, channel_id, amount, rule_id, occurred_at):
    amount = Decimal(str(amount))
    if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2:
        raise ValueError("Amount must be a nonnegative value with at most two decimals")
    with transaction() as repo:
        member = repo.get("Members", member_id, for_update=True)
        rule = repo.get("Calculation_Rules", rule_id)
        if not member or not rule:
            raise ValueError("Member or calculation rule not found")
        if member["membership_tier_id"] != rule["membership_tier_id"]:
            raise ValueError("Rule does not match the member tier")
        purchase_id = repo.insert("Transactions", dict(
            member_id=member_id, sales_channel_id=channel_id,
            transaction_date=occurred_at, amount=amount, transaction_status="Completed",
        ))
        points = int(amount * rule["points_per_unit"])
        if points:
            repo.insert("Points_Ledger", dict(
                member_id=member_id, transaction_id=purchase_id, rule_id=rule_id,
                change_type="Issued", points_amount=points, change_date=occurred_at,
            ))
        return purchase_id


def redeem_reward(member_id, reward_id, channel_id, occurred_at):
    with transaction() as repo:
        # Serialize balance checks for each member across concurrent requests.
        member = repo.get("Members", member_id, for_update=True)
        reward = repo.get("Rewards", reward_id)
        if not member or not reward:
            raise ValueError("Member or reward not found")
        if member["membership_tier_id"] != reward["membership_tier_id"]:
            raise ValueError("Reward does not match the member tier")
        day = occurred_at.date() if hasattr(occurred_at, "date") else occurred_at
        if not reward["valid_from"] <= day <= reward["valid_to"]:
            raise ValueError("Reward is outside its validity period")
        cost = reward["points_required"]
        if repo.points_balance(member_id) < cost:
            raise ValueError("Insufficient points")
        redemption_id = repo.insert("Redeemed_Rewards", dict(
            member_id=member_id, reward_id=reward_id, sales_channel_id=channel_id,
            redemption_date=occurred_at,
        ))
        if cost:
            repo.insert("Points_Ledger", dict(
                member_id=member_id, transaction_id=None, rule_id=None,
                change_type="Reward redemption", points_amount=-cost, change_date=occurred_at,
            ))
        return redemption_id
