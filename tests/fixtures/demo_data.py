from copy import deepcopy
from datetime import date, timedelta

from loyalty import Program, member

EXTRAS = [
    ("ACC-PAD", "Mouse pad", 1049, 12, "Accessories"),
    ("ACC-CASE", "Tablet case", 4000, 4, "Accessories"),
    ("ACC-CABLE", "USB-C cable", 1000, 8, "Accessories"),
    ("ACC-HUB", "USB-C hub", 6000, 5, "Accessories"),
    ("ACC-KIT", "Cleaning kit", 1200, 6, "Accessories"),
    ("LAUNCH-01", "Preview smartphone", 99000, 3, "Smartphones"),
    ("WAR-01", "Extended Warranty", 2000, 50, "Services"),
    ("GIFT-01", "Gift card issue", 1000, 50, "Services"),
    ("DEMO-10K", "Bluetooth speaker", 10000, 6, "Accessories"),
]


def build(
    products,
    variants,
    prices,
    transactions,
    discounts=(),
    categories=(),
    stores=(),
    staff=(),
):
    d = Program(date(2026, 12, 15))
    d.active_id = "LM-018"
    d.products = products
    d.categories = categories
    d.staff = staff
    d.locations = stores
    for p in products:
        for v in [a for a in variants if a["product_id"] == p["id"]] or [p]:
            sku = v["sku"]
            d.stock[sku] = v["stock"]
            if p["status"] != "Active":
                continue
            d.goods[sku] = dict(
                name=p["name"],
                product_id=str(p["id"]),
                price=v["price"],
                eligible=sku not in ("WAR-01", "GIFT-01"),
                category=p["category"],
                sale=10 if p["category"] == "Smartphones" and sku != "LAUNCH-01" else 0,
                laptop=p["category"] == "Laptops & Computers",
                online=prices.get(sku, v["price"]),
            )
            d.stock[sku] = v["stock"]
    for store in stores:
        key = store["key"]
        d.stores[key] = store["name"]
        if key != "primary":
            d.inventory[key] = {
                sku: min(4, max(0, qty)) for sku, qty in d.stock.items()
            }
            d.inventory[key]["ACC-PAD"] = 1
    if staff:
        d.cashiers = {
            s["id"]: s["store_id"]
            for s in staff
            if s["role"] == "Cashier"
            and s["status"] == "Active"
            and s["store_id"] in d.stores
        }
    d.goods["LAUNCH-01"].update(launch="2026-12-17", allowed=True, hours=48, limit=1)
    descriptions = {
        "ACC-PAD": "A low-profile desk pad with a soft surface and a non-slip base.",
        "ACC-KIT": "A microfiber cloth and soft brush for tablet screens and cases.",
        "LOG-MX-M3S": "A wireless mouse with a thumb rest and a precision scroll wheel.",
        "ACC-CASE": "A folding cover with a stand for compatible tablets. Check the screen size before pickup.",
        "ACC-CABLE": "A USB-C to USB-C cable for charging and data transfer.",
        "ACC-HUB": "A compact USB-C hub for connecting a keyboard, mouse and external drive.",
    }
    for sku, points, level, match, cost in [
        ("ACC-PAD", 500, 0, "Accessories", 220),
        ("ACC-KIT", 1000, 0, "Tablets", 420),
        ("LOG-MX-M3S", 2500, 1, "Laptops & Computers", 1400),
        ("ACC-CASE", 1500, 1, "Tablets", 820),
        ("ACC-CABLE", 800, 0, "Smartphones", 260),
        ("ACC-HUB", 3500, 2, "Laptops & Computers", 1900),
    ]:
        d.rewards[sku] = dict(
            name=d.goods[sku]["name"],
            points=points,
            tier=level,
            limit=3,
            match=match,
            match_sku="LOG-MX-M3S" if sku == "ACC-PAD" else "",
            description=descriptions[sku],
            version=1,
            active=True,
            start="2026-01-01",
            end="2027-12-31",
            channel="All",
            cost=cost,
        )
    for mid, name, created in [
        ("LM-018", "Alex Green", "2026-03-02"),
        ("LM-021", "Sam Lee", "2026-08-04"),
        ("LM-035", "Robin Carter", "2026-10-05"),
        ("LM-040", "Taylor Blue", "2026-12-01"),
        ("LM-042", "Jamie Chen", "2026-12-12"),
    ]:
        m = member(mid, name, created, "Temporary" if mid == "LM-040" else "Active")
        m["channel"] = {"LM-018": "Retail Store", "LM-035": "Mobile"}.get(
            mid, "Online Store"
        )
        if not m["verified"]:
            m.update(dob="", terms="")
        m["phone"] = "+38160000" + mid[-3:] if m["verified"] else ""
        d.members[mid] = m
        d.refresh(m)
    d.members["LM-042"]["staff"] = "TEAM-002"
    d.members["LM-018"]["dob"] = "1995-12-15"
    d.actor = "System"
    d.today = date(2026, 12, 8)
    d.grant(d.members["LM-021"], 500, "Partner", "PROMO-DEC")
    d.grant(d.members["LM-035"], 2000, "Student", "Verification")
    d.members["LM-035"]["student_until"] = "2027-12-08"
    d.members["LM-035"]["student_history"] = [
        [d.now(), "Enrollment certificate", "Customer Support", "2027-12-08"]
    ]
    mapped = {
        "0149": "APP-IPAD-AIR-M3-128-BLU",
        "0148": "APP-IP16P-256-NAT",
        "0147": "APP-MBA-M4-16-256",
        "0144": "ASU-ROG-G16-16-1TB",
        "0143": "APP-IP16P-256-BLK",
    }

    def seed(
        key,
        mid,
        sku,
        channel="Retail Store",
        method="Card",
        state="Completed",
        use=False,
        qty=1,
        reward="",
    ):
        d.stock[sku] += qty if state != "Voided" else 0
        token = ""
        if mid and channel == "Retail Store":
            token = d.issue_card(d.members[mid])["token"]
            d.scan(token, key)
        o = d.reserve(
            key,
            dict(
                mid=mid,
                items=[sku] * qty,
                location=channel,
                method=method,
                use=use,
                reward=reward,
            ),
            use or bool(reward),
            token,
        )
        o["id"] = key
        for i, u in enumerate(o["units"]):
            u["id"] = key + "-" + str(i + 1)
        if state == "Voided":
            d.cancel(o)
        else:
            d.pay(o)
            if state != "Pending":
                for u in o["units"]:
                    d.deliver(o, u["id"])
        return o

    for t in reversed(transactions):
        d.today = date.fromisoformat(t["date"][:10])
        sku = mapped.get(t["id"][-4:], t["items"][0]["sku"])
        previous = d.goods[sku]["sale"]
        d.goods[sku]["sale"] = 10 if t["promotion_discount_rsd"] else 0
        o = seed(
            t["reference"],
            t["member_id"],
            sku,
            t["channel"],
            t["payment_method"],
            t["status"],
            bool(t["loyalty_points_used"]),
        )
        d.goods[sku]["sale"] = previous
        o["date"] = t["date"]
        for u in o["units"]:
            if u.get("delivered"):
                u["delivered"] = t["date"]
        if t["status"] == "Refunded":
            d.today += timedelta(days=1)
            d.refund(o, o["units"][0], "Changed mind", False)
    d.today = date(2026, 12, 13)
    seed("ORD-2026-0150", "LM-035", "ASU-ROG-G16-16-1TB", qty=2)
    d.today = date(2026, 12, 14)
    seed("ORD-2026-0151", "LM-035", "ACC-PAD", reward="ACC-CABLE")
    seed("ORD-2026-0152", "LM-040", "ACC-PAD", "Online Store", state="Pending", qty=2)
    d.today = date(2026, 12, 15)
    d.discounts = deepcopy(list(discounts))
    d.category_ids = {c["name"]: str(c["id"]) for c in categories}
    for p in d.goods.values():
        p["sale"] = 0
    for item in d.discounts:
        item.update(version=1, author="Marketing")
    for profile in d.members.values():
        profile["email"] = profile["id"].lower() + "@example.test"
        profile["dob"] = profile["dob"] or "1998-08-15"
    d.daily()
    d.actor = "Demo operator"
    return d
