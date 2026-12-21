"""Load a consistent program and commit its changes under one InnoDB row lock."""

import json
from datetime import datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.dialects.mysql import insert

import membership_store
import models
import normalized_catalog
import offers_store
import operations_store
import relational_sections
import sales_store
from database import TABLES
from loyalty import Program, member, wallet
from orm import add, projection, rows
from records import References, fields, project, stamp, update


def dump(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        default=lambda x: (
            sorted(x)
            if isinstance(x, set)
            else float(x) if isinstance(x, Decimal) else x.isoformat()
        ),
    )


def local(value):
    return datetime.fromisoformat(value).replace(tzinfo=None) if value else None


# These are computed for the request or have their own relational tables.
EXTERNAL = set(
    "today minutes members events orders done stores inventory cashiers rewards goods category_ids actor operator_id active_id legacy products categories locations staff roles staff_activity".split()
)

MEMBER_COLUMNS = set(
    "display_name created status email phone dob tier level membership_level points_balance spend expected".split()
)
PRODUCT_COLUMNS = set("name product_id price eligible category online laptop".split())
ORDER_COLUMNS = set("id key member_id".split())
UNIT_COLUMNS = set("id sku state paid basis".split())


def packed(value, columns):
    return dump({k: v for k, v in value.items() if k not in columns})


class ProgramStore:
    def __init__(self, db, admin_id):
        self.db = db
        self.c = db.session
        self.admin_id = admin_id
        self.ids = {}
        self.orders = {}
        self.rewards = {}
        self.by_id = {}
        self.units = {}
        self.old = {}
        self.rules = {}
        self.stock = {}
        self.products = {}

    def data_rows(self, table):
        rows = self.db.list(table)
        kind = {
            "Members": "members",
            "Products": "products",
            "Transactions": "transactions",
            "Order_Units": "transaction_items",
            "Points_Ledger": "points_ledger",
            "Rewards": "rewards",
        }[table]
        key = TABLES[table][0]
        values = self.values[kind]
        for row in rows:
            value = values.get(row[key])
            row["program_data"] = dump(value) if value is not None else None
        return rows

    def projections(self, d):
        c = self.c
        ref = self.ref
        rewards = {}
        for r in rows(
            c,
            offers_store.reward_projection(models.Reward).where(
                models.Reward.sku.is_not(None), models.Reward.offer_version.is_not(None)
            ),
        ):
            data = offers_store.reward_match(
                r, membership_store.bools(project(r, offers_store.REWARD), "active")
            )
            data.update(
                match_sku=r["matching_sku"] or "",
                name=r["reward_name"],
                points=r["points_required"],
                tier=ref.level(r["membership_tier_id"]),
                start=stamp(r["valid_from"]),
                end=stamp(r["valid_to"]),
            )
            rewards[r["reward_id"]] = data
        products = {
            r["product_id"]: membership_store.bools(
                project(r, offers_store.PRODUCT), "allowed"
            )
            for r in rows(c, projection(models.Product))
            if r["sale_percent"] is not None
        }
        return dict(
            members=membership_store.members(ref, d),
            products=products,
            rewards=rewards,
            transaction_items=sales_store.items(ref, d),
            transactions=sales_store.orders(ref),
            points_ledger=membership_store.ledger(ref),
        )

    @staticmethod
    def snapshot(key, value):
        return dump(list(value.items()) if key == "scans" else value)

    def load(self):
        d = Program()
        settings = rows(
            self.c,
            projection(models.ProgramSettings)
            .where(models.ProgramSettings.id == 1)
            .with_for_update(),
        )[0]
        self.config = {"day": stamp(settings["business_day"])}
        ref = self.ref = References(self.c)
        for name, field in dict(
            budget="program_budget",
            catalog_budget="rewards_budget",
            cost="spent_rsd",
            secret="signing_secret",
        ).items():
            if settings[field] is not None:
                setattr(d, name, settings[field])
        d.levels = relational_sections.load(self.c, "levels")
        d.refunds = relational_sections.load(self.c, "refunds")
        offers_store.preferences(self.c, d, settings)
        offers_store.load_versions(ref, d, settings)
        operations_store.load(ref, d)
        sales_store.load_quotes(ref, d)
        ref.saved_quotes = set(d.drafts)
        self.values = self.projections(d)
        operations_store.load_reviews(ref, d)
        self.old = {
            k: self.snapshot(k, v) for k, v in vars(d).items() if k not in EXTERNAL
        }
        d.operator_id = self.admin_id
        self.tiers = self.db.list("Membership_Tiers")
        if len(self.tiers) != 3:
            raise ValueError("Initialize the three tiers first")
        for rule in self.db.list("Calculation_Rules"):
            self.rules[rule["membership_tier_id"]] = rule
        self.tier_index = {}
        for i, t in enumerate(self.tiers):
            tid = t["membership_tier_id"]
            self.tier_index[tid] = i
            d.levels[i].update(
                name=t["tier_name"],
                spend_threshold_rsd=t["minimum_spend"],
                rate_bps=int(self.rules[tid]["points_per_unit"] * 10000),
            )
        self.catalog(d)
        self.accounts(d)
        self.receipts(d)
        for m in d.members.values():
            m["spend"] = d.volume(m)
            m["expected"] = (
                0
                if m["status"] in ("Anonymized", "Deactivated")
                else sum(
                    u["earn"] + u.get("extra", 0)
                    for o in d.orders
                    if o["member_id"] == m["id"]
                    for u in o["units"]
                    if u["state"] == "Pending"
                    or (u["state"] == "Delivered" and not u.get("activated"))
                )
            )
        self.event_count = len(d.events)
        self.refund_count = len(d.refunds)
        d.active_id = next(iter(d.members), "")
        if self.config.get("day") != d.stamp:
            d.daily()
        else:
            for mid, m in d.members.items():
                if not self.members[mid]["program_data"]:
                    d.refresh(m, "Imported history")
        d.tick()
        return d

    def catalog(self, d):
        self.channels = {
            r["sales_channel_id"]: r for r in self.db.list("Sales_Channels")
        }
        self.branch = {}
        self.online = {}
        d.locations = []
        d.stores = {}
        d.inventory = {}
        for cid, ch in self.channels.items():
            kind = ch["channel_type"]
            if kind != "Store":
                self.online[kind] = cid
                continue
            key = f"store-{cid}" if self.branch else "primary"
            self.branch[key] = cid
            d.stores[key] = ch["channel_name"]
            d.inventory[key] = {}
            d.locations.append(
                dict(
                    key=key,
                    name=ch["channel_name"],
                    address=ch["sales_channel_address"] or "",
                    city="",
                    country="Serbia",
                    role="Primary branch" if key == "primary" else "Branch",
                    schematic_x=20 + len(d.locations) * 18 % 65,
                    schematic_y=45 + len(d.locations) * 15 % 42,
                )
            )
        primary = d.locations[0]
        business = d.preferences.setdefault("business", {})
        business.update(branch_name=primary["name"], branch_address=primary["address"])
        primary["city"] = business.get("branch_city", "")
        d.cashiers = {f"ADMIN-{self.admin_id}-{k}": k for k in d.stores}
        d.categories = [
            dict(
                id=str(r["category_id"]),
                name=r["name"],
                icon=r["icon"],
                status=r["status"],
                description=r["description"],
            )
            for r in self.db.list("Product_Categories")
        ]
        d.category_ids = {r["name"]: r["id"] for r in d.categories}
        d.products = []
        for row in self.data_rows("Products"):
            sku = row["sku"]
            self.products[sku] = row
            for inv in d.inventory.values():
                inv[sku] = 0
            p = dict(
                id=row["product_id"],
                name=row["name"],
                sku=sku,
                brand=row["brand"],
                category=row["category"],
                price=row["price"],
                stock=0,
                status=row["status"],
                unit_id="unit",
                online_price=row["online_price"],
                eligible=bool(row["eligible"]),
            )
            d.products.append(p)
            if p["status"] == "Active":
                goods = json.loads(row["program_data"] or "{}")
                goods.update(
                    name=p["name"],
                    product_id=str(p["id"]),
                    price=p["price"],
                    eligible=p["eligible"],
                    category=p["category"],
                    sale=goods.get("sale", 0),
                    laptop=p["category"] == "Laptops & Computers",
                    online=p["online_price"],
                )
                d.goods[sku] = goods
        keys = {v: k for k, v in self.branch.items()}
        for row in self.db.list("Stock"):
            cid, sku = row["sales_channel_id"], row["sku"]
            if cid not in keys:
                continue
            d.inventory[keys[cid]][sku] = self.stock[cid, sku] = row["quantity"]
        for r in self.data_rows("Rewards"):
            if r["sku"] and r["program_data"]:
                self.rewards[r["sku"]] = r
                d.rewards[r["sku"]] = json.loads(r["program_data"])
        d.staff = [
            dict(
                id=f"ADMIN-{r['admin_id']}",
                name=r["admin_first_name"] + " " + r["admin_last_name"],
                role="IT Administrator",
                email=r["admin_email"],
                status="Active" if r["username"] else "Inactive",
                store_name=d.stores["primary"],
                store_id="primary",
            )
            for r in rows(
                self.c,
                sa.select(
                    models.Administrator.admin_id,
                    models.Administrator.admin_first_name,
                    models.Administrator.admin_last_name,
                    models.Administrator.admin_email,
                    models.Administrator.username,
                ),
            )
        ]
        staff = models.Staff
        for r in rows(
            self.c,
            sa.select(
                staff.staff_id,
                staff.first_name,
                staff.last_name,
                staff.email,
                staff.status,
                models.StaffRole.role_name,
                staff.sales_channel_id,
            )
            .join(staff.role)
            .order_by(staff.staff_id),
        ):
            store_key = next(
                (k for k, cid in self.branch.items() if cid == r["sales_channel_id"]),
                "primary",
            )
            d.staff.append(
                dict(
                    id=f"STAFF-{r['staff_id']}",
                    name=r["first_name"] + " " + r["last_name"],
                    role=r["role_name"],
                    email=r["email"],
                    status=r["status"],
                    store_name=d.stores.get(store_key, ""),
                    store_id=store_key,
                )
            )

    def accounts(self, d):
        balances = {}
        self.members = {}
        for row in self.data_rows("Members"):
            pk = row["member_id"]
            i = self.tier_index[row["membership_tier_id"]]
            if row["program_data"]:
                m = json.loads(row["program_data"])
                m.update(
                    display_name=row["member_first_name"]
                    + " "
                    + row["member_last_name"],
                    created=str(row["join_date"]),
                    email=row["member_email"],
                    phone=row["member_phone"] or "",
                    dob=str(row["date_of_birth"] or ""),
                    tier=i,
                    level=d.levels[i]["name"],
                    membership_level=d.levels[i]["id"],
                )
                m["points_balance"] = wallet(m)["available"]
                m["status"] = row["member_status"]
            else:
                m = member(
                    f"LM-{pk:06d}",
                    row["member_first_name"] + " " + row["member_last_name"],
                    str(row["join_date"]),
                    row["member_status"],
                )
                m.update(
                    email=row["member_email"],
                    phone=row["member_phone"] or "",
                    dob=str(row["date_of_birth"] or ""),
                    channel="Imported",
                    tier=i,
                    level=d.levels[i]["name"],
                    membership_level=d.levels[i]["id"],
                    imported_tier=i,
                    level_review=True,
                    expected=0,
                )
            mid = m["id"]
            self.ids[mid] = pk
            self.by_id[pk] = d.members[mid] = m
            self.members[mid] = row
            balances[mid] = 0
        for r in self.data_rows("Points_Ledger"):
            m = self.by_id[r["member_id"]]
            mid = m["id"]
            before = balances[mid]
            n = r["points_amount"]
            balances[mid] += n
            if r["program_data"]:
                event = json.loads(r["program_data"])
                event.update(
                    id=r["event_ref"],
                    member_id=mid,
                    type=r["change_type"],
                    points_change=n,
                )
            else:
                stamp = r["change_date"].isoformat()
                kind = {
                    "Discount redemption": "Discount",
                    "Reward redemption": "Reward",
                }.get(r["change_type"], r["change_type"])
                event = dict(
                    id=f"SQL-{r['change_id']}",
                    date=stamp,
                    processed=stamp,
                    member_id=mid,
                    type=kind,
                    points_change=n,
                    amount_rsd=-n if kind == "Discount" else 0,
                    balance_before=before,
                    balance_after=before + n,
                    available=max(0, before + n),
                    reserved=0,
                    reason=r["change_type"],
                    purchase_id=(
                        f"SQL-{r['transaction_id']}" if r["transaction_id"] else ""
                    ),
                    channel="Imported",
                    reward_id=None,
                    actor="Imported",
                    allocations=[],
                    tier=m["level"],
                    version="Imported",
                )
            d.events.append(event)
        d.events.reverse()
        for mid, m in d.members.items():
            net = balances[mid]
            if not self.members[mid]["program_data"]:
                if net > 0:
                    m["grants"].append(
                        dict(
                            id="OPEN-" + mid,
                            source="Opening balance",
                            ref=mid,
                            qty=net,
                            left=net,
                            held=0,
                            expiry="",
                            date=m["created"],
                            revoked=False,
                            expired=0,
                        )
                    )
                m.update(debt=max(-net, 0), points_balance=max(net, 0))
            if wallet(m)["net"] != net:
                raise ValueError(f"Ledger mismatch for {mid}")

    def receipts(self, d):
        lines = {}
        for row in self.data_rows("Order_Units"):
            unit = json.loads(row["program_data"])
            unit.update(
                id=row["unit_ref"],
                sku=row["sku"],
                state=row["unit_state"],
                paid=row["paid"],
                basis=row["eligible"],
            )
            lines.setdefault(row["transaction_id"], []).append(unit)
            self.units[row["unit_ref"]] = row["program_data"]
        returns = {}
        for r in self.db.list("Refunds"):
            returns.setdefault(r["transaction_id"], []).append(r)
        for row in self.data_rows("Transactions"):
            pk = row["transaction_id"]
            if row["program_data"]:
                o = json.loads(row["program_data"])
                o.update(
                    id=row["order_ref"],
                    key=row["event_ref"],
                    member_id=(
                        self.by_id[row["member_id"]]["id"]
                        if row["member_id"] in self.by_id
                        else ""
                    ),
                )
                o["units"] = lines.get(pk, [])
                self.orders[o["id"]] = row
                d.orders.append(o)
                d.done[o["key"]] = o
            else:
                m = self.by_id.get(row["member_id"])
                refunds = returns.get(pk, [])
                ch = self.channels[row["sales_channel_id"]]
                amt = float(row["amount"])
                ref = f"SQL-{pk}"
                d.legacy.append(
                    dict(
                        id=ref,
                        reference=ref,
                        date=row["transaction_date"].isoformat(),
                        customer=m["display_name"] if m else "Guest",
                        member_id=m["id"] if m else "",
                        payment_method="Imported",
                        channel=ch["channel_name"],
                        store="",
                        store_name=ch["channel_name"],
                        status=row["transaction_status"],
                        subtotal_rsd=amt,
                        promotion_name="",
                        promotion_discount_rsd=0,
                        loyalty_points_used=0,
                        loyalty_credit_rsd=0,
                        point_value_rsd=1,
                        reward_points=0,
                        gift_rsd=0,
                        delivery_rsd=0,
                        amount_rsd=amt,
                        refunded_rsd=sum(float(r["refund_amount"]) for r in refunds),
                        refunded_at=max(
                            (r["refund_date"].isoformat() for r in refunds), default=""
                        ),
                        refund_reason="Imported" if refunds else "",
                        items=[],
                    )
                )
        d.orders.reverse()
        d.legacy.reverse()

    def save(self, d):
        def changed(*keys):
            return any(self.snapshot(k, getattr(d, k)) != self.old.get(k) for k in keys)

        ref = self.ref
        ref.units = {u["id"] for o in d.orders for u in o["units"]}
        offers_store.save_versions(ref, d, changed)
        if changed("requests", "closed"):
            operations_store.save_requests(ref, d)
        self.save_catalog(d)
        self.changed_members = []
        self.changed_units = []
        self.save_members(d)
        self.save_orders(d)
        for pk, m in self.changed_members:
            membership_store.save_grants(ref, pk, m)
        for pk, u in self.changed_units:
            membership_store.write_allocations(
                self.c, "transaction_item_id", pk, u["alloc"]
            )
        self.save_events(d)
        for key in ("levels", "refunds"):
            if changed(key):
                relational_sections.save(self.c, key, getattr(d, key))
        operations_store.save(ref, d, changed)
        offers_store.save_settings(ref, d)

    def save_catalog(self, d):
        for t, level in zip(self.tiers, d.levels):
            amount = level["spend_threshold_rsd"]
            tid = t["membership_tier_id"]
            if t["minimum_spend"] != amount:
                self.db.update(
                    "Membership_Tiers",
                    tid,
                    dict(
                        minimum_spend=amount,
                    ),
                )
            rate = Decimal(level["rate_bps"]) / 10000
            if self.rules[tid]["points_per_unit"] != rate:
                self.rules[tid]["rule_id"] = self.db.insert(
                    "Calculation_Rules",
                    dict(membership_tier_id=tid, points_per_unit=rate),
                )
        for key, inv in d.inventory.items():
            cid = self.branch[key]
            for sku, n in inv.items():
                if n != self.stock.get((cid, sku), 0):
                    normalized_catalog.set_stock(self.c, cid, sku, n)
        for sku, p in d.goods.items():
            data = packed(p, PRODUCT_COLUMNS)
            if data != self.products[sku]["program_data"]:
                update(
                    self.c,
                    models.Product,
                    models.Product.product_id,
                    self.products[sku]["product_id"],
                    fields(p, offers_store.PRODUCT, ["launch"]),
                )
        for sku, r in d.rewards.items():
            row = self.rewards.get(sku)
            data = dump(r)
            if row and row["program_data"] == data:
                continue
            values = dict(
                membership_tier_id=self.tiers[int(r["tier"])]["membership_tier_id"],
                reward_name=r["name"],
                points_required=r["points"],
                valid_from=r["start"],
                valid_to=r["end"],
            )
            stmt = insert(models.Reward).values(sku=sku, **values)
            self.c.execute(
                stmt.on_duplicate_key_update({k: stmt.inserted[k] for k in values})
            )
            reward_id = self.c.scalar(
                sa.select(models.Reward.reward_id).where(models.Reward.sku == sku)
            )
            update(
                self.c,
                models.Reward,
                models.Reward.reward_id,
                reward_id,
                dict(
                    fields(r, offers_store.REWARD),
                    matching_category_id=offers_store.reward_category_id(d, r),
                    matching_sku=r.get("match_sku") or None,
                ),
            )
            if not row:
                self.rewards[sku] = dict(reward_id=reward_id)

    def save_members(self, d):
        for mid, m in d.members.items():
            row = self.members.get(mid)
            data = packed(m, MEMBER_COLUMNS)
            if (
                row
                and row["program_data"] == data
                and row["membership_tier_id"]
                == self.tiers[m["tier"]]["membership_tier_id"]
                and row["member_first_name"] + " " + row["member_last_name"]
                == m["display_name"]
                and row["member_email"] == m["email"]
                and (row["member_phone"] or "") == m["phone"]
                and str(row["date_of_birth"] or "") == m["dob"]
                and row["member_status"] == m["status"]
            ):
                continue
            first, _, last = m["display_name"].partition(" ")
            if (
                row
                and m["display_name"]
                == row["member_first_name"] + " " + row["member_last_name"]
            ):
                first, last = row["member_first_name"], row["member_last_name"]
            vals = dict(
                membership_tier_id=self.tiers[m["tier"]]["membership_tier_id"],
                member_first_name=first,
                member_last_name=last,
                date_of_birth=m["dob"] or None,
                member_email=m["email"] or f"closed-{mid}@invalid.example",
                member_phone=m["phone"] or None,
                join_date=m["created"],
                member_status=m["status"],
            )
            if row:
                if m["status"] in {"Anonymized", "Deactivated"}:
                    vals.update(member_address=None)
                self.db.update("Members", self.ids[mid], vals)
            else:
                self.ids[mid] = self.db.insert(
                    "Members", dict(vals, admin_id=self.admin_id)
                )
                self.db.insert(
                    "Membership_Cards",
                    dict(
                        card_number=mid,
                        member_id=self.ids[mid],
                        issue_date=m["created"],
                    ),
                )
            membership_store.save_member(self.ref, self.ids[mid], m)
            self.changed_members.append((self.ids[mid], m))

    def save_orders(self, d):
        for o, t in zip(d.orders, d.transactions()):
            data = packed({k: v for k, v in o.items() if k != "units"}, ORDER_COLUMNS)
            row = self.orders.get(o["id"])
            cid = (
                self.branch[o["store"]]
                if o["channel"] == "Retail Store"
                else self.online["Mobile" if o["channel"] == "Mobile" else "Online"]
            )
            if not row:
                pk = self.db.insert(
                    "Transactions",
                    dict(
                        member_id=self.ids.get(o["member_id"]),
                        sales_channel_id=cid,
                        transaction_date=local(o["date"]),
                        amount=t["amount_rsd"],
                        transaction_status=t["status"],
                    ),
                )
                row = self.orders[o["id"]] = dict(
                    transaction_id=pk, program_data=None, sales_channel_id=cid
                )
            pk = row["transaction_id"]
            if (
                row["program_data"] != data
                or row.get("transaction_status") != t["status"]
                or row.get("amount") != t["amount_rsd"]
            ):
                update(
                    self.c,
                    models.Transaction,
                    models.Transaction.transaction_id,
                    pk,
                    dict(
                        order_ref=o["id"],
                        event_ref=o["key"],
                        amount=t["amount_rsd"],
                        transaction_status=t["status"],
                    ),
                )
                sales_store.save_order(self.ref, pk, o)
            for u in o["units"]:
                payload = packed(u, UNIT_COLUMNS)
                if self.units.get(u["id"]) == payload:
                    continue
                unit_id = normalized_catalog.save_unit(
                    self.c, pk, u, local(u.get("delivered"))
                )
                sales_store.save_unit(self.c, unit_id, u)
                self.changed_units.append((unit_id, u))
            if "recheck" in o:
                matches = iter(o["units"])
                for i, sku in enumerate(o["recheck"]["items"]):
                    item = next(
                        u
                        for u in matches
                        if u["state"] == "Cancelled"
                        and u["sku"] == sku
                        and not u["reward"]
                    )
                    update(
                        self.c,
                        models.TransactionItem,
                        models.TransactionItem.unit_ref,
                        item["id"],
                        dict(recheck_position=i),
                    )
        for r in reversed(d.refunds[: len(d.refunds) - self.refund_count]):
            if not r["cash"]:
                continue
            pk = self.orders[r["order"]]["transaction_id"]
            refunded = (
                sa.select(sa.func.sum(models.RefundDetails.refund_amount))
                .where(models.RefundDetails.transaction_id == pk)
                .scalar_subquery()
            )
            balance = self.c.scalar(
                sa.select(models.Transaction.amount - sa.func.coalesce(refunded, 0))
                .where(models.Transaction.transaction_id == pk)
                .with_for_update()
            )
            if r["cash"] > balance:
                raise ValueError("Refund exceeds remaining payment")
            add(
                self.c,
                models.Refund,
                refund_amount=r["cash"],
                refund_date=local(r["date"]),
                unit_ref=r["unit"],
                reason=r["reason"],
            )

    def save_events(self, d):
        for e in reversed(d.events[: len(d.events) - self.event_count]):
            ref = e["purchase_id"]
            order = (
                self.orders.get(ref) or self.orders.get(ref.rsplit("-", 1)[0])
                if isinstance(ref, str)
                else None
            )
            pk = order["transaction_id"] if order else None
            mid = self.ids[e["member_id"]]
            when = local(e["date"])
            rule = None
            if e["reason"] == "Purchase" and order:
                purchase = next(o for o in d.orders if o["id"] == ref.rsplit("-", 1)[0])
                tier = self.tiers[purchase["level"]]["membership_tier_id"]
                rate = models.CalculationRule
                rule = self.c.scalar(
                    sa.select(rate.rule_id)
                    .where(
                        rate.membership_tier_id == tier,
                        rate.points_per_unit == Decimal(purchase["rate"]) / 10000,
                    )
                    .order_by(rate.rule_id.desc())
                    .limit(1)
                )
            # A merged member can return an item from the previous account.
            if (
                pk
                and self.c.scalar(
                    sa.select(models.Transaction.member_id).where(
                        models.Transaction.transaction_id == pk
                    )
                )
                != mid
            ):
                pk = None
            extra = membership_store.event_fields(self.ref, e, order, pk)
            change = add(
                self.c,
                models.PointChange,
                direct_member_id=None if pk else mid,
                transaction_id=None if extra["item_ref"] else pk,
                rule_id=rule,
                change_type=e["type"],
                points_amount=e["points_change"],
                change_date=when,
                event_ref=e["id"],
                **extra,
            )
            membership_store.write_allocations(
                self.c, "change_id", change.change_id, e["allocations"]
            )
            if e["type"] == "Reward":
                add(
                    self.c,
                    models.RewardClaim,
                    reward_id=self.rewards[e["reward_id"]]["reward_id"],
                    change=change,
                )
            elif e["type"] == "Discount":
                add(self.c, models.DiscountClaim, change=change)
        # One aggregate checks every wallet, including merged and newly opened accounts.
        ledger = models.PointsLedger
        balances = dict(
            self.c.execute(
                sa.select(ledger.member_id, sa.func.sum(ledger.points_amount)).group_by(
                    ledger.member_id
                )
            ).all()
        )
        for mid, m in d.members.items():
            if balances.get(self.ids[mid], 0) != wallet(m)["net"]:
                raise ValueError("Ledger and wallet must reconcile")
