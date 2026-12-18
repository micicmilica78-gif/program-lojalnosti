"""Business controls and reporting over the current in-memory demo."""

from collections import Counter, defaultdict


def reward_expense(unit):
    return unit.get("cost", 0) + unit.get("packing", 0) + unit.get("logistics", 0)


class ProgramReports:
    def campaign_state(self, c):
        if c["status"] != "Approved":
            return c["status"]
        if self.stamp < c["start"]:
            return "Scheduled"
        if self.stamp > c["end"] or c["spent"] >= c["budget"]:
            return "Ended"
        if c["spent"] + c["held"] >= c["budget"]:
            return "Fully reserved"
        return "Active"

    def financials(self):
        holds = realized = 0
        for o in self.orders:
            for u in o["units"]:
                if not u["reward"]:
                    continue
                if u["state"] == "Pending":
                    holds += reward_expense(u)
                if u["state"] in ("Delivered", "Returned"):
                    realized += reward_expense(u)
        campaigns = sum(c["held"] for c in self.promos)
        available = self.budget - self.cost - holds - campaigns
        return dict(
            held=holds + campaigns,
            catalog_held=holds,
            catalog_spent=realized,
            remaining=available,
            catalog_remaining=self.catalog_budget - holds - realized,
        )

    def check_budgets(self):
        info = self.financials()
        for ref, value, cap in [
            ("Program", self.cost + info["held"], self.budget),
            (
                "Catalog",
                info["catalog_spent"] + info["catalog_held"],
                self.catalog_budget,
            ),
            *((c["id"], c["spent"] + c["held"], c["budget"]) for c in self.promos),
        ]:
            for pct in (80, 100):
                key = (ref, pct)
                if value * 100 < cap * pct:
                    self.budget_warnings.discard(key)
                elif key not in self.budget_warnings:
                    self.budget_warnings.add(key)
                    self.log(
                        "Finance alert",
                        ref,
                        f"{pct}% reached · RSD {value} of {cap}",
                        "System",
                    )
                    self.alarms.append(
                        [self.stamp, "Finance", f"{pct}% budget reached", ref]
                    )

    def queue_sync(self, order, unit):
        uid = unit["id"]
        if uid in self.pending_sync:
            return
        self.pending_sync[uid] = dict(
            order=order["id"],
            started=self.clock(),
            outage=not unit.get("reconnect"),
            checks=1,
            escalated=False,
            done=False,
        )
        self.log("Receipt awaiting points", uid, unit["receipt"])

    def retry_sync(self, uid):
        pending = self.pending_sync[uid]
        if pending["done"]:
            return
        o = next(o for o in self.orders if o["id"] == pending["order"])
        u = next(u for u in o["units"] if u["id"] == uid)
        m = self.members[o["member_id"]]
        u["sync_pending"] = False
        self.activate(m, u, o)
        self.refresh(m, "Receipt synchronized")
        pending.update(done=True, resolved=self.now())
        self.log("Receipt synchronized", uid, u["receipt"])

    def reconcile(self):
        issues = []
        events = Counter(
            (e["purchase_id"], e["reason"])
            for e in self.events
            if e["type"] == "Issued"
        )
        held = Counter()
        receipts = set()
        for o in self.orders:
            if o["reservation"] == "Checking":
                issues.append([o["id"], "Unresolved payment"])
            for u in o["units"]:
                if u["state"] == "Pending" and not u.get("debited"):
                    for a in u["alloc"]:
                        held[a["grant"]] += a["qty"]
                if u["state"] not in ("Delivered", "Returned"):
                    continue
                receipt = u.get("receipt")
                if not receipt or receipt in receipts:
                    issues.append([u["id"], "Missing or duplicate fiscal receipt"])
                receipts.add(receipt)
                if (
                    u["state"] == "Delivered"
                    and u["earn"]
                    and self.members[o["member_id"]]["status"] == "Active"
                    and events[u["id"], "Purchase"] != 1
                ):
                    issues.append([u["id"], "Missing or duplicate purchase award"])
        for m in self.members.values():
            for g in m["grants"]:
                if held[g["id"]] != g["held"] or min(g["held"], g["left"]) < 0:
                    issues.append([g["id"], "Point reservation discrepancy"])
        for store, stock in self.inventory.items():
            for sku in stock:
                if self.available(sku, store) < 0:
                    issues.append([store + " · " + sku, "Stock below active holds"])
        return issues

    def outcomes(self):
        groups = defaultdict(Counter)
        for o in self.orders:
            if not o["member_id"]:
                continue
            bucket = groups[o["member_id"], self.levels[o["level"]]["name"]]
            for u in o["units"]:
                if u["state"] != "Delivered":
                    continue
                bucket["sales"] += u["basis"]
                bucket["discounts"] += u["discount"] + (
                    0 if u["reward"] else u["points"]
                )
                if u["reward"]:
                    for k in ("cost", "packing", "logistics"):
                        bucket[k] += u.get(k, 0)
                    bucket["rewards"] += 1
                    bucket["joint"] += int(o["channel"] != "Retail Store")
            if (
                not o["fee"]
                and o["delivery"] != "Pickup"
                and any(u["state"] == "Delivered" for u in o["units"])
            ):
                bucket["free"] += 1
        return [
            [
                mid,
                level,
                b["sales"],
                b["discounts"],
                b["rewards"],
                b["joint"],
                b["cost"],
                b["packing"],
                b["logistics"],
                b["free"],
            ]
            for (mid, level), b in groups.items()
        ]

    def membership_months(self, mode="none"):
        months = defaultdict(Counter)
        for m in self.members.values():
            months[m["created"][:7]][m["channel"]] += 1
            if m.get("ended"):
                months[m["ended"][:7]]["closed"] += 1
        total = 0
        rows = []
        start = min(months, default=self.stamp[:7])
        for year in range(int(start[:4]), self.today.year + 1):
            for number in range(1, 13):
                month = f"{year:04}-{number:02}"
                if start <= month <= self.stamp[:7]:
                    months[month]
        for month, counts in sorted(months.items()):
            added = sum(counts.values()) - counts["closed"]
            net = added - counts["closed"]
            total += net
            rows.append(
                dict(
                    month=month,
                    added=added,
                    closed=counts["closed"],
                    net=net,
                    total=total,
                    online=counts["Online Store"],
                    mobile=counts["Mobile"],
                    store=counts["Retail Store"],
                )
            )
        cutoff = {
            "mom": self.stamp[:7],
            "yoy": self.stamp[:4],
            "qoq": f"{self.today.year}-{1 + (self.today.month - 1) // 3 * 3:02}",
        }.get(mode, "")
        return [row for row in rows if row["month"] >= cutoff]

    def extract(self, start, end, channel, level, finance=False):
        """Aggregate delivered units only. Never serialize customer or receipt data."""
        buckets = defaultdict(Counter)
        for o in self.orders:
            tier = self.levels[o["level"]]["name"] if o["member_id"] else "Non-member"
            if channel not in ("All", o["channel"]) or level not in ("All", tier):
                continue
            for u in o["units"]:
                if u["state"] != "Delivered" or not start <= u["delivered"][:10] <= end:
                    continue
                p = self.goods[u["sku"]]
                group = (
                    u["delivered"][:7],
                    o["store"],
                    o["channel"],
                    tier,
                    p["category"],
                    u["sku"],
                    u.get("promo") or "Reward",
                    o["version"],
                )
                values = buckets[group]
                values["units"] += 1
                values["sales_rsd"] += u["net"]
                values["promotion_rsd"] += u["discount"]
                values["reward_points" if u["reward"] else "discount_points"] += u[
                    "points"
                ]
                if u["reward"]:
                    values["rewards"] += 1
                    values["joint_shipments"] += int(o["delivery"] != "Pickup")
                    if finance:
                        for k in ("cost", "packing", "logistics"):
                            values[k + "_rsd"] += u.get(k, 0)
                elif u.get("activated"):
                    values["purchase_points"] += u["earn"]
                    values["student_points"] += u["extra"]
        keys = (
            "month",
            "store",
            "channel",
            "tier",
            "category",
            "sku",
            "promotion",
            "rule_version",
        )
        return [
            dict(zip(keys, group), **values)
            for group, values in sorted(buckets.items())
        ]

    def reward_summary(self):
        rows = []
        for sku, offer in self.rewards.items():
            used = [
                (o, u)
                for o in self.orders
                for u in o["units"]
                if u["reward"] == sku and u["state"] == "Delivered"
            ]
            pts = sum(u["points"] for o, u in used)
            joint = sum(o["delivery"] != "Pickup" for o, u in used)
            delivery = sum(
                u.get("logistics", 0) for o, u in used if o["delivery"] != "Pickup"
            )
            pickup = sum(
                u.get("logistics", 0) for o, u in used if o["delivery"] == "Pickup"
            )
            rows.append(
                [
                    offer["name"],
                    sku,
                    sum(self.available(sku, store) for store in self.stores),
                    len(used),
                    pts,
                    f"{100 * joint / len(used):.1f}%" if used else "—",
                    sum(reward_expense(u) for o, u in used),
                    delivery,
                    pickup,
                ]
            )
        return rows
