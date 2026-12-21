"""V2.5 regression tests for the disposable demo workspace."""

import re
import unittest
from datetime import timedelta

import app
from tests import support as workspace
from loyalty import earnings, shipping, spend, tier, wallet


class ProgramTest(unittest.TestCase):
    def setUp(self):
        workspace.setup(self)
        self.d = workspace.factory()
        self.mid = "LM-042"
        self.m = self.d.members[self.mid]
        self.m["welcome"] = True

    def order(self, products, **options):
        params = dict(mid=self.mid, items=products, **options)
        o = self.d.reserve("test", params, True)
        self.d.pay(o)
        for u in o["units"]:
            self.d.deliver(o, u["id"])
        return o

    def test_tiers_and_rounding(self):
        self.assertEqual(
            [tier(n) for n in [99999, 100000, 349999, 350000]], [0, 1, 1, 2]
        )
        self.assertEqual(earnings([1049, 1049], 200), [21, 20])

    def test_credit_and_gift(self):
        self.d.grant(self.m, 3000, "Manual", "case")
        q = self.d.quote(self.mid, ["DEMO-10K"], use=True)
        self.assertEqual((q["credit"], q["basis"], q["earn"]), (3000, 7000, 140))
        q = self.d.quote(self.mid, ["ACC-CABLE"], gift=1000)
        self.assertEqual((q["cash"], q["basis"], q["earn"]), (0, 1000, 20))
        self.assertEqual(self.d.quote(self.mid, ["GIFT-01"])["earn"], 0)

    def test_qr_retry_and_staff(self):
        token = self.d.issue_card(self.m)["token"]
        with self.assertRaises(ValueError):
            self.d.scan(token, "self", "TEAM-002")
        self.assertTrue(self.d.alarms)
        for _ in range(2):
            self.assertEqual(self.d.scan(token, "sale", "other"), self.mid)
        with self.assertRaises(ValueError):
            self.d.scan(token, "sale2", "other")

    def test_reservation_and_stock(self):
        self.d.grant(self.m, 500, "Manual", "case")
        params = dict(mid=self.mid, items=["ACC-CABLE"], reward="ACC-PAD")
        with self.assertRaises(ValueError):
            self.d.reserve("test", params)
        self.d.stock["ACC-PAD"] += 1 - self.d.available("ACC-PAD")
        o = self.d.reserve("test", params, True)
        self.assertIs(o, self.d.reserve("test", params, True))
        self.assertEqual(wallet(self.m)["reserved"], 500)
        with self.assertRaises(ValueError):
            self.d.reserve("second", params, True)
        with self.assertRaises(ValueError):
            self.d.quote("", ["ACC-PAD"])
        o.update(reservation="Checking", unknown=self.d.clock())
        self.d.minutes += 31
        self.d.tick()
        self.assertTrue(o["escalated"])
        self.assertEqual(wallet(self.m)["available"], 0)
        with self.assertRaises(ValueError):
            self.d.cancel(o)
        self.d.cancel(o, reason="Failed")
        self.assertEqual(wallet(self.m)["available"], 500)
        self.assertEqual(self.d.available("ACC-PAD"), 1)

    def test_return_windows_and_retry(self):
        o = self.order(["ACC-PAD"] * 2)
        a, b = o["units"]
        self.d.deliver(o, a["id"])
        self.assertEqual(wallet(self.m)["net"], 41)
        self.d.today += timedelta(days=30)
        self.d.refund(o, a, "damage")
        self.assertEqual(wallet(self.m)["net"], 20)
        self.d.today += timedelta(days=1)
        self.d.refund(o, b, "damage")
        self.assertEqual(wallet(self.m)["net"], 20)
        self.assertEqual(self.m["spend"], 0)

    def test_review_and_debt(self):
        o = self.order(["DEMO-10K"])
        u = o["units"][0]
        with self.assertRaises(ValueError):
            self.d.review(self.m, u, "Good", 4, True, False)
        self.d.review(self.m, u, "Good", 4, True, True)
        r = self.d.reviews[0]
        self.d.moderate(r, "Approved", "OK")
        self.assertEqual(r["awarded"], 100)
        with self.assertRaises(ValueError):
            self.d.review(self.m, u, "Again", 4, True, True)
        spend(self.m, 300)
        self.d.refund(o, u, "damage")
        self.assertEqual(wallet(self.m)["debt"], 300)
        self.d.grant(self.m, 350, "Manual", "credit")
        self.assertEqual(wallet(self.m)["available"], 50)

    def test_shipping_and_launch(self):
        self.assertEqual([shipping(i, 5000, "Express") for i in range(3)], [600, 0, 0])
        self.assertEqual([shipping(0, n, "Standard") for n in (4999, 5000)], [350, 0])
        with self.assertRaises(ValueError):
            self.d.quote(self.mid, ["LAUNCH-01"])
        params = dict(mid="LM-035", items=["LAUNCH-01"])
        o = self.d.reserve("early", params)
        with self.assertRaises(ValueError):
            self.d.quote(**params)
        self.d.cancel(o)
        self.d.quote(**params)

    def test_all_static_pages(self):
        c = app.app.test_client()
        workspace.sign_in(c)
        for rule in app.app.url_map.iter_rules():
            if "<" not in rule.rule and rule.rule not in (
                "/logout",
                "/account",
                "/manage",
                "/employee",
            ):
                with self.subTest(path=rule.rule):
                    with c.get(rule.rule, follow_redirects=True) as response:
                        self.assertEqual(response.status_code, 200)

    def test_favicon_before_login(self):
        with app.app.test_client().get("/favicon.ico") as response:
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.mimetype.startswith("image/"))
            self.assertTrue(response.data.startswith(b"\x00\x00\x01\x00"))

    def test_pos(self):
        c = app.app.test_client()
        workspace.sign_in(c)
        self.assertIn(b"<path", c.get("/card/LM-018").data)
        url = "/module/payments/pos"
        r = c.post(
            url,
            data=dict(
                action="quote",
                sku="DEMO-10K",
                qty=1,
                buyer="member",
                pos="yes",
                simulate="yes",
                method="Card",
                delivery="Pickup",
                use="on",
                rewards=1,
            ),
        )
        key = re.search('name="key" value="([^"]+)"', r.text)[1]
        r = c.post(
            url,
            data=dict(action="reserve", key=key, accept="on", complete="1"),
            follow_redirects=True,
        )
        self.assertIn("Settled", r.text)
        c.get("/logout")
        self.assertEqual(c.get("/card/LM-018").status_code, 403)

    def test_expiry_during_hold(self):
        self.d.grant(self.m, 500, "Birthday", "expiry", 1)
        params = dict(mid=self.mid, items=["ACC-CABLE"], use=True, method="COD")
        o = self.d.reserve("hold", params, True)
        self.d.today += timedelta(days=2)
        self.d.daily()
        self.assertEqual(wallet(self.m)["reserved"], 500)
        self.d.cancel(o)
        self.assertEqual(wallet(self.m)["available"], 0)

    def test_temporary_activation(self):
        m = self.d.members["LM-040"]
        o = next(o for o in self.d.orders if o["member_id"] == m["id"])
        self.d.pay(o)
        self.d.deliver(o, o["units"][0]["id"])
        self.assertEqual(wallet(m)["available"], 0)
        m["status"] = "Active"
        for u in o["units"]:
            self.d.activate(m, u, o)
        self.d.refresh(m)
        self.assertEqual(wallet(m)["available"], o["units"][0]["earn"])
        self.assertEqual(m["expected"], o["units"][1]["earn"])

    def test_consent_and_service(self):
        before = len(self.d.messages)
        self.d.notify(self.m, "Offers", "c1", "Offer", "Email", True)
        self.assertEqual(len(self.d.messages), before)
        self.d.notify(self.m, "Receipt", "r1", "Service")
        self.assertEqual(len(self.d.messages), before + 1)

    def test_partial_cancellation(self):
        params = dict(
            mid=self.mid,
            items=["ACC-CASE", "ACC-CABLE", "ACC-CABLE"],
            delivery="Standard",
        )
        o = self.d.reserve("partial", params)
        self.assertEqual(o["fee"], 0)
        for u in o["units"][1:]:
            self.d.cancel(o, u["id"], consent=True)
        self.assertEqual(o["fee"], 350)
        self.assertEqual(o["total"], 4350)

    def test_birthday_once(self):
        m = self.d.members["LM-018"]
        self.d.daily()
        grants = [g for g in m["grants"] if g["source"] == "Birthday"]
        self.assertEqual(len(grants), 1)
        self.assertEqual(grants[0]["qty"], 3750)
        self.assertEqual(
            grants[0]["expiry"], (self.d.today + timedelta(days=30)).isoformat()
        )
