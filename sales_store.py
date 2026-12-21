"""Sale and checkout projections. Store price inputs once and reconstruct totals."""

from collections import defaultdict
from records import (
    rows,
    grouped,
    put,
    update,
    replace_rows,
    stamp,
    dt,
    epoch,
    clock,
    fields,
    project,
)
from membership_store import bools, allocations

LINE = dict(
    name="item_name",
    discount="discount_rsd",
    earn="points_earned",
    extra="student_points",
    gift="gift_rsd",
    limit="point_limit",
    points="points_used",
    price="list_price_rsd",
    eligible="earns_points",
    offer_version="reward_revision",
    cost="reward_cost",
    packing="packing_cost",
    logistics="delivery_cost",
)
STATE = dict(
    activated="points_activated",
    debited="points_debited",
    sync_pending="sync_pending",
    reconnect="reconnect",
    replacement_requested="replacement_requested",
    receipt="receipt_no",
    delivered="delivered_at",
    sent="shipped_at",
)
HEADER = dict(
    cashier="cashier_label",
    consent="consent_text",
    delivery="delivery_method",
    method="payment_method",
    paid_at="paid_at",
    payment="payment_status",
    reservation="reservation_status",
    version="rule_version",
    captured="captured_rsd",
    fee="delivery_fee",
    revision="revision",
    rounding="rounding_points",
    active_member="active_member",
    bank="partner_bonus",
    checks="verification_checks",
    escalated="escalated",
    late="late",
)
OPTIONS = dict(
    qty="requested_quantity",
    gift="requested_gift",
    regular="regular_purchase",
    bank="requested_bank",
    addition="additional_reward",
    use="use_points",
)


def line_values(u):
    label = u["promo"]
    campaign = label.startswith("C-")
    offer = label.startswith("DISC-")
    return dict(
        fields(u, LINE),
        launch_date=u.get("launch") or None,
        promotion_label=None if campaign or offer else label,
        promotion_version=None if campaign or offer else u.get("promo_version"),
        campaign_code=label if campaign else None,
        campaign_revision=int(u["promo_version"]) if campaign else None,
        offer_code=label if offer else None,
        offer_revision=int(u["promo_version"]) if offer else None,
        counts_for_shipping=bool(u["eligible"] or u["shipping_base"]),
    )


def line(ref, r):
    u = bools(project(r, LINE), "eligible")
    u["promo"] = r["campaign_code"] or r["offer_code"] or r["promotion_label"]
    u["reward"] = r["sku"] if r["reward_revision"] is not None else ""
    if not u["reward"]:
        u["launch"] = stamp(r["launch_date"])
        u["promo_version"] = str(
            r["campaign_revision"] or r["offer_revision"] or r["promotion_version"]
        )
        u["promo_name"] = ref.promotions.get(
            (u["promo"], u["promo_version"]), u["promo"]
        )
    u["net"] = 0 if u["reward"] else u["price"] - u["discount"] - u["points"]
    u["paid"] = u["net"] - u["gift"]
    u["basis"] = u["net"] if u["eligible"] else 0
    u["cash"] = u["basis"] - u["gift"]
    u["shipping_base"] = u["paid"] if r["counts_for_shipping"] else 0
    u.update(alloc=[], activated=False)
    return u


def items(ref, d):
    c = ref.c
    parts = allocations(c, "transaction_item_id")
    out = {}
    ref.by_tx = defaultdict(list)
    ref.reward_items = {}
    ref.by_unit = {}
    ref.rechecks = defaultdict(list)
    for r in rows(
        c,
        """SELECT i.*,p.sku,t.order_ref,f.refund_date,f.reason AS return_reason
        FROM transaction_items i JOIN product_variants v USING(variant_id)
        JOIN products p USING(product_id) JOIN transactions t USING(transaction_id)
        LEFT JOIN refunds f ON f.unit_ref=i.unit_ref AND f.return_ref IS NOT NULL
        WHERE i.unit_ref IS NOT NULL ORDER BY i.transaction_item_id""",
    ):
        pk = r["transaction_item_id"]
        uid = r["unit_ref"]
        u = line(ref, r)
        u.update(
            bools(
                project(r, STATE),
                "activated",
                "debited",
                "sync_pending",
                "reconnect",
                "replacement_requested",
            )
        )
        u["alloc"] = parts[pk]
        if r["refund_date"]:
            u.update(returned=stamp(r["refund_date"]), reason=r["return_reason"])
        if r["sync_started_at"]:
            job = dict(
                order=r["order_ref"],
                started=epoch(r["sync_started_at"]),
                checks=r["sync_checks"],
                escalated=bool(r["sync_escalated"]),
                outage=not u.get("reconnect"),
                done=bool(r["synced_at"]),
            )
            if job["done"]:
                job["resolved"] = stamp(r["synced_at"])
            d.pending_sync[uid] = job
        if r["recheck_position"] is not None:
            ref.rechecks[r["transaction_id"]].append((r["recheck_position"], r["sku"]))
        if u["reward"]:
            ref.reward_items[uid] = u["reward"]
        ref.by_unit[uid] = (r["order_ref"], r["sku"], u["cash"])
        ref.by_tx[r["transaction_id"]].append(
            dict(u, sku=r["sku"], state=r["unit_state"])
        )
        out[pk] = {k: v for k, v in u.items() if k not in ["paid", "basis"]}
    return out


def aggregates(o, units):
    # A return preserves the original quote. A subsequent cancellation revises only retained lines.
    o.update(
        subtotal=sum(x["price"] for x in units),
        discount=sum(x["discount"] for x in units),
        credit=sum(x["points"] for x in units if not x["reward"]),
        reward_points=sum(x["points"] for x in units if x["reward"]),
        total=sum(x["paid"] for x in units) + o["fee"],
        earn=sum(x["earn"] + x["extra"] for x in units),
    )
    for name in ("cash", "gift", "basis", "shipping_base"):
        o[name] = sum(x[name] for x in units)


def orders(ref):
    c = ref.c
    notes = grouped(
        c, "order_notes", "transaction_id", "sequence_no", lambda r: r["reason"]
    )
    prev = grouped(
        c,
        "revision_items",
        "revision_id",
        "CAST(SUBSTRING_INDEX(unit_ref,'-',-1) AS UNSIGNED)",
        lambda r: [r["unit_ref"], r["state"], r["earned_points"], r["used_points"]],
    )
    revisions = grouped(
        c,
        "order_revisions",
        "transaction_id",
        "revision",
        lambda r: dict(
            time=stamp(r["revised_at"]),
            revision=r["revision"],
            total=r["total_rsd"],
            units=prev[r["revision_id"]],
        ),
    )
    out = {}
    for r in rows(
        c,
        "SELECT t.*,m.member_code FROM transactions t LEFT JOIN members m USING(member_id) WHERE order_ref IS NOT NULL",
    ):
        pk = r["transaction_id"]
        units = ref.by_tx[pk]
        o = bools(project(r, HEADER), "active_member", "bank", "escalated", "late")
        o.update(
            channel=ref.channels[r["sales_channel_id"]],
            store=ref.store[r["fulfillment_store"]],
            date=stamp(r["transaction_date"]),
            created=epoch(r["created_at_utc"]),
            deadline=epoch(r["reserve_until"]),
            level=ref.level(r["sale_tier_id"]),
            reasons=notes[pk],
            revisions=revisions[pk],
            replacement=r["replaced_unit"] or "",
            use=bool(r["use_points"]),
        )
        o["rate"] = ref.rule(o["version"], o["level"], bool(r["member_id"]))
        o["threshold"] = ref.shipping[o["version"]]
        if r["payment_unknown_at"]:
            o["unknown"] = epoch(r["payment_unknown_at"])
        p = bools(project(r, OPTIONS), "bank", "regular", "use", "addition")
        p.update(
            mid=r["member_code"] or "",
            store=o["store"],
            location=o["channel"],
            delivery=o["delivery"],
            method=o["method"],
            items=[x["sku"] for x in units if not x["reward"]],
            reward=r["requested_reward"] or "",
        )
        if r["requested_quantity"] is not None or o["replacement"]:
            p["replacement"] = o["replacement"]
        o["params"] = p
        if r["recheck_gift"] is not None:
            o["recheck"] = dict(
                p,
                gift=r["recheck_gift"],
                reward=r["recheck_reward"] or "",
                qty=r["recheck_quantity"],
                items=[x[1] for x in sorted(ref.rechecks[pk])],
            )
        last = revisions[pk][-1]["units"] if revisions[pk] else []
        aggregates(
            o,
            [
                u
                for i, u in enumerate(units)
                if u["state"] != "Cancelled"
                and not (i < len(last) and last[i][1] == "Returned")
            ],
        )
        if r["adjusted"]:
            o["adjustment"] = o["captured"] - o["total"]
        out[pk] = o
    return out


def save_order(ref, pk, o):
    c = ref.c
    p = o["params"]
    again = o.get("recheck", {})
    update(
        c,
        "transactions",
        "transaction_id",
        pk,
        dict(
            fields(o, HEADER, ["paid_at"]),
            **fields(p, OPTIONS),
            requested_reward=p.get("reward") or None,
            fulfillment_store=ref.branch[o["store"]],
            sale_tier_id=ref.tier(o["level"]),
            created_at_utc=clock(o["created"]),
            reserve_until=clock(o.get("deadline")),
            replaced_unit=o.get("replacement") or None,
            adjusted=True if "adjustment" in o else None,
            payment_unknown_at=clock(o.get("unknown")),
            recheck_gift=again.get("gift"),
            recheck_reward=again.get("reward") or None,
            recheck_quantity=again.get("qty")
        ),
    )
    replace_rows(
        c,
        "order_notes",
        "transaction_id",
        pk,
        [
            dict(transaction_id=pk, sequence_no=i, reason=x)
            for i, x in enumerate(o["reasons"])
        ],
    )
    for entry in o["revisions"]:
        if rows(
            c,
            "SELECT revision_id FROM order_revisions WHERE transaction_id=%s AND revision=%s",
            pk,
            entry["revision"],
        ):
            continue
        c.execute(
            "INSERT INTO order_revisions(transaction_id,revision,revised_at,total_rsd) VALUES(%s,%s,%s,%s)",
            (pk, entry["revision"], dt(entry["time"]), entry["total"]),
        )
        rid = c.lastrowid
        put(
            c,
            "revision_items",
            [
                dict(
                    revision_id=rid,
                    unit_ref=uid,
                    state=state,
                    earned_points=earn,
                    used_points=points,
                )
                for uid, state, earn, points in entry["units"]
            ],
        )


def save_unit(c, pk, u):
    update(
        c,
        "transaction_items",
        "transaction_item_id",
        pk,
        dict(line_values(u), **fields(u, STATE, ["sent", "delivered"])),
    )


def load_quotes(ref, d):
    c = ref.c
    notes = grouped(
        c, "quote_notes", "quote_code", "sequence_no", lambda r: r["reason"]
    )
    lines = grouped(
        c,
        "quote_items",
        "quote_code",
        "line_no",
        lambda r: dict(line(ref, r), sku=r["sku"], state="Pending"),
    )
    # A quote opened with a scanned card takes its member from card_scans (3NF).
    for r in rows(
        c,
        """SELECT q.*,s.member_code AS scanned_member FROM checkout_quotes q
           LEFT JOIN card_scans s ON s.scan_token=q.scan_token""",
    ):
        key = r["quote_code"]
        units = lines[key]
        tier = ref.level(r["tier_id"])
        v = r["rule_version"]
        p = dict(
            mid=r["member_code"] or r["scanned_member"] or "",
            store=ref.store[r["store_id"]],
            items=[x["sku"] for x in units if not x["reward"]],
            location=r["location_type"],
            method=r["payment_method"],
            delivery=r["delivery_method"],
            use=bool(r["use_points"]),
            reward=r["reward_sku"] or "",
            qty=r["requested_quantity"],
            gift=r["gift_rsd"],
            bank=bool(r["requested_bank"]),
            regular=bool(r["regular_purchase"]),
            replacement=r["replaced_unit"] or "",
        )
        q = dict(
            units=units,
            member_id=p["mid"],
            active_member=bool(r["active_member"]),
            replacement=p["replacement"],
            method=p["method"],
            channel=p["location"],
            delivery=p["delivery"],
            fee=r["delivery_fee"],
            rate=ref.rule(v, tier, bool(p["mid"])),
            level=tier,
            version=v,
            bank=bool(r["partner_bonus"]),
            reasons=notes[key],
            store=p["store"],
            use=p["use"],
            threshold=ref.shipping[v],
        )
        aggregates(q, units)
        d.drafts[key] = (p, q, r["scan_token"] or "", r["cashier_label"])
        if r["admin_id"]:
            d.preferences.setdefault("checkout_owners", {})[key] = r["admin_id"]


def save_quotes(ref, d):
    c = ref.c
    for key, (p, q, scan, cashier) in d.drafts.items():
        if key in ref.saved_quotes:
            continue
        put(
            c,
            "checkout_quotes",
            dict(
                quote_code=key,
                admin_id=d.preferences.get("checkout_owners", {}).get(key),
                member_code=None if scan else p["mid"] or None,
                location_type=p["location"],
                store_id=ref.branch[p["store"]],
                payment_method=p["method"],
                delivery_method=p["delivery"],
                use_points=p["use"],
                reward_sku=p["reward"] or None,
                requested_quantity=p["qty"],
                gift_rsd=p["gift"],
                requested_bank=p["bank"],
                regular_purchase=p["regular"],
                replaced_unit=p["replacement"] or None,
                scan_token=scan or None,
                cashier_label=cashier,
                active_member=q["active_member"],
                delivery_fee=q["fee"],
                tier_id=ref.tier(q["level"]),
                rule_version=q["version"],
                partner_bonus=q["bank"],
            ),
        )
        put(
            c,
            "quote_items",
            [
                dict(line_values(u), quote_code=key, line_no=i, sku=u["sku"])
                for i, u in enumerate(q["units"])
            ],
        )
        put(
            c,
            "quote_notes",
            [
                dict(quote_code=key, sequence_no=i, reason=x)
                for i, x in enumerate(q["reasons"])
            ],
        )
