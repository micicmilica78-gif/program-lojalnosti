"""Workflow regression checks for the six-phase V2.5 review."""

import unittest

import app
from tests import support as workspace
from loyalty import wallet


class RevisionTests(unittest.TestCase):
    def setUp(self):
        workspace.setup(self)
        self.client = app.app.test_client()
        workspace.sign_in(self.client)
        with self.client.session_transaction() as session:
            self.key = session["workspace"]
        self.mid = "LM-042"
        self.member["welcome"] = True

    @property
    def demo(self):
        return workspace.spaces[self.key]

    @property
    def member(self):
        return self.demo.members[self.mid]

    def submit(self, path, action, ok=True, **values):
        response = self.client.post(
            "/module/" + path,
            data={"action": action, "member_id": self.mid, **values},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual('role="alert" class="notice error"' not in response.text, ok)
        return response

    def correction(self, n, proof):
        self.submit(
            "customers/points",
            "request",
            kind="Correction",
            amount=n,
            proof=proof,
            reason="Adjustment",
        )

    def decide(self, ref, role, ok=True, **values):
        self.submit(
            "customers/requests",
            "decide",
            ok=ok,
            ref=ref,
            actor=role,
            reason="Checked",
            decision="Approve",
            **values,
        )

    def test_threshold_and_followup(self):
        self.correction(999, "A")
        self.assertEqual(self.demo.requests[0]["status"], "Posted")
        self.assertEqual(wallet(self.member)["available"], 999)
        self.decide("REQ-1", "Finance")
        self.assertEqual(wallet(self.member)["available"], 999)
        self.correction(1000, "B")
        self.assertEqual(wallet(self.member)["available"], 999)
        self.decide("REQ-2", "Store Manager")
        self.correction(-1000, "C")
        self.assertEqual(wallet(self.member)["available"], 1999)
        self.decide("REQ-3", "Finance")
        self.correction(-999, "D")
        self.assertEqual(wallet(self.member)["available"], 0)

    def test_split_adjustment_requires_approval(self):
        self.correction(600, "Case")
        self.correction(600, " case ")
        self.assertEqual(wallet(self.member)["available"], 600)
        self.assertEqual(self.demo.requests[0]["status"], "Open")

    def test_support_separation(self):
        self.submit(
            "customers/points",
            "request",
            kind="Suspend",
            employee="SUP-01",
            proof="Case",
            reason="Check",
            deadline="2027-01-01",
        )
        self.decide("REQ-1", "Store Manager", False)
        self.decide("REQ-1", "Customer Support", False, employee="SUP-01")
        self.decide("REQ-1", "Customer Support", employee="SUP-02")
        self.assertEqual(self.member["status"], "Suspended")

    def test_two_independent_holds(self):
        for n in ("one", "two"):
            self.demo.grant(self.member, 500, "Manual", n)
            self.demo.reserve(
                n, dict(mid=self.mid, items=["ACC-CABLE"], use=True), True
            )
        self.demo.revoke(self.member, "one", "Manual")
        self.assertEqual(self.demo.done["one"]["reservation"], "Cancelled")
        self.assertEqual(self.demo.done["two"]["reservation"], "Reserved")
        self.assertEqual(wallet(self.member)["reserved"], 500)
        self.assertEqual(wallet(self.member)["debt"], 0)
        self.assertIn(
            "data-recheck",
            self.client.get(
                "/module/payments/cart?member_id=LM-042&recheck="
                + self.demo.done["one"]["id"]
            ).text,
        )

    def test_private_history(self):
        html = self.client.get("/module/customers/portal?member_id=LM-042").text.split(
            "<main"
        )[-1]
        self.assertNotIn("LM-018", html)
        self.assertNotIn("/module/customers/membership-levels", html)
        self.assertIn("Your level history", html)

    def test_delivery_and_withdrawal(self):
        self.submit("customers/portal", "choices", OffersEmail="on")
        send = dict(
            kind="Offers",
            channel="Email",
            campaign="Case",
            reason="Offer",
            outcome="Pending",
        )
        self.submit("customers/notifications", "notify", **send)
        self.submit("customers/notifications", "notify", **send)
        self.assertEqual(sum(x["ref"] == "Case" for x in self.demo.messages), 1)
        msg = self.demo.messages[0]
        self.assertEqual(msg["status"], "Pending")
        self.submit(
            "customers/notifications", "retry", ref=msg["message_id"], outcome="Failed"
        )
        self.assertEqual(self.demo.messages[0]["status"], "Failed")
        self.submit("customers/portal", "choices")
        self.submit(
            "customers/notifications",
            "retry",
            ref=msg["message_id"],
            outcome="Sent",
            ok=False,
        )
        self.assertNotIn(
            ">Offer<", self.client.get("/module/customers/portal?member_id=LM-042").text
        )

    def test_store_holds_and_returns(self):
        d = self.demo
        sku = "ACC-PAD"
        before = d.available(sku)
        self.assertEqual(d.available(sku, "west"), 1)
        self.demo.grant(self.member, 500, "Manual", "award")
        o = d.reserve("west order", dict(mid=self.mid, store="west", items=[sku]))
        self.assertEqual(d.available(sku), before)
        with self.assertRaises(ValueError):
            d.quote(self.mid, ["ACC-CABLE"], store="west", reward=sku)
        d.cancel(o)
        o = d.reserve(
            "west reward",
            dict(mid=self.mid, store="west", items=["ACC-CABLE"], reward=sku),
            True,
        )
        d.pay(o)
        for u in o["units"]:
            d.deliver(o, u["id"])
        self.assertEqual(d.available(sku, "west"), 0)
        self.assertTrue(
            any(
                row["store"] == "west"
                for row in d.extract("2026-12-01", d.stamp, "All", "All")
            )
        )
        d.refund(o, o["units"][-1], "Resellable")
        self.assertEqual(d.available(sku, "west"), 1)
        self.assertEqual(d.available(sku), before)
        self.assertEqual(d.reconcile(), [])

    def test_store_forms(self):
        self.submit(
            "items/availability",
            "stock",
            sku="ACC-PAD",
            store="west",
            amount=1,
            reason="Demo restock",
            origin="inventory",
        )
        self.assertEqual(self.demo.available("ACC-PAD", "west"), 2)
        values = dict(
            sku="ACC-CABLE",
            qty=1,
            store="west",
            pos="yes",
            simulate=1,
            buyer="member",
            method="Cash",
            delivery="Pickup",
        )
        self.submit("payments/pos", "quote", cashier="TEAM-005", ok=False, **values)
        r = self.submit("payments/pos", "quote", cashier="TEAM-006", **values)
        self.assertIn("West Branch", r.text)
        self.assertEqual(next(iter(self.demo.drafts.values()))[1]["store"], "west")

    def test_warranty_shipping_basis(self):
        d = self.demo
        params = dict(
            mid=self.mid, items=["ACC-CASE", "WAR-01"], delivery="Standard", bank=True
        )
        q = d.quote(**params)
        self.assertEqual(
            (q["cash"], q["basis"], q["shipping_base"], q["fee"], q["earn"], q["bank"]),
            (4000, 4000, 6000, 0, 80, False),
        )
        self.assertEqual(d.quote(**params, gift=1001)["fee"], 350)
        o = d.reserve("warranty", params)
        d.rules["warranty_for_shipping"] = False
        self.assertEqual(d.quote(**params)["fee"], 350)
        d.cancel(o, o["units"][1]["id"], consent=True)
        self.assertEqual((o["fee"], o["shipping_base"]), (350, 4000))

    def test_navigation_and_old_links(self):
        from flask import url_for

        links = app.app.jinja_env.globals["program_links"]
        visible = set()
        with app.app.test_request_context():
            for module, info in app.MODULES.items():
                self.assertNotIn("Program tools", info["categories"])
                for group in info["categories"].values():
                    for title in group:
                        visible.add(url_for(links[module, title]))
            self.assertEqual(len(visible), 76)
            for path, endpoint in workspace.OLD_LINKS.items():
                response = self.client.get("/module/" + path + "?member_id=LM-042")
                self.assertEqual(
                    response.location, url_for(endpoint, member_id="LM-042")
                )
        self.assertEqual(
            self.client.get("/module/reports").location, "/module/reports/sales-summary"
        )
        for path in (
            "items/availability",
            "payments/cart",
            "payments/pos",
            "customers/portal",
            "reports/custom-reports",
            "reports/reporting-timeframes",
            "reports/membership-growth",
            "reports/customer-acquisition",
            "reports/audit",
            "settings/security",
        ):
            self.assertIn("/module/" + path, visible)
        for path in (
            "staff/schedule",
            "payments/invoices",
            "items/brands",
            "settings/devices",
        ):
            self.assertNotIn("/module/" + path, visible)
        self.assertIn(
            "Registration", self.client.get("/module/reports/customer-acquisition").text
        )
        self.assertIn(
            "Cumulative membership",
            self.client.get("/module/reports/membership-growth").text,
        )

    def test_profile_can_revoke(self):
        token = self.demo.issue_card(self.member)["token"]
        self.submit("customers/profiles", "revoke")
        with self.assertRaises(ValueError):
            self.demo.scan(token, "attempt", "TEAM-005")

    def test_pickup_from_member_catalog(self):
        mid = "LM-035"
        html = self.client.get(
            "/module/customers/catalog?member_id=" + mid + "&mode=member&store=west"
        ).text
        self.assertIn("pickup=ACC-PAD", html)
        self.assertNotIn("Manage offer", html)
        self.assertNotIn(
            "Eligible balance", self.client.get("/module/customers/catalog").text
        )
        fields = dict(
            member_id=mid,
            store="west",
            buyer="member",
            pos="yes",
            cashier="TEAM-006",
            simulate=1,
            pickup_only=1,
            reward="ACC-PAD",
            rewards=1,
            delivery="Pickup",
            method="Cash",
        )
        self.submit("payments/pos", "quote", **fields)
        key, (params, quote, *_) = next(iter(self.demo.drafts.items()))
        self.assertEqual(params["items"], [])
        self.assertEqual((quote["total"], quote["reward_points"]), (0, 500))
        self.submit("payments/pos", "reserve", member_id=mid, key=key, ok=False)
        self.submit(
            "payments/pos", "reserve", member_id=mid, key=key, accept=1, complete=1
        )
        self.assertEqual(self.demo.available("ACC-PAD", "west"), 0)
        self.assertEqual(self.demo.done[key]["units"][0]["state"], "Delivered")
        with self.assertRaises(ValueError):
            self.demo.quote(mid, [], reward="ACC-PAD", location="Online Store")

    def test_member_forms_and_history(self):
        for view in ("register", "portal"):
            html = self.client.get("/module/customers/" + view).text
            self.assertNotIn('id="demoMember"', html)
            self.assertNotIn("Demo SMS code · 123456", html)
        self.assertIn('class="event-detail"', html)
        self.assertNotIn(">Actor</th>", html)
        for evidence in ("Student index", "Enrollment certificate"):
            self.submit("customers/student", "student", reason=evidence)
        self.assertEqual(len(self.member["student_history"]), 2)
        self.assertEqual(
            sum(g["qty"] for g in self.member["grants"] if g["source"] == "Student"),
            2000,
        )
        self.assertEqual(self.demo.goods["ACC-KIT"]["price"], 1200)
        self.assertEqual(self.demo.rewards["ACC-KIT"]["points"], 1000)
        self.assertEqual(self.demo.goods["DEMO-10K"]["price"], 10000)

    def test_reversal_protects_uncertain_and_captured_orders(self):
        for status in ("Checking", "Confirmed"):
            with self.subTest(status=status):
                d = workspace.factory()
                m = d.members[self.mid]
                m["welcome"] = True
                d.grant(m, 500, "Manual", "source")
                order = d.reserve(
                    "protected", dict(mid=self.mid, items=["ACC-CABLE"], use=True), True
                )
                if status == "Checking":
                    order.update(reservation="Checking", unknown=d.clock(), checks=1)
                else:
                    d.pay(order)
                d.revoke(m, "source", "Manual")
                self.assertEqual(order["reservation"], status)
                self.assertEqual(wallet(m)["debt"], 500)
                self.assertNotIn("recheck", order)
                if status == "Checking":
                    self.assertEqual(wallet(m)["reserved"], 500)
                    d.cancel(order, reason="Failed")
                    self.assertEqual(wallet(m)["debt"], 0)
                else:
                    d.deliver(order, order["units"][0]["id"])
                    self.assertEqual(order["reservation"], "Settled")

    def test_retry_keeps_one_message_and_no_extra_benefits(self):
        self.submit("customers/portal", "choices", NewsletterPush="on")
        self.submit(
            "customers/notifications",
            "notify",
            kind="Newsletter",
            channel="Push",
            campaign="Campaign A",
            reason="New arrivals",
            outcome="Failed",
        )
        before = (len(self.demo.messages), len(self.demo.events), wallet(self.member))
        ref = self.demo.messages[0]["message_id"]
        self.submit("customers/notifications", "retry", ref=ref, outcome="Sent")
        self.submit(
            "customers/notifications", "retry", ref=ref, outcome="Sent", ok=False
        )
        self.assertEqual(
            (len(self.demo.messages), len(self.demo.events), wallet(self.member)),
            before,
        )
        self.assertEqual(self.demo.messages[0]["attempts"], 2)
        self.assertEqual(self.demo.messages[0]["status"], "Sent")

    def test_support_escalation_and_reactivation(self):
        self.submit(
            "customers/points",
            "request",
            kind="Correction",
            amount=100,
            actor="Inventory Associate",
            reason="Wrong role",
            proof="Evidence",
            ok=False,
        )
        self.submit(
            "customers/points",
            "request",
            kind="Merge",
            target="LM-035",
            proof="case",
            reason="Missing checks",
            ok=False,
        )
        self.submit(
            "customers/points",
            "request",
            kind="Suspend",
            employee="SUP-02",
            proof="case",
            reason="Account check",
            deadline="2027-01-01",
        )
        self.decide("REQ-1", "Customer Support", employee="SUP-01")
        self.submit(
            "customers/points",
            "request",
            kind="Reactivate",
            employee="SUP-01",
            proof="resolution",
            reason="Checks complete",
        )
        self.decide("REQ-2", "Customer Support", employee="SUP-02")
        self.assertEqual(self.member["status"], "Active")
        self.assertEqual(self.demo.requests[0]["reviewer"], "SUP-02")

    def test_module_landings_and_rendered_links(self):
        from flask import url_for

        endpoints = {
            "items": "item_library",
            "payments": "all_transactions_page",
            "customers": "customer_directory_page",
            "reports": "sales_summary_page",
            "staff": "team_members_page",
            "settings": "personal_information_page",
        }
        self.assertEqual(set(endpoints), set(app.MODULES))
        welcome = self.client.get("/welcome-page").text
        with app.app.test_request_context():
            for module, endpoint in endpoints.items():
                path = "/module/" + module
                self.assertIn('href="' + path + '"', welcome)
                self.assertEqual(self.client.get(path).location, url_for(endpoint))
                html = self.client.get(path, follow_redirects=True).text
                for group in app.MODULES[module]["categories"].values():
                    for title in group:
                        link = app.app.jinja_env.globals["program_links"][module, title]
                        self.assertIn('href="' + url_for(link) + '"', html)

    def test_approved_shipping_rule_keeps_old_order(self):
        params = dict(mid=self.mid, items=["ACC-CASE", "WAR-01"], delivery="Standard")
        self.demo.reserve("existing", params)
        self.submit(
            "reports/budgets",
            "simulate",
            warranty="Exclude",
            level=0,
            rate=200,
            use=60,
            volume=1000000,
            margin=120000,
            shipping=5000,
            reason="Warranty policy",
        )
        self.assertTrue(self.demo.rules["warranty_for_shipping"])
        self.submit("reports/budgets", "apply_rule", ref="SIM-1", reason="Approved")
        self.assertFalse(self.demo.rules["warranty_for_shipping"])
        self.assertEqual(self.demo.quote(**params)["fee"], 350)
        previous = self.demo.done["existing"]
        self.assertEqual((previous["fee"], previous["shipping_base"]), (0, 6000))

    def test_second_hold_reversal_and_new_quote(self):
        for name in ("first", "second"):
            self.demo.grant(self.member, 500, "Manual", name)
            self.demo.reserve(
                name, dict(mid=self.mid, items=["ACC-CABLE"], use=True), True
            )
        self.demo.revoke(self.member, "second", "Manual")
        self.assertEqual(self.demo.done["first"]["reservation"], "Reserved")
        self.assertEqual(self.demo.done["second"]["reservation"], "Cancelled")
        revised = self.demo.done["second"]["recheck"]
        quote = self.demo.quote(**revised)
        self.assertEqual((quote["credit"], quote["total"]), (0, 1000))
        self.assertEqual(wallet(self.member)["reserved"], 500)
