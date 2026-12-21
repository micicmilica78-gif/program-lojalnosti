"""V2.5 section 15.1. Exercise the demo boundary and the shared order engine."""

import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import app
from tests import support as workspace
from loyalty import earnings, shift, spend, wallet


class AcceptanceTest(unittest.TestCase):
    def setUp(self):
        workspace.setup(self)
        self.client = app.app.test_client()
        workspace.sign_in(self.client)
        with self.client.session_transaction() as sess:
            self.key = sess["workspace"]
        self.mid = "LM-042"
        self.m["welcome"] = True

    @property
    def d(self):
        return workspace.spaces[self.key]

    @property
    def m(self):
        return self.d.members[self.mid]

    def submit(self, page, action, ok=True, **data):
        response = self.client.post(
            "/module/" + page,
            data=dict(action=action, member_id=self.mid, **data),
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        error = re.search(
            '<div role="alert" class="notice error">([^<]*)', response.text
        )
        self.assertEqual(error is None, ok, error[1] if error else action)
        return response

    def order(self, items, **params):
        o = self.d.reserve(
            "order" + str(len(self.d.orders)),
            dict(mid=self.mid, items=items, **params),
            True,
        )
        self.d.pay(o)
        for u in o["units"]:
            self.d.deliver(o, u["id"])
        return o

    def credit(self, n):
        return self.d.grant(self.m, n, "Manual", "case" + str(len(self.d.events)))

    def quote(self, page="payments/cart", **values):
        data = dict(
            buyer="member",
            sku="DEMO-10K",
            qty=1,
            rewards=1,
            method="Card",
            delivery="Pickup",
        )
        data.update(values)
        r = self.submit(page, "quote", **data)
        return re.search('name="key" value="([^"]+)"', r.text)[1]

    def concurrent_reserve(self, page, keys):
        cookie = self.client.get_cookie("session")

        def reserve(key):
            c = app.app.test_client()
            c.set_cookie("session", cookie.value)
            return c.post(
                "/module/" + page,
                data=dict(member_id=self.mid, action="reserve", key=key, accept="on"),
            ).status_code

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(reserve, keys)), [200, 302])

    def test_competing_tills_same_points(self):
        self.mid = "LM-021"
        keys = [
            self.quote("payments/pos", pos="yes", simulate=1, cashier=c, use=1)
            for c in ("TEAM-002", "TEAM-005")
        ]
        before = wallet(self.m)["available"]
        self.concurrent_reserve("payments/pos", keys)
        self.assertEqual(wallet(self.m)["reserved"], before)
        self.assertEqual(sum(k in self.d.done for k in keys), 1)
        self.assertEqual(self.d.reconcile(), [])

    def test_competing_sale_and_reward(self):
        self.credit(500)
        self.d.stock["ACC-PAD"] += 1 - self.d.available("ACC-PAD")
        keys = [self.quote(sku="ACC-PAD"), self.quote(reward="ACC-PAD")]
        self.concurrent_reserve("payments/cart", keys)
        self.assertEqual(self.d.available("ACC-PAD"), 0)
        self.submit(
            "items/availability",
            "stock",
            ok=False,
            sku="ACC-PAD",
            amount=-1,
            reason="Reserved stock",
        )
        self.assertEqual(self.d.available("ACC-PAD"), 0)

    def test_reward_priority_and_split(self):
        self.credit(2500)
        q = self.d.quote(self.mid, ["ACC-HUB", "ACC-CASE"], reward="ACC-PAD", use=True)
        self.assertEqual([u["points"] for u in q["units"]], [1200, 800, 500])
        self.assertEqual((q["earn"], q["basis"], q["total"]), (160, 8000, 8000))
        self.assertRaises(ValueError, self.d.quote, self.mid, [], reward="ACC-PAD")

    def test_receipt_outage_and_retry(self):
        key = self.quote("payments/pos", pos="yes", simulate=1, cashier="TEAM-005")
        self.submit("payments/pos", "reserve", key=key, outage=1, complete=1)
        o = self.d.done[key]
        uid = o["units"][0]["id"]
        self.assertEqual((self.m["expected"], wallet(self.m)["available"]), (200, 0))
        self.assertTrue(self.d.reconcile())
        self.submit("reports/dashboard", "advance", minutes=30)
        self.assertTrue(self.d.pending_sync[uid]["escalated"])
        for _ in range(2):
            self.submit("payments/incidents", "sync", unit=uid, order=o["id"])
        self.assertEqual((self.m["expected"], wallet(self.m)["available"]), (0, 200))
        self.assertFalse(self.d.reconcile())

    def test_temporary_expiry_and_contact(self):
        self.mid = "LM-040"
        self.assertRaises(ValueError, self.d.quote, self.mid, ["ACC-HUB"], use=True)
        self.submit("reports/dashboard", "advance", days=351)
        self.assertEqual(self.m["status"], "Deactivated")
        self.assertEqual(self.m["expected"], 0)
        self.assertRaises(ValueError, self.d.issue_card, self.m)
        self.submit(
            "customers/portal",
            "activate",
            ok=False,
            email="expired@example.test",
            phone="123456789",
            verify=1,
            otp="123456",
            first="L",
            last="N",
            dob="1990-02-04",
            access=1,
            terms=1,
        )

    def test_large_small_consent_and_changed_quote(self):
        for n in (500, 12000):
            for channel in ("Retail Store", "Online Store"):
                d = workspace.factory()
                m = d.members[self.mid]
                d.grant(m, n, "Manual", "first")
                token = d.issue_card(m)["token"]
                d.scan(token, "order", "TEAM-005")
                args = (
                    "order",
                    dict(
                        mid=self.mid, items=["DEMO-10K"] * 3, location=channel, use=True
                    ),
                )
                self.assertRaises(
                    ValueError, d.reserve, *args, False, token, "TEAM-005"
                )
                o = d.reserve(*args, True, token, "TEAM-005")
                self.assertEqual(o["credit"], n)
                self.assertIn(
                    "Oral" if channel == "Retail Store" else "Online", o["consent"]
                )
        self.credit(500)
        key = self.quote(use=1)
        self.credit(1)
        self.submit("payments/cart", "reserve", ok=False, key=key, accept=1)
        self.assertNotIn(key, self.d.done)

    def test_tablet_and_case(self):
        self.mid = "LM-018"
        sku = "APP-IPAD-AIR-M3-128-BLU"
        self.assertEqual(
            self.d.goods[sku]["category"], self.d.rewards["ACC-CASE"]["match"]
        )
        o = self.order([sku], reward="ACC-CASE", delivery="Express")
        self.assertEqual((o["fee"], o["reward_points"], o["basis"]), (0, 1500, 87220))
        self.assertEqual(o["units"][1]["earn"], 0)

    def test_standard_review_and_removal(self):
        u = self.order(["DEMO-10K"])["units"][0]
        self.submit(
            "customers/portal", "review", unit=u["id"], rating=1, reason="Review"
        )
        self.assertEqual(self.d.reviews[0]["bonus"], 0)
        self.submit("customers/portal", "remove", review="REV-1")
        self.assertEqual(self.d.reviews[0]["status"], "Removed")
        self.submit(
            "customers/portal",
            "review",
            ok=False,
            unit=u["id"],
            rating=5,
            reason="Review",
            rewarded=1,
        )

    def test_late_moderation_edit_and_correction(self):
        u = self.order(["DEMO-10K"])["units"][0]
        self.d.today += timedelta(days=30)
        self.submit(
            "customers/portal",
            "review",
            unit=u["id"],
            rating=2,
            reason="Verified",
            rewarded=1,
            accept=1,
        )
        self.d.today += timedelta(days=2)
        for _ in range(2):
            self.submit(
                "customers/reviews",
                "moderate",
                review="REV-1",
                decision="Approved",
                reason="Relevant",
            )
            self.assertEqual(wallet(self.m)["net"], 300)
            self.submit("customers/portal", "edit", review="REV-1", reason="Revised")
            self.assertEqual(self.d.reviews[0]["status"], "In review")
        self.submit("customers/portal", "remove", review="REV-1", reason="Privacy")
        self.assertEqual(self.d.reviews[0]["status"], "Removal requested")
        self.assertEqual(wallet(self.m)["net"], 300)
        self.submit(
            "customers/reviews",
            "moderate",
            review="REV-1",
            decision="Removed",
            reason="Privacy",
        )
        self.assertEqual(wallet(self.m)["net"], 200)
        self.assertEqual(sum(g["source"] == "Review" for g in self.m["grants"]), 1)

    def test_review_boundaries_and_return(self):
        for price, bonus in [(500, 5), (7500, 75), (20000, 100)]:
            self.d.goods["DEMO-10K"]["online"] = price
            o = self.order(["DEMO-10K"])
            u = o["units"][0]
            self.d.review(self.m, u, "Verified", 4, True, True)
            r = self.d.reviews[0]
            self.assertEqual(r["bonus"], bonus)
            self.d.refund(o, u, "Returned")
            self.assertRaises(ValueError, self.d.moderate, r, "Approved", "Valid")
            self.assertEqual(r["awarded"], 0)

    def test_birthday_cutoff_and_february(self):
        for amount, bonus in [(4999, 0), (5000, 2500), (100000, 3750), (350000, 5000)]:
            d = workspace.factory()
            m = d.members[self.mid]
            m.update(dob="2000-02-29", welcome=True)
            d.today = date(2027, 2, 27)
            d.goods["DEMO-10K"]["online"] = amount
            o = d.reserve("birthday", dict(mid=self.mid, items=["DEMO-10K"]))
            d.pay(o)
            d.deliver(o, o["units"][0]["id"])
            d.today += timedelta(days=1)
            d.daily()
            d.daily()
            self.assertEqual(
                sum(g["qty"] for g in m["grants"] if g["source"] == "Birthday"), bonus
            )
            d.refund(o, o["units"][0], "Return")
            self.assertEqual(wallet(m)["net"], bonus)

    def test_unknown_outcome_and_capture(self):
        self.credit(500)
        k = self.quote(use=1)
        self.submit("payments/cart", "reserve", key=k, accept=1)
        oid = self.d.done[k]["id"]
        self.submit("payments/orders/all", "unknown", order=oid)
        self.submit("reports/dashboard", "advance", minutes=30)
        self.assertEqual(wallet(self.m)["reserved"], 500)
        self.assertTrue(self.d.done[k]["escalated"])
        for _ in range(2):
            self.submit("payments/orders/all", "capture", order=oid)
        self.assertEqual(wallet(self.m)["total"], 0)
        self.assertEqual(
            sum(
                e["type"] == "Discount" and e["member_id"] == self.mid
                for e in self.d.events
            ),
            1,
        )

    def test_reward_only_pickup_and_expiry(self):
        self.credit(500)
        key = self.quote(
            "payments/pos",
            pos="yes",
            simulate=1,
            cashier="TEAM-005",
            qty=0,
            reward="ACC-PAD",
        )
        self.submit("payments/pos", "reserve", key=key, accept=1)
        self.assertEqual(wallet(self.m)["reserved"], 500)
        o = self.d.done[key]
        self.assertEqual((o["total"], o["earn"], o["basis"]), (0, 0, 0))
        self.submit("payments/orders/all", "capture", order=o["id"])
        self.assertEqual(wallet(self.m)["total"], 0)
        self.assertTrue(self.d.done[key]["units"][0]["receipt"])
        self.d.refund(self.d.done[key], self.d.done[key]["units"][0], "Resellable")
        self.assertEqual(wallet(self.m)["available"], 500)

    def test_split_rate_and_old_return(self):
        o = self.d.reserve("split", dict(mid=self.mid, items=["ACC-PAD"] * 2))
        self.d.pay(o)
        a, b = o["units"]
        self.d.deliver(o, a["id"])
        self.assertEqual(wallet(self.m)["net"], 21)
        self.d.today += timedelta(days=1)
        self.d.levels[0]["rate_bps"] = 300
        self.d.deliver(o, b["id"])
        self.assertEqual(wallet(self.m)["net"], 41)
        self.d.today = shift(self.d.today, 24)
        self.order(["ACC-HUB"])
        self.d.refund(o, a, "Outside window")
        self.assertEqual(self.m["spend"], 6000)

    def test_reserved_debt_and_budget(self):
        first = self.credit(100)
        self.credit(300)
        spend(self.m, 100)
        o = self.d.reserve(
            "protected",
            dict(mid=self.mid, items=["DEMO-10K"], method="COD", use=True),
            True,
        )
        self.d.revoke(self.m, first["ref"], "Manual")
        self.assertEqual(
            wallet(self.m),
            dict(free=0, reserved=300, debt=100, total=300, net=200, available=0),
        )
        self.credit(150)
        self.assertEqual(wallet(self.m)["available"], 50)
        self.assertEqual(o["reservation"], "Reserved")
        self.d.budget = self.d.cost
        self.d.check_budgets()
        self.credit(500)
        self.assertRaises(
            ValueError, self.d.quote, self.mid, ["ACC-HUB"], reward="ACC-PAD"
        )
        self.d.pay(o)
        self.d.deliver(o, o["units"][0]["id"])
        self.assertEqual(o["reservation"], "Settled")

    def test_unconfirmed_hold_rechecked_on_debt(self):
        g = self.credit(400)
        o = self.d.reserve(
            "new", dict(mid=self.mid, items=["ACC-CABLE"], use=True), True
        )
        self.d.revoke(self.m, g["ref"], "Manual")
        self.assertEqual(o["reservation"], "Cancelled")
        self.assertEqual(wallet(self.m)["net"], 0)

    def test_verified_debt_once(self):
        self.m["debt"] = 300
        self.submit("customers/portal", "request", kind="Close account", reason="Leave")
        self.submit(
            "customers/requests",
            "decide",
            actor="Customer Support",
            decision="Approve",
            ref="REQ-1",
            reason="Checked",
            lawful=1,
        )
        self.assertEqual(self.m["status"], "Anonymized")
        self.submit(
            "customers/register",
            "register",
            full=1,
            email="lm-042@example.test",
            phone="38160000042",
            verify=1,
            otp="123456",
            first="Jamie",
            last="Chen",
            dob="1998-08-15",
            terms=1,
            access=1,
        )
        self.mid = next(reversed(self.d.members))
        self.assertNotEqual(self.mid, "LM-042")
        before = wallet(self.m)["net"]
        self.assertEqual(before, 0)
        self.submit(
            "customers/points",
            "request",
            kind="Restore verified debt",
            proof="Record",
            target="LM-042",
            reason="Verified",
        )
        data = dict(actor="Finance", decision="Approve", ref="REQ-2", reason="Reviewed")
        self.submit("customers/requests", "decide", ok=False, **data)
        self.assertEqual(wallet(self.m)["net"], before)
        self.submit("customers/requests", "decide", verified=1, lawful=1, **data)
        self.assertEqual(wallet(self.m)["net"], before - 300)
        self.submit(
            "customers/requests", "decide", ok=False, verified=1, lawful=1, **data
        )
        self.assertEqual(wallet(self.m)["net"], before - 300)

    def test_shipping_after_dispatch_and_downgrade(self):
        self.mid = "LM-018"
        self.m["welcome"] = True
        o = self.d.reserve(
            "shipping",
            dict(
                mid=self.mid,
                items=["ACC-CASE", "ACC-CABLE", "ACC-CABLE"],
                delivery="Express",
            ),
        )
        self.d.pay(o)
        self.m["tier"] = 0
        self.assertEqual(o["fee"], 0)
        o["units"][0]["sent"] = self.d.now()
        self.d.cancel(o, o["units"][1]["id"], consent=True)
        self.d.cancel(o, o["units"][2]["id"], consent=True)
        self.assertEqual((o["fee"], o["total"]), (0, 4000))

    def test_report_unauthorized_spending(self):
        self.credit(500)
        o = self.order(["DEMO-10K"], use=True)
        self.assertTrue(
            any(
                msg["kind"] == "Discount" and o["id"] in msg["text"]
                for msg in self.d.messages
            )
        )
        before = wallet(self.m)
        self.submit(
            "customers/portal", "request", kind="Unauthorized spending", reason=o["id"]
        )
        self.assertEqual(wallet(self.m), before)
        self.assertEqual(self.d.requests[0]["status"], "Open")

    def test_rule_change_simulation(self):
        self.submit(
            "reports/budgets",
            "simulate",
            volume=1000000,
            rate=300,
            use=60,
            margin=120000,
            reason="Scenario A",
            shipping=6000,
            level=0,
        )
        self.assertEqual(self.d.simulations[0][4:6], [18000, 102000])
        self.assertEqual(self.d.simulations[0][-2], "Scenario A")
        self.assertEqual(self.d.levels[0]["rate_bps"], 200)
        data = dict(ref="SIM-1", reason="Reviewed")
        self.submit("reports/budgets", "apply_rule", actor="Finance", ok=False, **data)
        self.submit("reports/budgets", "apply_rule", actor="Program Manager", **data)
        q = self.d.quote(self.mid, ["DEMO-10K"])
        self.assertEqual((q["earn"], q["threshold"]), (300, 6000))

    def test_receipt_reconnect_and_idempotent_checkout(self):
        key = self.quote("payments/pos", pos="yes", simulate=1, cashier="TEAM-005")
        self.submit("payments/pos", "reserve", key=key, outage="retry")
        o = self.d.done[key]
        self.submit("payments/pos", "reserve", key=key, complete=1)
        self.assertEqual(self.d.done[key]["payment"], "Pending")
        self.submit("payments/orders/all", "capture", order=o["id"])
        self.assertEqual(self.m["expected"], 200)
        self.submit("reports/dashboard", "advance", minutes=1)
        self.assertEqual(self.m["expected"], 0)
        self.assertEqual(wallet(self.m)["available"], 200)
        self.assertFalse(self.d.reconcile())
        day = self.d.today
        self.submit("reports/dashboard", "advance", minutes=1440)
        self.assertEqual(self.d.today, day + timedelta(days=1))
        self.assertEqual(wallet(self.m)["available"], 200)

    def test_successful_use_after_expiry(self):
        self.d.grant(self.m, 500, "Birthday", "grant", 1)
        o = self.d.reserve(
            "hold",
            dict(mid=self.mid, items=["ACC-CABLE"], use=True, method="COD"),
            True,
        )
        self.d.today += timedelta(days=2)
        self.d.daily()
        self.d.pay(o)
        self.d.deliver(o, o["units"][0]["id"])
        self.assertEqual((o["credit"], wallet(self.m)["net"]), (500, 10))
        self.d.refund(o, o["units"][0], "Broken")
        self.assertEqual(wallet(self.m)["net"], 0)
        self.assertEqual(self.m["grants"][0]["expired"], 500)

    def test_campaign_budget(self):
        self.submit(
            "items/promotions",
            "promo",
            actor="Marketing",
            reason="Limited",
            sku="ACC-CABLE",
            channel="All",
            tier=0,
            pct=10,
            budget=100,
            priority=1,
            limit=3,
            start=self.d.stamp,
            end=self.d.stamp,
        )
        self.submit(
            "items/promotions",
            "approve",
            ok=False,
            actor="Marketing",
            ref="C-1",
            status="Approved",
        )
        self.submit(
            "items/promotions",
            "approve",
            actor="Program Manager",
            ref="C-1",
            status="Approved",
        )
        promo = self.d.promos[0]
        params = dict(mid=self.mid, items=["ACC-CABLE"])
        order = self.d.reserve("limit", params)
        self.assertEqual((promo["held"], promo["spent"]), (100, 0))
        self.assertTrue({("C-1", 80), ("C-1", 100)}.issubset(self.d.budget_warnings))
        self.assertEqual(self.d.quote(**params)["discount"], 0)
        self.d.cancel(order)
        self.assertEqual(promo["held"], 0)
        self.assertEqual(self.order(["ACC-CABLE"])["discount"], 100)
        self.assertEqual((promo["held"], promo["spent"]), (0, 100))
        self.assertEqual(self.d.quote(**params)["discount"], 0)

    def test_linked_replacement(self):
        o = self.order(["DEMO-10K"])
        uid = o["units"][0]["id"]
        self.submit(
            "payments/orders/all",
            "exchange",
            order=o["id"],
            unit=uid,
            reason="Same model",
        )
        self.assertEqual(wallet(self.m)["net"], 200)
        self.submit(
            "payments/orders/all",
            "replace",
            order=o["id"],
            unit=uid,
            reason="New model",
            restock=1,
        )
        self.assertEqual(wallet(self.m)["net"], 0)
        self.assertRaises(
            ValueError, self.d.quote, self.mid, ["DEMO-10K"], replacement=uid
        )
        key = self.quote(sku="ACC-CABLE", replacement=uid)
        self.submit("payments/cart", "reserve", key=key, complete=1)
        replacement = self.d.done[key]
        self.assertEqual(replacement["replacement"], uid)
        self.assertRaises(
            ValueError, self.d.quote, self.mid, ["ACC-HUB"], replacement=uid
        )
        self.submit(
            "payments/orders/all",
            "deliver",
            order=replacement["id"],
            unit=replacement["units"][0]["id"],
        )
        self.assertEqual(wallet(self.m)["net"], 20)
        self.assertEqual(self.m["spend"], 1000)

    def test_verified_merge_preserves_origins(self):
        o = self.order(["DEMO-10K"])
        self.mid = "LM-021"
        net = wallet(self.m)["net"]
        volume = self.m["spend"]
        self.submit(
            "customers/points",
            "request",
            kind="Merge",
            identity_verified=1,
            target="LM-042",
            reason="Duplicate",
            proof="Identity checked",
        )
        data = dict(
            actor="Program Manager", ref="REQ-1", decision="Approve", reason="Checked"
        )
        self.submit("customers/requests", "decide", ok=False, **data)
        self.submit("customers/requests", "decide", verified=1, **data)
        self.assertEqual(wallet(self.m)["net"], net + 200)
        self.assertEqual(self.m["spend"], volume + 10000)
        self.submit(
            "payments/orders/all",
            "return",
            order=o["id"],
            unit=o["units"][0]["id"],
            reason="Accepted",
        )
        self.assertEqual((wallet(self.m)["net"], self.m["spend"]), (net, volume))
        self.assertEqual(wallet(self.d.members["LM-042"])["net"], 0)

    def test_scope_and_privacy(self):
        data = dict(start="2026-01-01", end=self.d.stamp, channel="All", tier="All")
        self.submit("reports/audit", "extract", ok=False, actor="Cashier", **data)
        for role in ["Analyst", "Finance"]:
            res = self.submit("reports/audit", "extract", actor=role, **data)
            self.assertTrue(res.json["delivered"])
            self.assertEqual("cost_rsd" in res.text, role == "Finance")
            for token in (
                "LM-",
                "@example",
                '"phone"',
                "ORD-",
                "staff",
                "token",
                "member_id",
            ):
                self.assertNotIn(token, res.text)
            self.assertEqual(self.d.audit[0]["action"], "Aggregate export")
        data["channel"] = "Mobile"
        res = self.submit("reports/audit", "extract", actor="Analyst", **data)
        self.assertTrue(
            all(row["channel"] == "Mobile" for row in res.json["delivered"])
        )

    def test_unequal_units_and_student(self):
        self.assertEqual(earnings([1000, 129], 200), [20, 2])
        for _ in range(2):
            self.submit("customers/student", "student", reason="Verified")
        self.assertEqual(wallet(self.m)["net"], 2000)
        self.d.today = date(2027, 9, 1)
        sku = next(
            s
            for s, p in self.d.goods.items()
            if p.get("laptop") and self.d.available(s) > 0
        )
        o = self.order([sku])
        self.assertGreater(o["units"][0]["earn"], 0)
        self.assertEqual(o["units"][0]["earn"], o["units"][0]["extra"])
        self.d.refund(o, o["units"][0], "Accepted")
        self.assertEqual(wallet(self.m)["net"], 2000)

    def test_rule_snapshot_on_delivery(self):
        order = self.d.reserve(
            "locked", dict(mid=self.mid, items=["DEMO-10K"], delivery="Standard")
        )
        self.d.pay(order)
        self.submit(
            "reports/budgets",
            "simulate",
            volume=20000,
            rate=300,
            use=50,
            margin=2000,
            reason="Stress test",
            birthday=3000,
            extra_cost=600,
            level=0,
        )
        self.assertEqual(self.d.simulations[0][4], 900)
        self.submit("reports/budgets", "apply_rule", ref="SIM-1", reason="Checked")
        self.assertEqual(self.d.levels[0]["birthday"], 3000)
        self.assertEqual(self.d.quote(self.mid, ["DEMO-10K"])["earn"], 300)
        self.submit(
            "payments/orders/all",
            "deliver",
            order=order["id"],
            unit=order["units"][0]["id"],
        )
        event = self.d.events[0]
        self.assertEqual((event["version"], event["points_change"]), ("2.5", 200))
        self.submit(
            "reports/budgets",
            "simulate",
            ok=False,
            volume=1000,
            rate=250,
            level=1,
            threshold=400000,
            use=75,
            margin=1000,
            reason="Invalid tiers",
        )

    def test_form_retry_conflict_and_invalid_cart(self):
        data = dict(pos="yes", simulate=1, cashier="TEAM-005", event_id="retry")
        key = self.quote("payments/pos", **data)
        self.assertEqual(self.quote("payments/pos", **data), key)
        self.submit("payments/pos", "quote", ok=False, qty=6, **data)
        self.assertEqual(self.d.alarms[-1][2], "Conflicting event")
        token = self.d.issue_card(self.m)["token"]
        self.submit(
            "payments/pos",
            "quote",
            ok=False,
            buyer="member",
            sku="ACC-CABLE",
            qty=16,
            pos="yes",
            scan=token,
            cashier="TEAM-005",
        )
        self.assertRaises(ValueError, self.d.scan, token, "other", "TEAM-005")

    def test_account_controls_and_recovery(self):
        card = self.d.issue_card(self.m)["token"]
        self.submit("customers/portal", "recovery")
        code = self.m["recovery_code"]
        self.submit("customers/portal", "recovery", code=code)
        self.submit("customers/portal", "recovery", ok=False, code=code)
        self.assertRaises(ValueError, self.d.scan, card, "other", "TEAM-005")
        self.submit(
            "customers/points",
            "request",
            kind="Suspend",
            reason="Review",
            proof="Incident",
            deadline="2026-12-16",
        )
        self.submit(
            "customers/requests",
            "decide",
            actor="Customer Support",
            ref="REQ-1",
            reason="Review",
            decision="Approve",
        )
        self.assertRaises(ValueError, self.d.quote, self.mid, ["DEMO-10K"])
        self.submit("reports/dashboard", "advance", days=1)
        self.assertTrue(any(a[2] == "Suspension review due" for a in self.d.alarms))
        self.submit(
            "customers/points",
            "request",
            kind="Reactivate",
            reason="Resolved",
            proof="Review",
        )
        self.submit(
            "customers/requests",
            "decide",
            actor="Customer Support",
            ref="REQ-2",
            reason="Resolved",
            decision="Approve",
        )
        self.assertEqual(self.m["status"], "Active")

    def test_category_exclusion_and_price_priority(self):
        self.m["welcome"] = False
        self.submit(
            "items/promotions",
            "promo",
            reason="Bundle",
            sku="DEMO-10K",
            category="Accessories",
            exclude="ACC-CABLE",
            channel="All",
            tier=0,
            pct=10,
            budget=1200,
            priority=1,
            limit=3,
            start=self.d.stamp,
            end=self.d.stamp,
        )
        self.submit("items/promotions", "approve", ref="C-1", status="Approved")
        self.credit(900)
        q = self.d.quote(self.mid, ["ACC-HUB", "ACC-CASE", "ACC-CABLE"], use=True)
        self.assertEqual([u["discount"] for u in q["units"]], [600, 400, 20])
        self.assertEqual([u["points"] for u in q["units"]], [0, 0, 490])
        self.assertTrue(q["reasons"])

    def test_consent_withdrawal_and_receipts(self):
        self.submit("customers/portal", "choices", OffersEmail="on")
        message = dict(kind="Offers", channel="Email", campaign="A", reason="Sample")
        for _ in range(2):
            self.submit("customers/notifications", "notify", **message)
        self.submit("customers/portal", "choices")
        self.submit("customers/notifications", "notify", ok=False, **message)
        self.assertEqual(
            sum(m["promo"] and m["member"] == self.mid for m in self.d.messages), 1
        )
        self.assertEqual(
            [item[4] for item in self.d.consent_log], ["Withdrawn", "Granted"]
        )
        self.order(["DEMO-10K"])
        self.assertTrue(
            any(
                m["kind"] == "Receipt" and m["member"] == self.mid
                for m in self.d.messages
            )
        )
