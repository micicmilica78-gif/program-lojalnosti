"""Insert fictional, linked sample records into the MariaDB loyalty schema."""

from datetime import date, datetime, timedelta
import sys

import pymysql
from werkzeug.security import generate_password_hash

from database import transaction

SEED_EMAIL = "ana.petrovic@example.test"
DEMO_PASSWORD = "LoyaltyDemo2026!"


def seed():
    with transaction() as db:
        if db.list("Administrators", {"admin_email": SEED_EMAIL}):
            return False

        admin = db.insert("Administrators", dict(
            admin_first_name="Ana", admin_last_name="Petrovic",
            admin_email=SEED_EMAIL,
        ))
        tiers = []
        for name, condition in [
            ("Bronze", "Initial membership"),
            ("Silver", "Annual spending of at least 100000 RSD"),
            ("Gold", "Annual spending of at least 350000 RSD"),
        ]:
            tiers.append(db.insert("Membership_Tiers", dict(
                tier_name=name, condition=condition,
            )))

        channels = []
        for name, kind, address in [
            ("Beograd", "Store", "Knez Mihailova 12, Beograd"),
            ("Online", "Online", None),
            ("Novi Sad", "Store", "Zmaj Jovina 8, Novi Sad"),
        ]:
            channels.append(db.insert("Sales_Channels", dict(
                channel_name=name, channel_type=kind,
                sales_channel_address=address,
            )))

        rules = []
        for tier, rate in zip(tiers, ["0.02", "0.025", "0.03"]):
            rules.append(db.insert("Calculation_Rules", dict(
                membership_tier_id=tier, points_per_unit=rate,
            )))

        today = date.today()
        year_start = today.replace(month=1, day=1)
        year_end = today.replace(month=12, day=31)
        discount = db.insert("Discounts", dict(
            membership_tier_id=tiers[0], discount_name="Accessories 10%",
            discount_percentage=10, points_required=100,
            available_from=year_start, available_to=year_end,
        ))
        reward = db.insert("Rewards", dict(
            membership_tier_id=tiers[0], reward_name="Mouse pad",
            points_required=500, valid_from=year_start, valid_to=year_end,
        ))

        people = [
            ("Milica", "Jovanovic", "milica", "1998-05-14", "Beograd", 0),
            ("Nikola", "Markovic", "nikola", "1994-09-22", "Novi Sad", 1),
            ("Jelena", "Nikolic", "jelena", "1991-02-03", "Nis", 2),
            ("Stefan", "Ilic", "stefan", "2000-11-18", "Kragujevac", 0),
            ("Ivana", "Stojanovic", "ivana", "1997-07-09", "Beograd", 0),
        ]
        members = []
        password_hash = generate_password_hash(DEMO_PASSWORD)
        for index, (first, last, username, dob, city, tier_index) in enumerate(people):
            member_id = db.insert("Members", dict(
                admin_id=admin, membership_tier_id=tiers[tier_index],
                member_first_name=first, member_last_name=last,
                date_of_birth=dob, member_email=username + "@example.test",
                member_phone="+381" + ["600000101", "610000102", "620000103", "630000104", "640000105"][index], member_address=city,
                join_date=today - timedelta(days=30 + index * 15),
                account_status="Active", membership_status="Active",
            ))
            members.append(member_id)
            db.insert("Membership_Cards", dict(
                card_number=f"RS{member_id:010d}",
                member_id=member_id, issue_date=today, expiration_date=None,
            ))
            db.insert("User_Accounts", dict(
                member_id=member_id, admin_id=admin, username=username,
                password_hash=password_hash, created_date=datetime.now(),
            ))
            amount = [30000, 160000, 400000, 12000, 25000][index]
            happened = datetime.combine(today - timedelta(days=5 + index), datetime.min.time())
            purchase = db.insert("Transactions", dict(
                member_id=member_id, sales_channel_id=channels[index % 3],
                transaction_date=happened, amount=amount, transaction_status="Completed",
            ))
            points = int(amount * [0.02, 0.025, 0.03][tier_index])
            db.insert("Points_Ledger", dict(
                member_id=member_id, transaction_id=purchase, rule_id=rules[tier_index],
                change_type="Issued", points_amount=points, change_date=happened,
            ))
            if index == 0:
                db.insert("Redeemed_Discounts", dict(
                    discount_id=discount, transaction_id=purchase,
                ))
                db.insert("Points_Ledger", dict(
                    member_id=member_id, transaction_id=purchase, rule_id=None,
                    change_type="Discount redemption", points_amount=-100, change_date=happened,
                ))
                db.insert("Redeemed_Rewards", dict(
                    member_id=member_id, reward_id=reward, sales_channel_id=channels[0],
                    redemption_date=happened + timedelta(days=1),
                ))
                db.insert("Points_Ledger", dict(
                    member_id=member_id, transaction_id=None, rule_id=None,
                    change_type="Reward redemption", points_amount=-500,
                    change_date=happened + timedelta(days=1),
                ))
            if index == 3:
                db.insert("Refunds", dict(
                    transaction_id=purchase, refund_date=happened + timedelta(days=1),
                    refund_amount=1000,
                ))
                db.insert("Points_Ledger", dict(
                    member_id=member_id, transaction_id=purchase, rule_id=rules[tier_index],
                    change_type="Refund reversal", points_amount=-20,
                    change_date=happened + timedelta(days=1),
                ))

        db.insert("Reports", dict(
            admin_id=admin, report_type="Sales summary", period_from=year_start,
            period_to=today, report_created_date=datetime.now(),
        ))
        return True


if __name__ == "__main__":
    try:
        print("Demo records inserted." if seed() else "Demo records already exist; no changes made.")
    except pymysql.MySQLError as error:
        print(f"MariaDB error: {error}", file=sys.stderr)
        sys.exit(1)
