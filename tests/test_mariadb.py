"""Opt-in integration checks for a dedicated, disposable MariaDB schema."""

import os
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from sqlalchemy import exc as sa_exc
from secrets import token_hex
from unittest.mock import patch
from flask import url_for
from werkzeug.security import check_password_hash, generate_password_hash
from app import app, MODULES
from database import transaction
from init_database import initialize
from loyalty_service import ProgramStore

database_name = os.getenv("LOYALTY_TEST_DATABASE", "")


@unittest.skipUnless(
    database_name.startswith("rs_test")
    and database_name == os.getenv("LOYALTY_DB_NAME"),
    "Set both database names to a disposable rs_test schema",
)
class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize()
        cls.config = patch.dict(app.config, TESTING=True)
        cls.config.start()
        cls.addClassCleanup(cls.config.stop)
        cls.password = token_hex(14)
        cls.user = "admin-" + token_hex(5)
        with transaction() as db:
            cls.admin = db.insert(
                "Administrators",
                dict(
                    admin_email=cls.user + "@example.test",
                    admin_first_name="Test",
                    admin_last_name="User",
                    username=cls.user,
                    password_hash=generate_password_hash(cls.password),
                ),
            )
        cls.client = cls.login(cls.user)
        with app.test_request_context():
            cls.urls = [
                url_for(app.jinja_env.globals["program_links"][area, name])
                for area, info in MODULES.items()
                for group in info["categories"].values()
                for name in group
            ]

    @classmethod
    def login(cls, user):
        client = app.test_client()
        client.get("/")
        with client.session_transaction() as s:
            csrf = s["csrf"]
        response = client.post(
            "/", data=dict(username=user, password=cls.password, csrf=csrf)
        )
        assert response.status_code == 302
        return client

    def post(self, path, client=None, **values):
        client = client or self.client
        with client.session_transaction() as s:
            values["csrf"] = s["csrf"]
        values.setdefault("event_id", token_hex(12))
        response = client.post("/module/" + path, data=values)
        self.assertIn(response.status_code, (200, 302), response.text[:130])
        error = re.search('role="alert" class="notice error">([^<]+)', response.text)
        self.assertIsNone(error, error[1] if error else path)
        return response

    def setUp(self):
        self.sku = "TEST-" + token_hex(5)
        self.post(
            "items/categories",
            categoryName=self.sku,
            categoryStatus="Active",
            categoryDescription="Hardware",
            categoryIcon="M",
        )
        self.post(
            "items/item-library",
            productName="Test Product",
            productSKU=self.sku,
            productCategory=self.sku,
            productPrice="60000",
            productStatus="Active",
            productBrand="Other",
            productStock=12,
            eligible=1,
        )
        self.post(
            "customers/register",
            action="register",
            full=1,
            email=self.sku + "@example.test",
            phone="381" + str(int(token_hex(4), 16)).zfill(10),
            verify=1,
            otp="123456",
            first="Test",
            last="Member",
            dob="1990-01-01",
            terms=1,
            access=1,
        )
        with transaction() as db:
            row = db.list("Members", {"member_email": self.sku + "@example.test"})[0]
            self.pk = row["member_id"]
            store = ProgramStore(db, self.admin)
            store.load()
            self.mid = store.by_id[self.pk]["id"]
            db.insert(
                "User_Accounts",
                dict(
                    member_id=self.pk,
                    admin_id=self.admin,
                    username=self.sku,
                    password_hash=generate_password_hash(self.password),
                ),
            )
        self.member = self.login(self.sku)

    def quote(self, pos=True, qty=1, use=False, reward=""):
        data = dict(
            member_id=self.mid,
            action="quote",
            buyer="member",
            reward=reward,
            sku=self.sku,
            qty=qty,
            rewards=1,
            method="Card",
            delivery="Pickup",
        )
        if use:
            data["use"] = "on"
        if pos:
            self.assertEqual(self.member.get("/account").status_code, 200)
            with transaction() as db:
                store = ProgramStore(db, self.admin)
                store.load()
                data.update(
                    scan=store.by_id[self.pk]["card"]["token"],
                    cashier=f"ADMIN-{self.admin}-primary",
                    pos="yes",
                )
        r = self.post("payments/pos" if pos else "payments/cart", **data)
        return re.search('name="key" value="([^"]+)"', r.text)[1]

    def pay(self, key, pos=True):
        return self.post(
            "payments/pos" if pos else "payments/cart",
            action="reserve",
            member_id=self.mid,
            accept=1,
            complete=1,
            key=key,
            event_id=key,
        )

    def balance(self):
        with transaction() as db:
            return db.points_balance(self.pk)

    def test_guest_and_business_receipts_do_not_award_points(self):
        for buyer in ("guest", "business"):
            response = self.post(
                "payments/pos",
                buyer=buyer,
                action="quote",
                sku=self.sku,
                qty=1,
                method="Card",
                delivery="Pickup",
                pos="yes",
                cashier=f"ADMIN-{self.admin}-primary",
            )
            key = re.search('name="key" value="([^"]+)"', response.text)[1]
            self.post(
                "payments/pos", action="reserve", complete=1, key=key, event_id=key
            )
            with transaction() as db:
                d = ProgramStore(db, self.admin).load()
                o = d.done[key]
                self.assertEqual(o["member_id"], "")
                self.assertEqual(o["params"]["regular"], buyer == "guest")
                self.assertEqual(o["earn"], 0)
                self.assertEqual(o["units"][0]["state"], "Delivered")
                db.cursor.execute(
                    "SELECT member_id FROM transactions WHERE event_ref=%s", (key,)
                )
                self.assertIsNone(db.cursor.fetchone()["member_id"])
        self.assertEqual(self.balance(), 0)

    def test_member_operations_round_trip(self):
        from program_actions import _open_request, _record_choices
        from loyalty import shift

        with transaction() as db:
            store = ProgramStore(db, self.admin)
            d = store.load()
            m = d.members[self.mid]
            _record_choices(
                d, m, self.mid, {"OffersEmail": "on", "NewsletterSMS": "on"}
            )
            _open_request(
                d,
                m,
                self.mid,
                {"kind": "Correction", "amount": "12", "proof": self.sku},
                "Documented opening adjustment",
            )
            m["student_history"] = [
                [d.now(), "Verification", d.actor, shift(d.today, 12).isoformat()]
            ]
            d.alarms.append([d.stamp, d.actor, "Test issue", self.mid])
            idx = len(d.alarms) - 1
            d.decisions[idx] = [d.now(), d.actor, "Resolved"]
            store.save(d)
        with transaction() as db:
            after = ProgramStore(db, self.admin).load()
            m = after.members[self.mid]
            self.assertEqual(m["choices"], [["Offers", "Email"], ["Newsletter", "SMS"]])
            self.assertEqual(m["student_until"], shift(after.today, 12).isoformat())
            self.assertEqual(after.decisions[idx][2], "Resolved")
            self.assertEqual(after.requests[0]["date"], after.stamp)
            self.assertEqual(after.requests[0]["amount"], 12)
            self.assertEqual(after.requests[0]["status"], "Posted")
            self.assertEqual(db.points_balance(self.pk), 12)
            self.assertEqual(m["grants"][-1]["ref"], after.requests[0]["id"])

    def test_repeated_item_reviews_and_gift_allocation(self):
        key = self.quote(qty=2)
        self.pay(key)
        with transaction() as db:
            store = ProgramStore(db, self.admin)
            d = store.load()
            m = d.members[self.mid]
            unit = d.done[key]["units"][0]
            for message in ("First ordinary review", "Second ordinary review"):
                d.review(m, unit, message, 4, False, False)
            store.save(d)
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            comments = [r for r in d.reviews if r["unit"] == unit["id"]]
            self.assertEqual(
                [r["text"] for r in comments],
                ["Second ordinary review", "First ordinary review"],
            )
            self.assertTrue(
                all(
                    r["sku"] == self.sku and r["order"] == d.done[key]["id"]
                    for r in comments
                )
            )
        response = self.post(
            "payments/cart",
            member_id=self.mid,
            action="quote",
            buyer="member",
            sku=self.sku,
            qty=2,
            gift=201,
            method="Card",
            delivery="Pickup",
        )
        key = re.search('name="key" value="([^"]+)"', response.text)[1]
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            p, q, _, _ = d.drafts[key]
            self.assertEqual(q, d.quote(**p))
            self.assertEqual(q["gift"], 201)
            self.assertEqual(sum(u["gift"] for u in q["units"]), 201)
            self.assertEqual(q["cash"], q["basis"] - 201)

    def test_offline_retry(self):
        key = self.quote()
        self.post(
            "payments/pos",
            action="reserve",
            member_id=self.mid,
            complete=1,
            key=key,
            event_id=key,
            outage="manual",
        )
        with transaction() as db:
            store = ProgramStore(db, self.admin)
            d = store.load()
            uid = d.done[key]["units"][0]["id"]
            self.assertFalse(d.pending_sync[uid]["done"])
            self.assertEqual(db.points_balance(self.pk), 0)
            d.retry_sync(uid)
            store.save(d)
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            self.assertTrue(d.pending_sync[uid]["done"])
            self.assertEqual(db.points_balance(self.pk), 1200)

    def test_purchase_retry_refund(self):
        key = self.quote(qty=2)
        self.pay(key)
        self.pay(key)
        self.assertEqual(self.balance(), 2400)
        with transaction() as db:
            o = ProgramStore(db, self.admin).load().done[key]
            self.assertEqual(len(db.list("Transactions", dict(member_id=self.pk))), 1)
            self.assertEqual(
                db.get("Members", self.pk)["membership_tier_id"],
                db.list("Membership_Tiers")[1]["membership_tier_id"],
            )
        self.post(
            "payments/orders/all",
            action="return",
            member_id=self.mid,
            order=o["id"],
            unit=o["units"][0]["id"],
            reason="Returned",
            restock=1,
        )
        self.assertEqual(self.balance(), 1200)
        self.assertIn(o["id"].replace("ORD-", "TXN-"), self.member.get("/account").text)
        with transaction() as db:
            store = ProgramStore(db, self.admin)
            d = store.load()
            o = d.done[key]
            with self.assertRaises(ValueError):
                d.refund(o, o["units"][0], "Repeat")
            self.assertEqual(d.members[self.mid]["tier"], 0)
            self.assertEqual(d.stock[self.sku], 11)
            self.assertEqual(
                sum(t["amount_rsd"] for t in d.sales() if t["member_id"] == self.mid),
                60000,
            )
        for path in self.urls:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_online_delivery(self):
        key = self.quote(False)
        self.pay(key, False)
        self.assertEqual(self.balance(), 0)
        with transaction() as db:
            o = ProgramStore(db, self.admin).load().done[key]
        self.post(
            "payments/orders/all",
            action="deliver",
            member_id=self.mid,
            order=o["id"],
            unit=o["units"][0]["id"],
        )
        self.assertEqual(o["units"][0]["discount"], 1200)
        self.assertEqual(self.balance(), 1176)

    def test_competing_tills(self):
        self.pay(self.quote())
        keys = [self.quote(use=True) for _ in range(2)]

        def reserve(key):
            try:
                with transaction() as db:
                    store = ProgramStore(db, self.admin)
                    d = store.load()
                    params, q, scan, cashier = d.drafts[key]
                    if d.quote(**params) != q:
                        return False
                    d.reserve(key, params, True, scan, cashier)
                    store.save(d)
                    return True
            except ValueError:
                return False

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(reserve, keys)), 1)
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            self.assertEqual(
                sum(o["credit"] for o in d.orders if o["member_id"] == self.mid), 1200
            )

    def test_access_and_raw_tables(self):
        self.assertEqual(self.member.get("/manage").status_code, 403)
        self.assertEqual(self.member.get("/card/" + self.mid).status_code, 200)
        self.assertEqual(self.member.get("/card/unknown").status_code, 403)
        with self.client.session_transaction() as s:
            csrf = s["csrf"]
        for table in ("Transactions", "Points_Ledger", "Refunds", "Members"):
            self.assertEqual(
                self.client.post(
                    "/manage/" + table, data=dict(csrf=csrf, action="delete")
                ).status_code,
                403,
            )
        self.assertEqual(self.client.get("/module/items/brands").status_code, 404)
        self.assertEqual(
            self.client.post("/module/items/categories", data={}).status_code, 400
        )

    def test_settings_and_text(self):
        self.post("settings/notifications", inventory="on")
        text = self.client.get("/module/settings/notifications").text
        self.assertIn('name="inventory" type="checkbox" checked', text)
        self.assertNotIn('name="sales" type="checkbox" checked', text)
        self.post(
            "settings/my-business", businessName="Store One", branchName="Branch One"
        )
        self.assertIn("Store One", self.client.get("/module/items/item-library").text)
        with transaction() as db:
            db.update(
                "Administrators", self.admin, dict(admin_first_name="Team Member")
            )
        self.assertIn(
            'value="Team Member"',
            self.client.get(f"/manage/Administrators?edit={self.admin}").text,
        )

    def test_atomic_rollback(self):
        key = self.quote()
        with self.assertRaisesRegex(RuntimeError, "Test rollback"):
            with transaction() as db:
                store = ProgramStore(db, self.admin)
                d = store.load()
                params, q, scan, cashier = d.drafts[key]
                o = d.reserve(key, params, True, scan, cashier)
                d.pay(o)
                d.deliver(o, o["units"][0]["id"])
                store.save(d)
                raise RuntimeError("Test rollback")
        self.assertEqual(self.balance(), 0)
        self.pay(key)
        self.assertEqual(self.balance(), 1200)

    def test_independent_approval(self):
        self.post(
            "customers/points",
            member_id=self.mid,
            action="request",
            kind="Correction",
            amount=2000,
            proof=self.sku,
            reason="Checked",
        )
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            req = next(r for r in d.requests if r["mid"] == self.mid)
        with self.client.session_transaction() as s:
            csrf = s["csrf"]
        r = self.client.post(
            "/module/customers/requests",
            data=dict(
                member_id=self.mid,
                action="decide",
                decision="Approve",
                actor="Finance",
                ref=req["id"],
                reason="Checked",
                event_id=token_hex(),
                csrf=csrf,
            ),
        )
        self.assertIn('role="alert" class="notice error"', r.text)
        self.assertEqual(self.balance(), 0)

    def test_spend_and_reward_links(self):
        self.pay(self.quote())
        self.post(
            "customers/catalog",
            action="catalog",
            member_id=self.mid,
            sku=self.sku,
            points=500,
            tier=0,
            limit=3,
            cost=100,
            match="",
            start="2020-01-01",
            end="2099-12-31",
            channel="All",
            active="on",
            reason="Approved",
        )
        self.pay(self.quote(reward=self.sku))
        self.pay(self.quote(use=True))
        with transaction() as db:
            rewards = db.list("Redeemed_Rewards", dict(member_id=self.pk))
            self.assertEqual(len(rewards), 1)
            db.cursor.execute(
                "SELECT points_amount FROM redeemed_discounts d JOIN points_ledger p ON d.change_id=p.change_id WHERE p.member_id=%s",
                (self.pk,),
            )
            self.assertEqual(db.cursor.fetchone()["points_amount"], -1900)
            self.assertEqual(
                db.get("Points_Ledger", rewards[0]["change_id"])["points_amount"], -500
            )

    def test_login_after_purchase_and_links(self):
        key = self.quote()
        self.pay(key)
        with transaction() as db:
            o = ProgramStore(db, self.admin).load().done[key]
            pk = db.list("Transactions", dict(member_id=self.pk))[0]["transaction_id"]
        client = self.login(self.user)
        ref = o["id"].replace("ORD-", "TXN-")
        self.assertIn(
            ref,
            client.get(
                f"/module/payments/transaction-details?transaction_id={pk}"
            ).text,
        )
        self.assertIn(
            self.mid, client.get(f"/module/customers/profiles?member_id={self.pk}").text
        )
        self.assertIn(ref, client.get("/module/reports/sales-summary").text)

    def test_supplementary_checkout_and_main_refund(self):
        with transaction() as db:
            pid = db.list("Products", {"sku": self.sku})[0]["product_id"]
            db.update("Products", pid, dict(price=1049))
            cid = db.list("Sales_Channels", {"channel_type": "Store"})[0][
                "sales_channel_id"
            ]
        client = app.test_client()
        login = client.get("/course/")
        token = re.search('name="csrf" value="([^"]+)"', login.text)[1]
        response = client.post(
            "/course/", data=dict(username=self.user, password=self.password, csrf=token)
        )
        self.assertEqual(response.status_code, 302)
        path = "/course/manage/purchase"
        form = client.get(path)
        data = dict(
            csrf=re.search('name="csrf" value="([^"]+)"', form.text)[1],
            member=self.pk,
            product=pid,
            channel=cid,
            payment_result="Successful",
        )
        for quantity, error in (
            ("abc", "Enter a valid quantity."),
            ("0", "Number is outside the allowed range."),
            ("101", "Maximum quantity is 100."),
        ):
            with self.subTest(quantity=quantity):
                response = client.post(path, data=dict(data, quantity=quantity))
                self.assertEqual(response.status_code, 200)
                self.assertIn(error, response.text)
                with transaction() as db:
                    self.assertFalse(db.list("Transactions", dict(member_id=self.pk)))
                    self.assertEqual(db.points_balance(self.pk), 0)
                    self.assertEqual(ProgramStore(db, self.admin).load().stock[self.sku], 12)
        response = client.post(path, data=dict(data, quantity="2"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.balance(), 41)
        with transaction() as db:
            store = ProgramStore(db, self.admin)
            domain = store.load()
            order = next(o for o in domain.orders if o["member_id"] == self.mid)
            self.assertTrue(
                all(
                    g["expiry"] == ""
                    for g in domain.members[self.mid]["grants"]
                    if g["source"] == "Purchase"
                )
            )
        self.post(
            "payments/orders/all",
            action="return",
            member_id=self.mid,
            order=order["id"],
            unit=order["units"][0]["id"],
            reason="Return",
            restock=1,
        )
        self.assertEqual(self.balance(), 20)

    def test_reject_conflicting_owners_and_missing_grants(self):

        self.pay(self.quote())
        with transaction() as db:
            tid = db.list("Transactions", {"member_id": self.pk})[0]["transaction_id"]
            for statement, values in [
                (
                    "UPDATE point_changes SET transaction_id=%s WHERE item_ref IN (SELECT unit_ref FROM transaction_items WHERE transaction_id=%s)",
                    (tid, tid),
                ),
                (
                    "UPDATE point_changes SET grant_code='missing' WHERE item_ref IN (SELECT unit_ref FROM transaction_items WHERE transaction_id=%s)",
                    (tid,),
                ),
                (
                    "UPDATE point_grants SET expires_on='2099-12-31' WHERE member_id=%s AND source='Purchase'",
                    (self.pk,),
                ),
                (
                    "INSERT INTO workflow_events(event_type,external_reference,occurred_at,member_id,transaction_id) VALUES('test',%s,NOW(),%s,%s)",
                    (self.sku, self.pk, tid),
                ),
            ]:
                with self.assertRaises(sa_exc.DBAPIError):
                    db.cursor.execute(statement, values)

    def test_dispatch_review_and_reversal(self):
        key = self.quote(False)
        self.pay(key, False)
        with transaction() as db:
            order = ProgramStore(db, self.admin).load().done[key]
        for action in ("send", "deliver"):
            self.post(
                "payments/orders/all",
                action=action,
                member_id=self.mid,
                order=order["id"],
                unit=order["units"][0]["id"],
            )
        with transaction() as db:
            store = ProgramStore(db, self.admin)
            d = store.load()
            unit = d.done[key]["units"][0]
            self.assertTrue(unit["sent"])
            d.review(d.members[self.mid], unit, "Test review", 5, True, True)
            d.moderate(d.reviews[0], "Approved", "Checked")
            store.save(d)
        self.assertEqual(self.balance(), 1276)
        with transaction() as db:
            store = ProgramStore(db, self.admin)
            d = store.load()
            self.assertTrue(d.reviews[0]["award_date"])
            d.refund(d.done[key], d.done[key]["units"][0], "Item returned")
            store.save(d)
        with transaction() as db:
            self.assertTrue(ProgramStore(db, self.admin).load().reviews[0]["reversed"])
        self.assertEqual(self.balance(), 0)

    def raw_post(self, path, **values):
        with self.client.session_transaction() as s:
            values["csrf"] = s["csrf"]
        values.setdefault("event_id", token_hex(12))
        return self.client.post("/module/" + path, data=values)

    def one(self, sql, *args):
        with transaction() as db:
            db.cursor.execute(sql, args)
            return db.cursor.fetchone()

    def test_campaign_follows_renamed_category_and_blocks_removal(self):
        category = self.one(
            "SELECT category_id FROM product_categories WHERE category_name=%s",
            self.sku,
        )["category_id"]
        today = date.today().isoformat()
        self.post(
            "items/promotions",
            action="promo",
            reason="Category campaign",
            sku=self.sku,
            category=self.sku,
            channel="All",
            tier=0,
            pct=10,
            budget=100,
            priority=1,
            limit=3,
            start=today,
            end=today,
        )
        campaign = self.one("SELECT * FROM campaigns WHERE sku=%s", self.sku)
        self.assertEqual(campaign["category_id"], category)
        self.assertNotIn("category_name", campaign)
        renamed = self.sku + "-R"
        self.post(
            "items/categories",
            categoryEditId=str(category),
            categoryName=renamed,
            categoryStatus="Active",
            categoryDescription="Hardware",
            categoryIcon="M",
        )
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            promo = next(x for x in d.promos if x["sku"] == self.sku)
            self.assertEqual(promo["category"], renamed)
        other = "OTHER-" + token_hex(4)
        self.post(
            "items/categories",
            categoryName=other,
            categoryStatus="Active",
            categoryDescription="",
            categoryIcon="M",
        )
        product = self.one("SELECT product_id FROM products WHERE sku=%s", self.sku)
        self.post(
            "items/item-library",
            productId=str(product["product_id"]),
            productName="Test Product",
            productSKU=self.sku,
            productCategory=other,
            productPrice="60000",
            productStatus="Active",
            productBrand="Other",
            productStock=12,
            eligible=1,
        )
        response = self.raw_post(
            "items/categories", categoryEditId=str(category), archive=1
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Remove the category from promotions", response.text)
        self.assertTrue(
            self.one(
                "SELECT 1 AS found FROM product_categories WHERE category_id=%s",
                category,
            )
        )

    def test_category_name_limits_and_retry(self):
        def create(name):
            return self.raw_post(
                "items/categories",
                categoryName=name,
                categoryStatus="Active",
                categoryDescription="Boundary test",
                categoryIcon="M",
            )

        def count():
            return self.one("SELECT COUNT(*) AS n FROM product_categories")["n"]

        page = self.client.get("/module/items/categories")
        self.assertRegex(page.text, r'id="categoryName"[^>]*maxlength="100"')
        before = count()
        name = self.sku.ljust(100, "x")
        for invalid in ("", "   ", name + "x"):
            with self.subTest(length=len(invalid)):
                response = create(invalid)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.text, "Check name and status.")
                self.assertEqual(count(), before)
        self.assertEqual(create(name).status_code, 302)
        row = self.one(
            "SELECT category_id, category_name FROM product_categories WHERE category_name=%s",
            name,
        )
        self.assertEqual(row["category_name"], name)
        duplicate = create(name.swapcase())
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(duplicate.text, "Duplicate category.")
        self.assertEqual(count(), before + 1)
        for status in (302, 400):
            response = self.raw_post(
                "items/categories", categoryEditId=row["category_id"], archive=1
            )
            self.assertEqual(response.status_code, status)
            self.assertEqual(count(), before)
        self.assertEqual(response.text, "Category not found.")

    def test_category_with_existing_product_cannot_be_removed(self):
        query = (
            "SELECT c.category_id, c.category_name, p.product_id "
            "FROM product_categories c JOIN products p ON p.category_id=c.category_id "
            "WHERE p.sku=%s"
        )
        row = self.one(query, self.sku)
        response = self.raw_post(
            "items/categories", categoryEditId=row["category_id"], archive=1
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.text, "Move products before removing a category.")
        self.assertEqual(self.one(query, self.sku), row)

    def test_product_price_and_stock_limits(self):
        def create(sku, price, stock):
            return self.raw_post(
                "items/item-library",
                productName="Limits",
                productSKU=sku,
                productCategory=self.sku,
                productPrice=price,
                productStatus="Active",
                productBrand="Other",
                productStock=stock,
            )

        sku = self.sku + "-INVALID"
        for price, stock in (
            ("abc", 1), (0, 1), (10**9 + 1, 1), (1, -1), (1, 10**8 + 1)
        ):
            with self.subTest(price=price, stock=stock):
                self.assertEqual(create(sku, price, stock).status_code, 400)
                with transaction() as db:
                    self.assertFalse(db.list("Products", dict(sku=sku)))
        for price, stock in ((1, 0), (10**9, 10**8)):
            with self.subTest(price=price, stock=stock):
                sku = f"{self.sku}-{price}"
                self.assertEqual(create(sku, price, stock).status_code, 302)
                with transaction() as db:
                    row = db.list("Products", dict(sku=sku))[0]
                    self.assertEqual(row["price"], price)
                    self.assertEqual(ProgramStore(db, self.admin).load().stock[sku], stock)

    def test_missing_category_is_reported_precisely(self):
        for pk in ("999999999", "abc"):
            response = self.raw_post("items/categories", categoryEditId=pk, archive=1)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.text, "Category not found.")

    def test_scanned_quote_takes_member_from_card_scan(self):
        scanned, online = self.quote(), self.quote(False)
        row = self.one(
            "SELECT member_code,scan_token FROM checkout_quotes WHERE quote_code=%s",
            scanned,
        )
        self.assertIsNone(row["member_code"])
        self.assertTrue(row["scan_token"])
        row = self.one(
            "SELECT member_code,scan_token FROM checkout_quotes WHERE quote_code=%s",
            online,
        )
        self.assertEqual((row["member_code"], row["scan_token"]), (self.mid, None))
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            self.assertEqual(d.drafts[scanned][0]["mid"], self.mid)
            with self.assertRaises(sa_exc.DBAPIError):
                db.cursor.execute(
                    "UPDATE checkout_quotes SET member_code=%s WHERE quote_code=%s",
                    (self.mid, scanned),
                )

    def test_mounted_logins_keep_separate_sessions(self):
        client = self.login(self.user)
        response = client.get("/course/")
        self.assertEqual(response.status_code, 200)
        token = re.search('name="csrf" value="([^"]+)"', response.text)[1]
        response = client.post(
            "/course/",
            data=dict(username=self.sku, password=self.password, csrf=token),
            follow_redirects=True,
        )
        self.assertEqual(response.request.path, "/course/home")
        self.assertIn("Member account", response.text)
        self.assertEqual(client.get("/course/manage/purchase").status_code, 403)
        self.assertEqual(client.get("/course/member/activity").status_code, 200)
        self.assertEqual(client.get("/manage").status_code, 200)
        token = re.search('name="csrf" value="([^"]+)"', response.text)[1]
        self.assertEqual(
            client.post("/course/logout", data=dict(csrf=token)).status_code, 302
        )
        self.assertEqual(client.get("/course/home").status_code, 302)
        self.assertEqual(client.get("/manage").status_code, 200)

    def reward(self, **values):
        data = dict(
            action="catalog",
            member_id=self.mid,
            sku=self.sku,
            points=500,
            tier=0,
            limit=3,
            cost=100,
            match=self.sku,
            start="2020-01-01",
            end="2099-12-31",
            channel="All",
            active="on",
            reason="Approved",
        )
        data.update(values)
        return data

    def test_reward_follows_renamed_category_and_blocks_removal(self):
        category = self.one(
            "SELECT category_id FROM product_categories WHERE category_name=%s",
            self.sku,
        )["category_id"]
        response = self.raw_post("customers/catalog", **self.reward(match="No such category"))
        self.assertIn("Unknown compatible category.", response.text)
        self.assertIsNone(self.one("SELECT 1 AS found FROM rewards WHERE sku=%s", self.sku))
        self.post("customers/catalog", **self.reward())
        self.post("customers/catalog", **self.reward(points=600))
        reward = self.one("SELECT * FROM rewards WHERE sku=%s", self.sku)
        self.assertEqual(reward["matching_category_id"], category)
        self.assertNotIn("matching_category", reward)
        archived = self.one("SELECT * FROM reward_history WHERE sku=%s", self.sku)
        self.assertEqual(archived["matching_category_id"], category)
        renamed = self.sku + "-R"
        self.post(
            "items/categories",
            categoryEditId=str(category),
            categoryName=renamed,
            categoryStatus="Active",
            categoryDescription="Hardware",
            categoryIcon="M",
        )
        with transaction() as db:
            d = ProgramStore(db, self.admin).load()
            self.assertEqual(d.rewards[self.sku]["match"], renamed)
            old = next(x for x in d.versions if x.get("sku") == self.sku and "pct" not in x)
            self.assertEqual(old["match"], renamed)
        other = "OTHER-" + token_hex(4)
        self.post(
            "items/categories",
            categoryName=other,
            categoryStatus="Active",
            categoryDescription="",
            categoryIcon="M",
        )
        product = self.one("SELECT product_id FROM products WHERE sku=%s", self.sku)
        self.post(
            "items/item-library",
            productId=str(product["product_id"]),
            productName="Test Product",
            productSKU=self.sku,
            productCategory=other,
            productPrice="60000",
            productStatus="Active",
            productBrand="Other",
            productStock=12,
            eligible=1,
        )
        response = self.raw_post(
            "items/categories", categoryEditId=str(category), archive=1
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Remove the category from promotions and rewards", response.text)

    def test_members_keep_one_status(self):
        with transaction() as db:
            db.cursor.execute("SHOW COLUMNS FROM members")
            names = {row["Field"] for row in db.cursor.fetchall()}
            self.assertIn("member_status", names)
            self.assertFalse(names & {"account_status", "membership_status"})
            db.update("Members", self.pk, dict(member_status="Suspended"))
        # A member who is not Active loses the session and cannot sign in again.
        self.assertEqual(self.member.get("/account").status_code, 302)
        client = app.test_client()
        client.get("/")
        with client.session_transaction() as s:
            csrf = s["csrf"]
        response = client.post(
            "/", data=dict(username=self.sku, password=self.password, csrf=csrf)
        )
        self.assertEqual(response.status_code, 200)
        with transaction() as db:
            db.update("Members", self.pk, dict(member_status="Active"))

    def test_other_administrator_sign_in_details_are_protected(self):
        other = "admin-" + token_hex(5)
        with transaction() as db:
            other_id = db.insert(
                "Administrators",
                dict(
                    admin_email=other + "@example.test",
                    admin_first_name="Second",
                    admin_last_name="Admin",
                    username=other,
                    password_hash=generate_password_hash(self.password),
                ),
            )
        with self.client.session_transaction() as s:
            csrf = s["csrf"]
        page = self.client.get(f"/manage/Administrators?edit={other_id}").text
        self.assertNotIn('name="password"', page)
        self.assertNotIn('name="username"', page)
        details = dict(
            csrf=csrf,
            action="save",
            record_id=str(other_id),
            admin_first_name="Second",
            admin_last_name="Admin",
            admin_email=other + "@example.test",
        )
        for forged in (dict(password="taken-over-1"), dict(username="taken-over")):
            response = self.client.post("/manage/Administrators", data=dict(details, **forged))
            self.assertEqual(response.status_code, 400)
        with transaction() as db:
            row = db.get("Administrators", other_id)
        self.assertEqual(row["username"], other)
        self.assertTrue(check_password_hash(row["password_hash"], self.password))
        # A new administrator gets sign-in details only from provision_accounts.py.
        email = "third-" + token_hex(4) + "@example.test"
        new = dict(
            csrf=csrf,
            action="save",
            admin_first_name="Third",
            admin_last_name="Admin",
            admin_email=email,
        )
        response = self.client.post(
            "/manage/Administrators", data=dict(new, username="third", password="third-pass-1")
        )
        self.assertEqual(response.status_code, 400)
        response = self.client.post("/manage/Administrators", data=new)
        self.assertEqual(response.status_code, 302)
        with transaction() as db:
            row = db.list("Administrators", {"admin_email": email})[0]
        self.assertIsNone(row["username"])
        self.assertIsNone(row["password_hash"])
        # The administrator still manages their own sign-in details.
        self.assertIn(
            'name="password"',
            self.client.get(f"/manage/Administrators?edit={self.admin}").text,
        )
        response = self.client.post(
            "/manage/Administrators",
            data=dict(
                csrf=csrf,
                action="save",
                record_id=str(self.admin),
                admin_first_name="Test",
                admin_last_name="User",
                admin_email=self.user + "@example.test",
                username=self.user,
                password=self.password,
            ),
        )
        self.assertEqual(response.status_code, 302)
        self.login(self.user)

    def test_course_admin_orm_pages(self):
        from course_data import TABLES

        client = app.test_client()
        login = client.get("/course/")
        token = re.search('name="csrf" value="([^"]+)"', login.text)[1]
        response = client.post(
            "/course/", data=dict(username=self.user, password=self.password, csrf=token)
        )
        self.assertEqual(response.status_code, 302)
        pages = ["home"] + ["tables/" + name for name in TABLES]
        pages.extend("manage/" + kind for kind in (
            "members", "products", "staff", "tasks", "shifts", "stock", "purchase", "refund"
        ))
        pages.extend("advanced/" + section for section in (
            "reports", "campaigns", "messages", "rules", "adjustments", "reviews", "payments"
        ))
        for page in pages:
            with self.subTest(page=page):
                response = client.get("/course/" + page)
                self.assertEqual(response.status_code, 200)
                if page.startswith("tables/"):
                    self.assertNotIn("password_hash", response.text)
                    self.assertNotIn("signing_secret", response.text)

    def test_employee_role_and_task_round_trip(self):
        from models import Staff, StaffTask
        from sqlalchemy import select

        with self.client.session_transaction() as s:
            csrf = s["csrf"]
        username = "employee-" + token_hex(6)
        credentials = dict(csrf=csrf, action="create", first_name="Test", last_name="Employee",
                           email=username + "@example.test", username=username,
                           password=self.password, job_role="Cashier")
        self.assertEqual(self.client.post("/staff-accounts", data=credentials).status_code, 302)
        duplicate = self.client.post("/staff-accounts", data=credentials)
        self.assertIn("Username or email is already in use.", duplicate.text)
        with transaction() as db:
            employee = db.session.scalar(select(Staff).where(Staff.username == username))
            self.assertEqual(employee.role.role_name, "Cashier")
            ident = employee.staff_id
        task = dict(csrf=csrf, action="task", staff_id=ident, title="Check stock", description="Count")
        self.assertEqual(self.client.post("/staff-accounts", data=task).status_code, 302)
        with transaction() as db:
            task_id = db.session.scalar(select(StaffTask.task_id).where(StaffTask.staff_id == ident))
        client = self.login(username)
        self.assertIn("Check stock", client.get("/employee").text)
        with client.session_transaction() as s:
            token = s["csrf"]
        url = f"/employee/tasks/{task_id}/complete"
        self.assertEqual(client.post(url, data=dict(csrf=token)).status_code, 302)
        self.assertEqual(client.post(url, data=dict(csrf=token)).status_code, 404)
        with transaction() as db:
            self.assertEqual(db.session.get(StaffTask, task_id).status, "Completed")
