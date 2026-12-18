"""Rename the previously inserted sample records without changing other data."""
from database import transaction

PEOPLE = [
    ("milica", "0600000101"),
    ("nikola", "0610000102"),
    ("jelena", "0620000103"),
    ("stefan", "0630000104"),
    ("ivana", "0640000105"),
]


def run():
    with transaction() as db:
        admins = db.list("Administrators", {"admin_email": "admin.demo@example.test"})
        if not admins:
            print("Original sample administrator not found; no changes made.")
            return
        if len(admins) != 1:
            raise ValueError("Ambiguous administrator")
        admin_id = admins[0]["admin_id"]
        member_ids = []
        for name, phone in PEOPLE:
            rows = db.list("Members", {"member_email": name + ".demo@example.test", "admin_id": admin_id})
            if len(rows) != 1:
                raise ValueError("Original member not uniquely identified: " + name)
            member = rows[0]["member_id"]
            member_ids.append(member)
            accounts = db.list("User_Accounts", {"member_id": member, "username": name + ".demo", "admin_id": admin_id})
            if len(accounts) != 1:
                raise ValueError("Original account not uniquely identified: " + name)
            db.update("Members", member, {"member_email": name + "@example.test", "member_phone": "+381" + phone[1:]})
            db.update("User_Accounts", accounts[0]["account_id"], {"username": name})
        for member in member_ids:
            for card in db.list("Membership_Cards", {"member_id": member}):
                if card["card_number"].startswith("DEMO-"):
                    db.cursor.execute(
                        "UPDATE Membership_Cards SET card_number = %s WHERE card_number = %s AND member_id = %s",
                        (f"RS{member:010d}", card["card_number"], member),
                    )
        tiers = set(row["membership_tier_id"] for member in member_ids for row in db.list("Members", {"member_id": member}))
        for tier in tiers:
            row = db.get("Membership_Tiers", tier)
            if row["tier_name"] in ("Bronze Demo", "Silver Demo", "Gold Demo"):
                db.update("Membership_Tiers", tier, {"tier_name": row["tier_name"].replace(" Demo", "")})
        channels = set(row["sales_channel_id"] for member in member_ids for row in db.list("Transactions", {"member_id": member}))
        for channel in channels:
            row = db.get("Sales_Channels", channel)
            if row["channel_name"] in ("Beograd Demo", "Online Demo", "Novi Sad Demo"):
                db.update("Sales_Channels", channel, {"channel_name": row["channel_name"].replace(" Demo", "")})
        for tier in tiers:
            for row in db.list("Discounts", {"membership_tier_id": tier, "discount_name": "Accessories 10% Demo"}):
                db.update("Discounts", row["discount_id"], {"discount_name": "Accessories 10%"})
            for row in db.list("Rewards", {"membership_tier_id": tier, "reward_name": "Mouse pad Demo"}):
                db.update("Rewards", row["reward_id"], {"reward_name": "Mouse pad"})
        db.update("Administrators", admin_id, {"admin_email": "ana.petrovic@example.test"})
        print("Sample records updated.")


if __name__ == "__main__":
    run()
