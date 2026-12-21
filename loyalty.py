"""V2.5 business rules. All calendar decisions use the Belgrade business date."""

from calendar import monthrange
from copy import deepcopy
from datetime import date, datetime, timedelta
from decimal import Decimal
from secrets import token_urlsafe
from time import time
from zoneinfo import ZoneInfo

from itsdangerous import Signer

from program_reports import ProgramReports, reward_expense

ZONE = ZoneInfo("Europe/Belgrade")
RULES = dict(
    point_value_rsd=1,
    version="2.5",
    shipping=5000,
    warranty_for_shipping=True,
    duration=24,
)
LEVELS = [
    dict(
        id=f"level-{i + 1}",
        name=name,
        spend_threshold_rsd=threshold,
        rate_bps=rate,
        birthday=bonus,
    )
    for i, (name, threshold, rate, bonus) in enumerate(
        [
            ("Tier 1", 0, 200, 2500),
            ("Tier 2", 100000, 250, 3750),
            ("Special Tier", 350000, 300, 5000),
        ]
    )
]
ROLES = {
    "Member": "Own account, card, purchases, reviews and choices",
    "Cashier": "Assigned location only. Identify, register and record customer choice",
    "Store Manager": "Review store exceptions and approve eligible requests",
    "Customer Support": "Verify accounts, handle suspension and record corrections",
    "Marketing": "Draft campaigns, segments and communication",
    "Program Manager": "Approve offers and rules. Designated support supervisor for merges",
    "Finance": "Approve budgets, reconcile records and review corrections",
    "Moderator": "Review content and removal requests. No manual bonus",
    "Analyst": "Restricted reports and approved extracts",
    "IT Administrator": "Technical configuration, incident monitoring and access",
}


def shift(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def allocate(total, weights):
    """Largest remainder, ties in original unit order."""
    denominator = sum(weights)
    if not denominator:
        return [0] * len(weights)
    parts = [divmod(total * w, denominator) for w in weights]
    values = [p[0] for p in parts]
    for i in sorted(range(len(parts)), key=lambda i: -parts[i][1])[
        : total - sum(values)
    ]:
        values[i] += 1
    return values


def earnings(prices, rate):
    parts = [divmod(price * rate, 10000) for price in prices]
    values = [whole for whole, _ in parts]
    residual = sum(prices) * rate // 10000 - sum(values)
    for i in sorted(range(len(parts)), key=lambda i: -parts[i][1])[:residual]:
        values[i] += 1
    return values


def shipping(level, cash, method, threshold=5000):
    if method == "Pickup":
        return 0
    express = method == "Express"
    if cash >= threshold and (not express or level > 0):
        return 0
    return 600 if express else 350


def check(ok, message):
    if not ok:
        raise ValueError(message)


def day_of(value):
    return date.fromisoformat(value[:10])


def member(mid, name, created, status="Active"):
    return dict(
        id=mid,
        display_name=name,
        created=created,
        status=status,
        channel="Online Store",
        email="",
        phone="",
        dob="",
        terms="2.5",
        grants=[],
        debt=0,
        history=[],
        choices=[],
        student_until="",
        welcome=False,
        card=None,
        membership_level="level-1",
        spend=0,
        points_balance=0,
        verified=status == "Active",
    )


def wallet(m):
    free = sum(g["left"] for g in m["grants"])
    reserved = sum(g["held"] for g in m["grants"])
    debt = m["debt"]
    return dict(
        free=free,
        reserved=reserved,
        debt=debt,
        net=free + reserved - debt,
        available=max(0, free - debt),
        total=free + reserved,
    )


def _tier_index(levels, spend):
    return max(
        i for i, level in enumerate(levels) if spend >= level["spend_threshold_rsd"]
    )


def tier(spend):
    return _tier_index(LEVELS, spend)


def buckets(m):
    return sorted(
        m["grants"], key=lambda g: (g["expiry"] or "9999", g["date"], g["id"])
    )


def spend(m, count, hold=False):
    check(count <= wallet(m)["available"], "Insufficient available points.")
    allocations = []
    for g in buckets(m):
        take = min(count, g["left"])
        if take:
            count -= take
            g["left"] -= take
            g["held"] += take if hold else 0
            allocations.append(dict(grant=g["id"], qty=take, expired=False))
        if not count:
            break
    return allocations


def release(m, allocations, today, consume=False, restoring=False):
    returned = 0
    for a in allocations:
        g = next(g for g in m["grants"] if g["id"] == a["grant"])
        if not restoring:
            g["held"] -= a["qty"]
        if consume:
            continue
        if g["revoked"]:
            if a.get("protected"):
                covered = min(m["debt"], g.get("uncovered", 0), a["qty"])
                g["uncovered"] -= covered
                m["debt"] -= covered
                restore_coverage(m, g, a["qty"] - covered, today)
                a["protected"] = False
            continue
        if g["expiry"] and g["expiry"] <= today:
            a["expired"] = True
            g["expired"] += a["qty"]
            continue
        g["left"] += a["qty"]
        returned += a["qty"]
    net_debt(m)
    return returned


def restore_coverage(m, g, amount, today):
    for part in g.get("coverage", []):
        if not amount:
            break
        src = next(b for b in m["grants"] if b["id"] == part["grant"])
        n = min(amount, part["qty"])
        if not src["revoked"] and (not src["expiry"] or src["expiry"] > today):
            src["left"] += n
        part["qty"] -= n
        amount -= n


def net_debt(m):
    for g in buckets(m):
        n = min(m["debt"], g["left"])
        if n:
            g["left"] -= n
            m["debt"] -= n
            remaining = n
            for revoked in m["grants"]:
                k = min(remaining, revoked.get("uncovered", 0))
                if k:
                    revoked["coverage"].append(dict(grant=g["id"], qty=k))
                    revoked["uncovered"] -= k
                    remaining -= k


def severity(action):
    return "Critical" if action in ("Escalated to IT","Close account","Debt removal","Correction flagged","Suspend","Linked duplicate") else "Info"


class Program(ProgramReports):
    def __init__(self, today=None):
        self.today = today or datetime.now(ZONE).date()
        self.minutes = 0
        self.members = {}
        self.events = []
        self.orders = []
        self.audit = []
        self.messages = []
        self.reviews = []
        self.requests = []
        self.alarms = []
        self.scans = {}
        self.secret = token_urlsafe(32)
        self.done = {}
        self.stores = {"primary": "Main Branch"}
        self.inventory = {"primary": {}}
        self.cashiers = {}
        self.rewards = {}
        self.goods = {}
        self.promos = []
        self.discounts = []
        self.category_ids = {}
        self.rules = RULES.copy()
        self.levels = [dict(level) for level in LEVELS]
        self.budget = 100000
        self.cost = 0
        self.actor = "System"
        self.operator_id = None
        self.legacy = []
        self.preferences = {}
        self.access = []
        self.versions = []
        self.simulations = []
        self.refunds = []
        self.drafts = {}
        self.active_id = ""
        self.pending_sync = {}
        self.decisions = {}
        self.consent_log = []
        self.history = []
        self.closed = {}
        self.used_forms = {}
        self.catalog_budget = self.budget
        self.budget_warnings = set()
        self.reconciliations = []
        self.rule_changes = []
        self.stock_history = []
        self.rate_history = []
        self.birthday_checks = set()

    @property
    def stamp(self):
        return self.today.isoformat()

    def clock(self):
        return time() + self.minutes * 60

    def now(self):
        return (
            self.stamp
            + "T"
            + datetime.fromtimestamp(self.clock(), ZONE)
            .isoformat()
            .split("T")[1]
            .split(".")[0][:8]
            + datetime.combine(self.today, datetime.min.time(), ZONE).isoformat()[-6:]
        )

    def log(self, action, ref, reason="", actor=None):
        self.audit.insert(
            0,
            dict(
                id=f"A-{len(self.audit) + 1:04}",
                date=self.now(),
                actor=actor or self.actor,
                operator_id=self.operator_id,
                action=action,
                severity=severity(action),
                ref=ref,
                reason=reason,
                version=self.rules["version"],
            ),
        )

    def notify(self, m, kind, ref, text, channel="Email", promo=False, outcome="Sent"):
        if promo and (m["status"] != "Active" or [kind, channel] not in m["choices"]):
            return
        check(outcome in ("Pending", "Sent", "Failed"), "Invalid delivery outcome.")
        key = (m["id"], kind, ref, channel)
        if any(x["key"] == key for x in self.messages):
            return
        self.messages.insert(
            0,
            dict(
                key=key,
                date=self.now(),
                member=m["id"],
                kind=kind,
                ref=ref,
                channel=channel,
                text=text,
                status=outcome,
                attempts=int(outcome != "Pending"),
                message_id=f"MSG-{len(self.messages) + 1}",
                promo=promo,
            ),
        )

    def deliver_message(self, m, message, status):
        check(
            message["member"] == m["id"] and message["status"] in ("Pending", "Failed"),
            "Select an unsent message for this member.",
        )
        check(status in ("Sent", "Failed"), "Choose a delivery outcome.")
        if message["promo"]:
            check(
                m["status"] == "Active"
                and [message["kind"], message["channel"]] in m["choices"],
                "Consent is no longer active.",
            )
        message.update(
            status=status, attempts=message["attempts"] + 1, last_attempt=self.now()
        )
        self.log("Message delivery", message["message_id"], status)

    def event(
        self,
        m,
        kind,
        n,
        ref,
        reason,
        before,
        alloc=None,
        channel="Program",
        reward=None,
        when=None,
        version=None,
    ):
        w = wallet(m)
        m["points_balance"] = w["available"]
        e = dict(
            id=f"E-{len(self.events) + 1:05}",
            date=when or self.now(),
            processed=self.now(),
            member_id=m["id"],
            type=kind,
            points_change=n,
            amount_rsd=-n if kind == "Discount" else 0,
            balance_before=before,
            balance_after=w["net"],
            available=w["available"],
            reserved=w["reserved"],
            reason=reason,
            purchase_id=ref,
            channel=channel,
            reward_id=reward,
            actor=self.actor,
            allocations=deepcopy(alloc or []),
            tier=m["level"],
            version=version or self.rules["version"],
        )
        self.events.insert(0, e)
        self.log(kind, ref, reason)
        if kind not in ("Reserved", "Expected"):
            self.notify(
                m, kind, e["id"], f"{n:+} points · {channel} · {ref} · {reason}"
            )
        return e

    def grant(
        self,
        m,
        n,
        source,
        ref,
        days=0,
        when=None,
        channel="Program",
        expiry=None,
        version=None,
    ):
        if m["status"] in ("Anonymized", "Deactivated"):
            return
        if source == "Student" and any(g["source"] == "Student" for g in m["grants"]):
            return
        if not n or any(g["ref"] == ref and g["source"] == source for g in m["grants"]):
            return
        before = wallet(m)["net"]
        stamp = when or self.now()
        g = dict(
            id=f"G-{len(self.events) + 1:05}",
            source=source,
            ref=ref,
            qty=n,
            left=n,
            held=0,
            expiry=expiry
            or ((day_of(stamp) + timedelta(days=days)).isoformat() if days else ""),
            date=stamp,
            revoked=False,
            expired=0,
        )
        m["grants"].append(g)
        net_debt(m)
        e = self.event(
            m,
            "Adjustment" if source == "Manual" else "Issued",
            n,
            ref,
            source,
            before,
            channel=channel,
            when=stamp,
            version=version,
        )
        e["grant_id"] = g["id"]
        return g

    def revoke(self, m, ref, source):
        g = next(
            (
                g
                for g in m["grants"]
                if g["ref"] == ref and g["source"] == source and not g["revoked"]
            ),
            None,
        )
        if not g:
            return
        before = wallet(m)["net"]
        amount = g["qty"] - g["expired"]
        missing = amount - g["left"]
        g.update(left=0, revoked=True)
        g["coverage"] = spend(m, min(wallet(m)["available"], missing))
        g["uncovered"] = missing - sum(p["qty"] for p in g["coverage"])
        m["debt"] += g["uncovered"]
        for o in self.orders:
            if self.owner(o["member_id"]) is m:
                for u in o["units"]:
                    for a in u["alloc"]:
                        if a["grant"] == g["id"] and u["state"] in (
                            "Pending",
                            "Delivered",
                        ):
                            a["protected"] = True
        self.event(m, "Reversal", -amount, ref, source, before)
        if m["debt"]:
            # Resolve affected holds first. Confirmed, COD and uncertain payments stay protected.
            pending = [
                o
                for o in self.orders
                if o["member_id"] == m["id"]
                and o["reservation"] == "Reserved"
                and o["method"] != "COD"
                and any(u["state"] == "Pending" and u["points"] for u in o["units"])
            ]

            def affected(order):
                return any(
                    a["grant"] == g["id"]
                    for u in order["units"]
                    if u["state"] == "Pending"
                    for a in u["alloc"]
                )

            for o in sorted(pending, key=affected, reverse=True):
                if not m["debt"]:
                    break
                o["recheck"] = dict(
                    o["params"],
                    items=[
                        u["sku"]
                        for u in o["units"]
                        if u["state"] == "Pending" and not u["reward"]
                    ],
                    gift=o["gift"],
                )
                rewards = [
                    u for u in o["units"] if u["state"] == "Pending" and u["reward"]
                ]
                o["recheck"].update(
                    reward=rewards[0]["sku"] if rewards else "",
                    qty=sum(u["sku"] == rewards[0]["sku"] for u in rewards) or 1,
                )
                self.cancel(o, reason="Recheck after debt")
                self.notify(
                    m,
                    "Reservation released",
                    o["id"],
                    "Balance changed. Review a new quote before continuing "
                    + o["id"]
                    + ".",
                )

    def owner(self, mid):
        m = self.members.get(mid)
        while m and m.get("merged_into"):
            m = self.members[m["merged_into"]]
        return m

    def volume(self, m, on=None, birthday=False):
        on = on or self.today
        start = shift(on, -12 if birthday else -24)
        opening = (
            0
            if birthday
            else sum(
                row["amount"]
                for row in m.get("opening_spend", [])
                if start < day_of(row["date"]) <= on
            )
        )
        return opening + sum(
            u["cash"] if birthday else u["basis"]
            for o in self.orders
            if o["member_id"] in (m["id"], *m.get("linked", []))
            for u in o["units"]
            if u["state"] == "Delivered"
            and u["basis"]
            and (
                start <= day_of(u["delivered"]) < on
                if birthday
                else start < day_of(u["delivered"]) <= on
            )
        )

    def tier_for(self, amount):
        return _tier_index(self.levels, amount)

    def refresh(self, m, reason="Daily review"):
        s = self.volume(m)
        i = self.tier_for(s) if m["status"] in ("Active", "Suspended") else 0
        if m.get("level_review") and m["status"] in ("Active", "Suspended"):
            i = max(i, m["imported_tier"])
        old = m["membership_level"]
        m.update(
            spend=s,
            membership_level=self.levels[i]["id"],
            tier=i,
            level=self.levels[i]["name"],
            points_balance=wallet(m)["available"],
        )
        if old != m["membership_level"]:
            m["history"].insert(
                0, [self.stamp, old, m["level"], reason, self.rules["version"]]
            )
            self.notify(m, "Level", str(len(m["history"])), m["level"] + " · " + reason)
            self.log("Level changed", m["id"], reason)
        if m["status"] in ("Anonymized", "Deactivated"):
            m["expected"] = 0
            return
        m["expected"] = sum(
            u["earn"] + u.get("extra", 0)
            for o in self.orders
            if o["member_id"] == m["id"]
            for u in o["units"]
            if u["state"] == "Pending"
            or (u["state"] == "Delivered" and not u.get("activated"))
        )

    def daily(self):
        for m in self.members.values():
            if m["status"] == "Temporary" and self.today >= shift(
                day_of(m["created"]), 12
            ):
                m.update(
                    status="Deactivated",
                    ended=self.stamp,
                    email="",
                    phone="",
                    dob="",
                    display_name="Expired member",
                    card=None,
                )
                self.log("Temporary rights expired", m["id"])
            self.refresh(m)
            if m["status"] in ("Deactivated", "Anonymized"):
                m["expected"] = 0
                continue
            for g in m["grants"]:
                if not g["expiry"] or not g["left"]:
                    continue
                days = (day_of(g["expiry"]) - self.today).days
                if days <= 0:
                    before = wallet(m)["net"]
                    n = g["left"]
                    g.update(left=0, expired=g["expired"] + n)
                    self.event(m, "Expired", -n, g["ref"], g["source"], before)
                elif days in (7, 1):
                    self.notify(
                        m,
                        "Expiry reminder",
                        g["id"] + str(days),
                        f"{g['left']} points expire in {days} day(s)",
                    )
            if m.get("review_due") == self.stamp and m["status"] == "Suspended":
                self.alarms.append(
                    [self.stamp, "Customer Support", "Suspension review due", m["id"]]
                )
            if m["status"] != "Active":
                continue
            if (
                self.tier_for(self.volume(m, self.today + timedelta(days=30)))
                < m["tier"]
                <= self.tier_for(self.volume(m, self.today + timedelta(days=29)))
            ):
                self.notify(
                    m,
                    "Level forecast",
                    self.stamp,
                    "Your level may fall within 30 days.",
                )
            if (
                (m["id"], self.today.year) not in self.birthday_checks
                and m["dob"]
                and shift(
                    day_of(m["dob"]), 12 * (self.today.year - day_of(m["dob"]).year)
                )
                == self.today
            ):
                self.birthday_checks.add((m["id"], self.today.year))
                if self.volume(m, birthday=True) >= 5000:
                    self.grant(
                        m,
                        self.levels[m["tier"]]["birthday"],
                        "Birthday",
                        f"BD-{self.today.year}",
                        30,
                        when=self.stamp + "T00:00:00" + self.now()[-6:],
                    )

        issues = self.reconcile()
        if not self.reconciliations or self.reconciliations[0][0] != self.stamp:
            self.reconciliations.insert(
                0, [self.stamp, len(issues), len(self.orders), len(self.events)]
            )
            if issues:
                self.log(
                    "Reconciliation exceptions", self.stamp, str(len(issues)), "System"
                )

    def issue_card(self, m):
        check(m["status"] in ("Temporary", "Active"), "Card unavailable.")
        if not m.get("card") or m["card"]["until"] <= self.clock():
            m["card"] = dict(
                token=Signer(self.secret).sign(token_urlsafe(16)).decode(),
                until=self.clock() + 60,
            )
        return m["card"]

    def scan(self, token, tx, cashier="TEAM-002"):
        key = (token, tx, cashier)
        if key in self.scans:
            return self.scans[key]
        m = next(
            (
                m
                for m in self.members.values()
                if m["card"] and m["card"]["token"] == token
            ),
            None,
        )
        if not m and any(k[0] == token for k in self.scans):
            self.alarms.append([self.stamp, cashier, "QR replay", tx])
        check(
            Signer(self.secret).validate(token)
            and m
            and m["status"] in ("Temporary", "Active")
            and m["card"]["until"] > self.clock(),
            "Expired, revoked or already used card.",
        )
        if any(
            self.members[x].get("staff") == cashier
            for x in (m["id"], *m.get("linked", []))
        ):
            self.alarms.append(
                [self.stamp, cashier, "Staff self-credit attempt", m["id"]]
            )
            raise ValueError(
                "Use a different cashier. This attempt was flagged for review."
            )
        m["card"] = None
        self.scans[key] = m["id"]
        if (
            sum(owner == m["id"] and k[2] == cashier for k, owner in self.scans.items())
            == 4
        ):
            self.alarms.append([self.stamp, cashier, "Repeated member scans", m["id"]])
        self.log("Card accepted", tx, cashier)
        return m["id"]

    @property
    def stock(self):
        """Primary location for legacy demo fixtures."""
        return self.inventory["primary"]

    def available(self, sku, store="primary"):
        check(
            store in self.inventory and sku in self.inventory[store],
            "Unknown store or SKU.",
        )
        return self.inventory[store][sku] - sum(
            1
            for o in self.orders
            if o["store"] == store
            for u in o["units"]
            if u["sku"] == sku and u["state"] == "Pending"
        )

    def reward_count(self, member, sku):
        ids = (member["id"], *member.get("linked", []))
        return sum(
            unit["reward"] == sku and unit["state"] in ("Pending", "Delivered")
            for order in self.orders
            if order["member_id"] in ids
            for unit in order["units"]
        )

    def quote(
        self,
        mid,
        items,
        method="Card",
        location="Online Store",
        use=False,
        reward="",
        gift=0,
        delivery="Pickup",
        bank=False,
        regular=True,
        qty=1,
        addition=False,
        replacement="",
        store="primary",
        *,
        item_limit=31,
    ):
        check(store in self.stores, "Choose an available store.")
        m = self.members.get(mid)
        account_ids = (mid, *m.get("linked", [])) if m else (mid,)
        pos = location == "Retail Store"
        online = not pos
        active = m and m["status"] == "Active" and regular
        check(
            not mid or (m and m["status"] in ("Active", "Temporary")),
            "Member account is not eligible.",
        )
        check(
            location in ("Retail Store", "Online Store", "Mobile"), "Invalid channel."
        )
        check(regular or not mid, "Business purchases cannot use membership.")
        check(
            method in ("Card", "Cash", "Installments", "COD")
            and (not pos or method != "COD"),
            "Invalid payment method.",
        )
        check(
            delivery in ("Pickup", "Standard", "Express")
            and (not pos or delivery == "Pickup"),
            "Invalid delivery.",
        )
        check(
            active or not (reward or use),
            "Activate membership to use points or rewards.",
        )
        check(
            0 <= gift and 0 < len(items) + bool(reward) <= item_limit and 1 <= qty <= 10,
            "Check quantities.",
        )
        check(
            items or ((pos or addition) and reward),
            "Add regular merchandise to an online order.",
        )
        if replacement:
            original = next(
                (
                    (o, u)
                    for o in self.orders
                    for u in o["units"]
                    if u["id"] == replacement
                ),
                None,
            )
            check(original, "Unknown return reference.")
            order, unit = original
            check(
                unit.get("replacement_requested")
                and unit["state"] == "Returned"
                and order["member_id"] in account_ids
                and order["channel"] == location
                and items
                and unit["sku"] not in items
                and order["params"].get("regular", True) == regular,
                "Use the original account and channel and select a different product.",
            )
            check(
                not any(
                    o.get("replacement") == replacement
                    and any(u["state"] != "Cancelled" for u in o["units"])
                    for o in self.orders
                ),
                "A replacement order already exists for this return.",
            )
        level = m["tier"] if active else 0
        rate = self.levels[level]["rate_bps"] if m else 0
        units = []
        reasons = []
        welcome = bool(
            online
            and active
            and not m["welcome"]
            and not any(
                o["member_id"] in account_ids
                and o.get("active_member")
                and o["channel"] != "Retail Store"
                and any(
                    u["state"] in ("Pending", "Delivered") and not u["reward"]
                    for u in o["units"]
                )
                for o in self.orders
            )
        )
        chosen = []
        info = self.financials()
        remaining = info["remaining"]
        for sku in items:
            p = self.goods[sku]
            price = p.get("online", p["price"]) if online else p["price"]
            if p.get("launch") and self.stamp < p["launch"]:
                check(
                    level == 2
                    and datetime.fromisoformat(self.now())
                    >= datetime.combine(day_of(p["launch"]), datetime.min.time(), ZONE)
                    - timedelta(hours=p["hours"])
                    and p["allowed"]
                    and p.get("launch_channel", "All") in ("All", location),
                    "Early access requires Special Tier and an open launch.",
                )
                used = sum(
                    1
                    for o in self.orders
                    if o["member_id"] in account_ids
                    for u in o["units"]
                    if u.get("launch") == p["launch"]
                    and u["sku"] == sku
                    and u["state"] != "Cancelled"
                )
                check(
                    used + items.count(sku) <= p["limit"],
                    "Launch limit reached across all channels.",
                )
            options = [(0, 99, "List price", None)]
            if p.get("sale"):
                options.append((price * p["sale"] // 100, 1, "Smartphone Week", None))
            for offer in self.discounts:
                scope = offer["scope"]
                target = (
                    self.category_ids.get(p["category"])
                    if scope == "categories"
                    else p["product_id"]
                )
                if (
                    offer["status"] == "Active"
                    and location in offer["channels"]
                    and p["eligible"]
                    and (not offer["start_date"] or offer["start_date"] <= self.stamp)
                    and (not offer["end_date"] or offer["end_date"] >= self.stamp)
                    and (scope == "all" or target in offer["targets"])
                ):
                    amount = (
                        int(Decimal(str(offer["value"])) * price / 100)
                        if offer["type"] == "Percentage"
                        else int(offer["value"])
                    )
                    options.append((min(price, amount), 1, offer["id"], offer))
            if welcome and p["eligible"]:
                options.append((price * 2 // 100, 2, "Welcome", None))
            for c in self.promos:
                if (
                    self.campaign_state(c) == "Active"
                    and c.get("payment", "All") in ("All", method)
                    and active
                    and (
                        c["category"] == p["category"]
                        if c.get("category")
                        else not c["sku"] or c["sku"] == sku
                    )
                    and sku != c.get("exclude")
                    and level >= c["tier"]
                    and c["channel"] in ("All", location)
                    and price >= c["threshold"]
                ):
                    prior = sum(
                        u["promo"] == c["id"] and u["state"] in ("Pending", "Delivered")
                        for o in self.orders
                        if o["member_id"] in account_ids
                        for u in o["units"]
                    )
                    amount = price * c.get("rate_bps", c["pct"] * 100) // 10000
                    if (
                        prior + chosen.count(c["id"]) < c["limit"]
                        and amount <= remaining
                        and amount
                        + sum(x["discount"] for x in units if x["promo"] == c["id"])
                        <= c["budget"] - c["spent"] - c["held"]
                    ):
                        options.append((amount, c["priority"], c["id"], c))
                    else:
                        reasons.append(c["id"] + " declined · budget or member limit")
            discount, _, label, c = min(options, key=lambda x: (-x[0], x[1], x[2]))
            if c and "budget" in c:
                chosen.append(label)
                remaining -= discount
            if len(options) > 2:
                rejected = ", ".join(x[2] for x in options[1:] if x[2] != label)
                reasons.append(
                    label
                    + " selected over "
                    + rejected
                    + " · best permitted price, then priority"
                )
            if c and not c.get("compatible", True):
                reasons.append(p["name"] + " · offer excludes point discounts")
            units.append(
                dict(
                    sku=sku,
                    name=p["name"],
                    price=price,
                    discount=discount,
                    promo=label,
                    promo_name=c["name"] if c else label,
                    promo_version=str(c.get("version", 1) if c else self.rules["version"]),
                    reward="",
                    eligible=p["eligible"],
                    limit=(
                        (price - discount) // 2
                        if p["eligible"] and (not c or c.get("compatible", True))
                        else 0
                    ),
                    launch=p.get("launch", ""),
                    state="Pending",
                    alloc=[],
                    activated=False,
                )
            )
        available = wallet(m)["available"] if active else 0
        if reward:
            r = self.rewards[reward]
            check(
                r["active"]
                and level >= r["tier"]
                and r["start"] <= self.stamp <= r["end"]
                and r["channel"] in ("All", location),
                "Reward unavailable for this level, period or channel.",
            )
            count = self.reward_count(m, reward)
            check(count + qty <= r["limit"], "Reward limit reached.")
            check(available >= qty * r["points"], "The full reward price is required.")
            freight = r.get("pickup" if delivery == "Pickup" else "joint", 0)
            unit_cost = r["cost"] + r.get("packing", 0) + freight
            check(
                qty * unit_cost <= min(remaining, info["catalog_remaining"]),
                "Reward budget exhausted.",
            )
            available -= qty * r["points"]
            for _ in range(qty):
                units.append(
                    dict(
                        sku=reward,
                        name=r["name"],
                        price=0,
                        discount=0,
                        promo="Reward",
                        reward=reward,
                        eligible=False,
                        limit=0,
                        points=r["points"],
                        cost=r["cost"],
                        packing=r.get("packing", 0),
                        logistics=freight,
                        state="Pending",
                        alloc=[],
                        activated=False,
                        offer_version=r["version"],
                    )
                )
        for sku in {u["sku"] for u in units}:
            check(
                self.available(sku, store) >= sum(u["sku"] == sku for u in units),
                "Insufficient stock for " + sku,
            )
        limits = [u["limit"] for u in units]
        points = allocate(min(available, sum(limits)) if use else 0, limits)
        for u, n in zip(units, points):
            if not u["reward"]:
                u["points"] = n
            u["net"] = 0 if u["reward"] else u["price"] - u["discount"] - n
            u["basis"] = u["net"] if u["eligible"] else 0
        check(
            gift <= sum(u["basis"] for u in units),
            "Gift amount exceeds eligible merchandise.",
        )
        gifts = allocate(gift, [u["basis"] for u in units])
        earned = earnings([u["basis"] for u in units], rate)
        for u, n, g in zip(units, earned, gifts):
            u.update(
                earn=n,
                gift=g,
                cash=u["basis"] - g,
                paid=u["net"] - g,
                shipping_base=(
                    u["net"] - g
                    if u["eligible"]
                    or (self.rules["warranty_for_shipping"] and u["sku"] == "WAR-01")
                    else 0
                ),
                extra=(
                    n
                    if active
                    and m["student_until"] >= self.stamp
                    and self.today.month == 9
                    and self.goods[u["sku"]].get("laptop")
                    else 0
                ),
            )
        cash = sum(u["cash"] for u in units)
        shipping_base = sum(u["shipping_base"] for u in units)
        fee = shipping(level, shipping_base, delivery, self.rules["shipping"])
        bank_bonus = bool(
            bank
            and online
            and active
            and method == "Card"
            and cash > 5000
            and not any(
                o["member_id"] in account_ids and o.get("bank") for o in self.orders
            )
        )
        if bank and not bank_bonus:
            reasons.append(
                "Partner bonus unavailable · online partner card above RSD 5.000, once per campaign"
            )
        if use and not sum(points):
            reasons.append("No points available within the unit limits")
        return dict(
            units=units,
            member_id=mid,
            active_member=bool(active),
            replacement=replacement,
            method=method,
            channel=location,
            delivery=delivery,
            fee=fee,
            rate=rate,
            level=level,
            version=self.rules["version"],
            bank=bank_bonus,
            reasons=list(dict.fromkeys(reasons)),
            subtotal=sum(u["price"] for u in units),
            discount=sum(u["discount"] for u in units),
            credit=sum(points),
            reward_points=sum(u["points"] for u in units if u["reward"]),
            total=sum(u["paid"] for u in units) + fee,
            earn=sum(u["earn"] + u["extra"] for u in units),
            basis=sum(u["basis"] for u in units),
            cash=cash,
            shipping_base=shipping_base,
            store=store,
            gift=gift,
            use=use,
            threshold=self.rules["shipping"],
        )

    def reserve(self, key, params, accepted=False, scan="", cashier="TEAM-002", *, item_limit=31):
        if key in self.done:
            check(
                self.done[key]["params"] == params,
                "Conflicting order reference. Review the original.",
            )
            return self.done[key]
        q = self.quote(**params, item_limit=item_limit)
        pos = q["channel"] == "Retail Store"
        m = self.members.get(q["member_id"])
        if pos:
            check(
                self.cashiers.get(cashier) == q["store"],
                "Use a cashier assigned to the selected branch.",
            )
        if pos and m:
            check(
                self.scans.get((scan, key, cashier)) == m["id"],
                "Scan a valid member card first.",
            )
        count = q["credit"] + q["reward_points"]
        check(
            not count or accepted,
            "Confirm the point selection for this quote.",
        )
        check(not count or not m["debt"], "Outstanding debt blocks new spending.")
        oid = key if key.startswith("ORD-2026-") else f"ORD-D{len(self.orders) + 1:04}"
        ttl = 10 if pos else 15 if q["method"] != "COD" else 0
        q.update(
            id=oid,
            key=key,
            params=params,
            date=self.now(),
            payment="Pending",
            reservation="Reserved",
            consent=(
                ("Oral · " + cashier if pos else "Online opt-in")
                if accepted
                else "No points"
            ),
            deadline=self.clock() + ttl * 60 if ttl else 0,
            created=self.clock(),
            revision=1,
            revisions=[],
            cashier=cashier if pos else "",
        )
        if m:
            before = wallet(m)["net"]
        for i, u in enumerate(q["units"]):
            u["id"] = oid + "-" + str(i + 1)
        for u in sorted(q["units"], key=lambda u: not u["reward"]):
            if u["points"]:
                u["alloc"] = spend(m, u["points"], True)
            for c in self.promos:
                if u["promo"] == c["id"]:
                    c["held"] += u["discount"]
        self.orders.insert(0, q)
        self.done[key] = q
        if (
            params.get("bank")
            and m
            and not q["bank"]
            and any(o["member_id"] == m["id"] and o.get("bank") for o in self.orders)
        ):
            self.alarms.append([self.stamp, self.actor, "Repeated partner claim", oid])
        if count:
            self.event(
                m,
                "Reserved",
                0,
                oid,
                f"{count} held · " + q["consent"],
                before,
                channel=q["channel"],
            )
        if q["replacement"]:
            self.log("Replacement order", oid, q["replacement"])
        self.log(
            "Order reserved",
            oid,
            q["consent"]
            + " · "
            + str(count)
            + " pts · "
            + (q["cashier"] or q["channel"]),
        )
        self.check_budgets()
        if m:
            self.notify(m, "Order", oid, "Order recorded · " + oid)
        if m:
            self.refresh(m)
        return q

    def debit(self, o, u):
        if u.get("debited") or not u["points"]:
            return
        m = self.members[o["member_id"]]
        before = wallet(m)["net"]
        release(m, u["alloc"], self.stamp, True)
        u["debited"] = True
        self.event(
            m,
            "Reward" if u["reward"] else "Discount",
            -u["points"],
            u["id"],
            u["name"],
            before,
            u["alloc"],
            o["channel"],
            u["reward"],
            version=o["version"],
        )

    def pay(self, o):
        if o["payment"] == "Captured":
            return
        check(o["reservation"] in ("Reserved", "Checking"), "Reservation is closed.")
        if o["channel"] == "Retail Store" and o["member_id"]:
            m = self.members[o["member_id"]]
            level = m["tier"] if m["status"] == "Active" else 0
            o["version"] = self.rules["version"]
            o["rate"] = self.levels[level]["rate_bps"]
            o["level"] = level
            active = [u for u in o["units"] if u["state"] == "Pending"]
            for u, n in zip(active, earnings([u["basis"] for u in active], o["rate"])):
                u.update(earn=n, extra=n if u["extra"] else 0)
            o["earn"] = sum(u["earn"] + u["extra"] for u in active)
        o.update(
            payment="Captured",
            reservation="Confirmed",
            paid_at=self.now(),
            captured=o["total"],
        )
        if o["channel"] != "Retail Store" and o["method"] != "COD":
            for u in o["units"]:
                if u["state"] == "Pending":
                    self.debit(o, u)
        self.log("Payment captured", o["id"], o["method"])

    def activate(self, m, u, o):
        if (
            u.get("sync_pending")
            or u["activated"]
            or m["status"] != "Active"
            or u["state"] != "Delivered"
        ):
            return
        self.grant(
            m,
            u["earn"],
            "Purchase",
            u["id"],
            channel=o["channel"],
            version=o["version"],
        )
        self.grant(
            m,
            u["extra"],
            "Student laptop",
            u["id"],
            channel=o["channel"],
            version=o["version"],
        )
        u["activated"] = True

    def deliver(self, o, uid):
        u = next(u for u in o["units"] if u["id"] == uid)
        if u["state"] in ("Delivered", "Returned"):
            return
        check(
            u["state"] == "Pending" and o["payment"] == "Captured",
            "Confirm payment before delivery and fiscalization.",
        )
        self.debit(o, u)
        self.inventory[o["store"]][u["sku"]] -= 1
        u.update(state="Delivered", delivered=self.now(), receipt="F-" + uid)
        if u["reward"]:
            self.cost += reward_expense(u)
        for c in self.promos:
            if c["id"] == u["promo"]:
                c["held"] -= u["discount"]
                c["spent"] += u["discount"]
                self.cost += u["discount"]
        m = self.members.get(o["member_id"])
        if m:
            if (
                not u["reward"]
                and o["channel"] != "Retail Store"
                and o["active_member"]
            ):
                m["welcome"] = True
            if u.get("sync_pending"):
                self.queue_sync(o, u)
            else:
                self.activate(m, u, o)
            if (
                o["bank"]
                and sum(x["cash"] for x in o["units"] if x["state"] == "Delivered")
                > 5000
            ):
                self.grant(m, 1000, "Partner", o["id"])
            self.refresh(m, "Realized purchase")
            self.notify(m, "Receipt", uid, u["receipt"] + " · " + u["name"])
            if not u["reward"]:
                for channel in ("Email", "SMS", "Push"):
                    self.notify(
                        m, "Review reminders", uid, "Review " + u["name"], channel, True
                    )
        if not any(x["state"] == "Pending" for x in o["units"]):
            o["reservation"] = "Settled"
        self.log("Fiscal receipt issued", uid, u["receipt"])
        self.check_budgets()

    def tick(self):
        for uid, job in self.pending_sync.items():
            if job["done"]:
                continue
            age = (self.clock() - job["started"]) / 60
            job["checks"] = sum(age >= v for v in (0, 1, 5, 15, 30)) + int(
                max(0, age - 30) // 60
            )
            if age >= 30 and not job["escalated"]:
                job["escalated"] = True
                self.log(
                    "Escalated to IT",
                    uid,
                    "Receipt waiting for synchronization",
                    "System",
                )
            if job["checks"] >= 2 and not job.get("outage", True):
                self.retry_sync(uid)
        for o in self.orders:
            if o["reservation"] == "Checking":
                age = (self.clock() - o["unknown"]) / 60
                if age >= 30 and not o.get("escalated"):
                    o["escalated"] = True
                    self.log("Escalated to IT", o["id"], "Points remain blocked")
                o["checks"] = sum(age >= v for v in (0, 1, 5, 15, 30)) + int(
                    max(0, age - 30) // 60
                )
            elif (
                o["reservation"] == "Reserved"
                and o["deadline"]
                and self.clock() >= o["deadline"]
            ):
                self.cancel(o, reason="Expired")
            if (
                any(u["state"] == "Pending" for u in o["units"])
                and (self.today - day_of(o["date"])).days >= 14
                and not o.get("late")
            ):
                o["late"] = True
                self.log("Shipment escalation", o["id"], "Check before release")

    def undo(self, o, u, reason):
        if not u["points"]:
            return
        m = self.owner(o["member_id"])
        before = wallet(m)["net"]
        n = release(m, u["alloc"], self.stamp, restoring=u.get("debited", False))
        self.event(
            m,
            "Restored" if u.get("debited") else "Released",
            wallet(m)["net"] - before,
            u["id"],
            f"{reason} · {n} valid points",
            before,
            u["alloc"],
            o["channel"],
            u["reward"],
        )

    def cancel(self, o, uid="", reason="Cancelled", consent=False, merchant=False):
        check(
            o["reservation"] != "Checking" or (not uid and reason == "Failed"),
            "Resolve the unknown payment first.",
        )
        selected = [
            u
            for u in o["units"]
            if u["state"] == "Pending" and (not uid or u["id"] == uid)
        ]
        check(selected, "No open units.")
        keep = [
            u
            for u in o["units"]
            if u not in selected and u["state"] in ("Pending", "Delivered")
        ]
        if not any(not u["reward"] for u in keep):
            selected.extend(u for u in keep if u["reward"] and u["state"] == "Pending")
            keep = [u for u in keep if u not in selected]
        fee = o["fee"]
        if not merchant and not any(
            u.get("sent") or u.get("delivered") for u in o["units"]
        ):
            fee = (
                shipping(
                    o["level"],
                    sum(u["shipping_base"] for u in keep),
                    o["delivery"],
                    o["threshold"],
                )
                if keep
                else 0
            )
        if keep and not merchant:
            check(consent, "Accept the revised order and delivery fee first.")
        o["revisions"].append(
            dict(
                time=self.now(),
                revision=o["revision"],
                total=o["total"],
                units=[
                    (u["id"], u["state"], u["earn"], u["points"]) for u in o["units"]
                ],
            )
        )
        for u in selected:
            u["state"] = "Cancelled"
            self.undo(o, u, reason)
            for c in self.promos:
                if c["id"] == u["promo"]:
                    c["held"] -= u["discount"]
        pending = [u for u in keep if u["state"] == "Pending"]
        total = sum(u["basis"] for u in keep) * o["rate"] // 10000
        activated = sum(u["earn"] for u in keep if u["state"] == "Delivered")
        o["rounding"] = max(0, activated - total)
        bases = [u["basis"] for u in pending]
        # Section 4.2 redistributes the remaining pool by pending basis after cancellation.
        revised = allocate(max(0, total - activated), bases)
        for u, n in zip(pending, revised):
            u["earn"] = n
            if u["extra"]:
                u["extra"] = n
        o.update(
            fee=fee,
            revision=o["revision"] + 1,
            total=sum(u["paid"] for u in keep) + fee,
        )
        if not pending:
            o["reservation"] = "Settled" if keep else "Cancelled"
            if not keep:
                o["payment"] = "Voided"
        for key in ("cash", "shipping_base", "basis", "gift", "discount", "price"):
            o["subtotal" if key == "price" else key] = sum(u[key] for u in keep)
        o["credit"] = sum(u["points"] for u in keep if not u["reward"])
        o["reward_points"] = sum(u["points"] for u in keep if u["reward"])
        o["earn"] = sum(u["earn"] + u["extra"] for u in keep)
        if not keep:
            o["fee"] = o["total"] = 0
        if o["bank"] and o["cash"] <= 5000:
            o["bank"] = False
            self.revoke(self.members[o["member_id"]], o["id"], "Partner")
        if o.get("captured") is not None:
            o["adjustment"] = o["captured"] - o["total"]
            self.log(
                "Payment adjustment",
                o["id"],
                str(o["adjustment"]) + " RSD cumulative credit",
            )
        self.log(reason, o["id"], f"{len(selected)} units · delivery RSD {fee}")
        if o["member_id"]:
            self.refresh(self.members[o["member_id"]])

    def refund(self, o, u, reason, restock=True):
        check(
            o["payment"] == "Captured"
            and any(unit is u for unit in o["units"])
            and u["state"] == "Delivered"
            and reason.strip()
            and 0
            <= u["paid"]
            <= o["captured"]
            - sum(row["cash"] for row in self.refunds if row["order"] == o["id"]),
            "Choose a delivered unit and enter a reason.",
        )
        in_window = (self.today - day_of(u["delivered"])).days <= 30
        u.update(state="Returned", returned=self.now(), reason=reason)
        if restock:
            self.inventory[o["store"]][u["sku"]] += 1
        m = self.owner(o["member_id"])
        if m and in_window and m["status"] not in ("Anonymized", "Deactivated"):
            self.undo(o, u, "Return")
            for source in ("Purchase", "Student laptop", "Review"):
                self.revoke(m, u["id"], source)
            for review in self.reviews:
                if review["unit"] == u["id"] and review["awarded"]:
                    review["reversed"] = True
            if (
                o["bank"]
                and sum(
                    i["cash"]
                    for i in o["units"]
                    if i["state"] in ("Pending", "Delivered")
                )
                <= 5000
            ):
                self.revoke(m, o["id"], "Partner")
                o["bank"] = False
            if any(x["promo"] == "Welcome" for x in o["units"]) and all(
                x["state"] in ("Cancelled", "Returned") for x in o["units"]
            ):
                m["welcome"] = False
        if m:
            self.refresh(m, "Accepted return")
        self.refunds.insert(
            0,
            dict(
                id="RET-" + u["id"],
                original=u["delivered"],
                date=self.now(),
                unit=u["id"],
                order=o["id"],
                reason=reason,
                cash=u["paid"],
                gift=u["gift"],
                window=in_window,
            ),
        )
        if (
            m
            and sum(
                r["order"]
                in {
                    order["id"]
                    for order in self.orders
                    if order["member_id"] == m["id"]
                }
                for r in self.refunds
            )
            == 3
        ):
            self.alarms.append([self.stamp, self.actor, "Repeated returns", m["id"]])
        self.log("Return accepted", u["id"], reason)

    def review(self, m, u, text, rating, rewarded, accepted):
        check(
            m["status"] == "Active" and text.strip() and 1 <= rating <= 5,
            "Enter a valid review.",
        )
        check(
            any(
                self.owner(o["member_id"]) is m and u in o["units"] for o in self.orders
            ),
            "Purchase does not belong to this member.",
        )
        check(
            u["state"] == "Delivered" and not u["reward"],
            "Select a realized merchandise purchase.",
        )
        bonus = min(100, u["cash"] // 100) if rewarded else 0
        if rewarded:
            check(
                accepted and bonus and self.reviewable(m, u),
                "Accept the bonus terms for an eligible purchase.",
            )
            check(
                not any(
                    r["rewarded"]
                    and r["sku"] == u["sku"]
                    and r["order"] == u["id"].rsplit("-", 1)[0]
                    for r in self.reviews
                ),
                "One rewarded review per receipt and SKU.",
            )
        due = self.today
        for _ in range(3):
            due += timedelta(days=1)
            while due.weekday() > 4:
                due += timedelta(days=1)
        rid = f"REV-{len(self.reviews) + 1}"
        self.reviews.insert(
            0,
            dict(
                id=rid,
                due=due.isoformat(),
                member=m["id"],
                sku=u["sku"],
                unit=u["id"],
                order=u["id"].rsplit("-", 1)[0],
                text=text,
                rating=rating,
                bonus=bonus,
                awarded=0,
                rewarded=rewarded,
                accepted=self.now() if rewarded else "",
                version=self.rules["version"],
                date=self.stamp,
                status="In review",
                history=[text],
            ),
        )
        self.log("Review submitted", rid, m["id"])

    def reviewable(self, m, u, submitted=None):
        return (
            u["state"] == "Delivered"
            and not u["reward"]
            and ((submitted or self.today) - day_of(u["delivered"])).days <= 30
            and not any(
                self.owner(r["member"]) is m
                and r["sku"] == u["sku"]
                and r.get("award_date")
                and shift(day_of(r["award_date"]), 12) > self.today
                for r in self.reviews
            )
        )

    def moderate(self, r, decision, reason):
        check(
            reason.strip() and decision in ("Approved", "Rejected", "Removed"),
            "Record a moderation reason.",
        )
        m = self.owner(r["member"])
        u = next(u for o in self.orders for u in o["units"] if u["id"] == r["unit"])
        check(r["status"] != "Removed", "Review already removed.")
        if decision == "Approved" and r["rewarded"] and not r["awarded"]:
            check(
                m["status"] == "Active"
                and self.reviewable(m, u, day_of(r["date"]))
                and r["bonus"] == min(100, u["cash"] // 100),
                "Bonus no longer eligible. Reject or request new terms.",
            )
            self.grant(m, r["bonus"], "Review", u["id"])
            r.update(awarded=r["bonus"], award_date=self.stamp)
        if decision == "Removed" and r["awarded"]:
            self.revoke(m, u["id"], "Review")
            r["reversed"] = True
        r["status"] = decision
        r["history"].append(self.now() + " · " + decision + " · " + reason)
        self.log("Review " + decision, r["id"], reason)

    def transactions(self):
        records = []
        for o in self.orders:
            units = [u for u in o["units"] if u["state"] != "Cancelled"] or o["units"]
            kept = [u for u in units if u["state"] == "Delivered"]
            returned = [u for u in units if u["state"] == "Returned"]
            pending = any(u["state"] == "Pending" for u in units)
            credit_points = sum(u["points"] for u in units if not u["reward"])
            status = (
                "Voided"
                if o["payment"] == "Voided"
                else "Pending"
                if pending
                else "Completed"
                if kept
                else "Refunded"
            )
            m = self.members.get(o["member_id"])
            records.append(
                dict(
                    id=o["id"].replace("ORD-", "TXN-"),
                    reference=o["id"],
                    date=o["date"],
                    customer=m["display_name"] if m else "Guest checkout",
                    member_id=o["member_id"],
                    payment_method=o["method"],
                    channel=o["channel"],
                    store=o["store"],
                    store_name=self.stores[o["store"]],
                    status=status,
                    subtotal_rsd=sum(u["price"] for u in units),
                    promotion_name=", ".join(
                        sorted({u["promo_name"] for u in units if u["discount"]})
                    ),
                    promotion_discount_rsd=sum(u["discount"] for u in units),
                    loyalty_points_used=credit_points,
                    loyalty_credit_rsd=credit_points,
                    point_value_rsd=1,
                    reward_points=sum(u["points"] for u in units if u["reward"]),
                    gift_rsd=sum(u["gift"] for u in units),
                    delivery_rsd=o["fee"],
                    amount_rsd=sum(u["paid"] for u in units) + o["fee"],
                    refunded_rsd=sum(u["paid"] for u in returned),
                    refunded_at=max((u["returned"] for u in returned), default=""),
                    refund_reason=", ".join(u["reason"] for u in returned),
                    items=[
                        dict(
                            name=u["name"],
                            sku=u["sku"],
                            quantity=1,
                            unit_price_rsd=u["price"],
                            net=u["net"],
                            receipt=u.get("receipt", ""),
                            points=u["points"],
                            state=u["state"],
                        )
                        for u in units
                    ],
                )
            )
        return records + self.legacy

    def sales(self):
        rows = []
        for o, t in zip(self.orders, self.transactions()):
            for day in sorted(
                {
                    u["delivered"][:10]
                    for u in o["units"]
                    if u["state"] == "Delivered" and not u["reward"]
                }
            ):
                units = [
                    u
                    for u in o["units"]
                    if u["state"] == "Delivered"
                    and not u["reward"]
                    and u["delivered"][:10] == day
                ]
                rows.append(
                    dict(
                        t,
                        status="Completed",
                        date=units[0]["delivered"],
                        amount_rsd=sum(u["net"] for u in units),
                        refunded_rsd=0,
                        subtotal_rsd=sum(u["price"] for u in units),
                        promotion_discount_rsd=sum(u["discount"] for u in units),
                        loyalty_credit_rsd=sum(u["points"] for u in units),
                        loyalty_points_used=sum(u["points"] for u in units),
                        items=[
                            dict(
                                name=u["name"],
                                sku=u["sku"],
                                quantity=1,
                                unit_price_rsd=u["net"],
                            )
                            for u in units
                        ],
                    )
                )
        for t in self.legacy:
            if t["status"] == "Completed":
                rows.append(
                    dict(t, amount_rsd=max(0, t["amount_rsd"] - t["refunded_rsd"]))
                )
        return rows

    def catalog(self, rows, store="primary"):
        stock = self.inventory[store]
        return [
            dict(
                p,
                stock=stock.get(p["sku"], p["stock"]),
                reserved=(
                    stock.get(p["sku"], 0) - self.available(p["sku"], store)
                    if p["sku"] in stock
                    else 0
                ),
            )
            for p in rows
        ]

    def public_members(self):
        return [
            dict(
                wallet(m),
                **{
                    k: m[k]
                    for k in (
                        "id",
                        "display_name",
                        "created",
                        "membership_level",
                        "points_balance",
                        "status",
                        "channel",
                        "spend",
                        "level",
                    )
                },
            )
            for m in self.members.values()
        ]
