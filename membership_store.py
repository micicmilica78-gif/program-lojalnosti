"""Member details, point grants, allocation trails and ledger projections."""

import models
from loyalty import shift
from orm import projection, rows
from records import (
    clock,
    dt,
    epoch,
    fields,
    grouped,
    project,
    put,
    replace_rows,
    stamp,
    update,
)

M = dict(
    id="member_code",
    channel="registration_channel",
    merged_into="merged_into",
    recovery_code="recovery_code",
    ended="closed_on",
    review_due="review_due",
    debt="points_debt",
    level_review="requires_review",
    verified="verified",
    welcome="welcome_used",
)
G = dict(
    id="grant_code",
    source="source",
    qty="issued_points",
    left="available_points",
    held="held_points",
    expired="expired_points",
    uncovered="uncovered_points",
    revoked="revoked",
)
A = dict(grant="grant_code", qty="quantity", protected="protected", expired="expired")


def bools(d, *keys):
    for k in keys:
        if k in d:
            d[k] = bool(d[k])
    return d


def allocations(c, owner):
    return grouped(
        c,
        models.PointAllocation,
        getattr(models.PointAllocation, owner),
        models.PointAllocation.sequence_no,
        lambda r: bools(project(r, A), "protected", "expired"),
    )


def write_allocations(c, owner, pk, parts):
    replace_rows(
        c,
        models.PointAllocation,
        getattr(models.PointAllocation, owner),
        pk,
        [dict(fields(x, A), sequence_no=i, **{owner: pk}) for i, x in enumerate(parts)],
    )


def members(ref, d):
    c = ref.c
    hist = grouped(
        c,
        models.MembershipHistory,
        models.MembershipHistory.member_id,
        models.MembershipHistory.sequence_no,
        lambda r: [
            stamp(r["changed_on"]),
            ref.codes[ref.level(r["previous_tier_id"])],
            ref.tier_name(r["new_tier_id"]),
            r["reason"],
            r["rule_version"],
        ],
    )
    opening = grouped(
        c,
        models.OpeningPurchase,
        models.OpeningPurchase.member_id,
        models.OpeningPurchase.sequence_no,
        lambda r: dict(
            reference=r["receipt_reference"],
            date=stamp(r["delivered_on"]),
            amount=r["eligible_rsd"],
        ),
    )
    students = grouped(
        c,
        models.StudentVerification,
        models.StudentVerification.member_id,
        models.StudentVerification.sequence_no,
        lambda r: [
            stamp(r["verified_at"]),
            r["evidence"],
            r["verified_by"],
            shift(r["verified_at"].date(), 12).isoformat(),
        ],
    )
    coverage = allocations(c, "covered_grant")

    def grant(r):
        g = bools(project(r, G), "revoked")
        g.update(
            ref=r["unit_ref"]
            or r["order_ref"]
            or r["request_code"]
            or r["external_reference"],
            expiry=stamp(r["expires_on"]),
            date=stamp(
                r["issued_at"].date()
                if g["source"] == "Opening balance"
                else r["issued_at"]
            ),
        )
        if g["revoked"] or g["id"] in coverage:
            g["coverage"] = coverage[g["id"]]
        return g

    grants = grouped(
        c,
        models.PointGrant,
        models.PointGrant.member_id,
        models.PointGrant.sequence_no,
        grant,
    )
    choices = {}
    for _, mid, kind, ch, status, *rest in reversed(d.consent_log):
        choices[mid, kind, ch] = status == "Granted"
    out = {}
    member_rows = rows(
        c,
        projection(models.Member)
        .where(models.Member.member_code.is_not(None))
        .order_by(models.Member.merge_sequence, models.Member.member_id),
    )
    children = {}
    for r in member_rows:
        if r["merged_into"]:
            children.setdefault(r["merged_into"], []).append(r["member_code"])

    def linked(mid, seen):
        if mid in seen:
            raise ValueError("Membership merge cycle")
        return [
            child
            for k in children.get(mid, [])
            for child in (k, *linked(k, seen | {mid}))
        ]

    for r in member_rows:
        pk = r["member_id"]
        m = bools(project(r, M), "welcome", "verified", "level_review")
        mid = m["id"]
        m.update(
            terms=r["accepted_terms"] or "",
            card=None,
            grants=grants[pk],
            history=hist[pk],
            opening_spend=opening[pk],
            student_history=students[pk],
            linked=linked(mid, set()),
            student_until=max((v[3] for v in students[pk]), default=""),
            choices=[],
        )
        if r["member_status"] not in ("Anonymized", "Deactivated"):
            m["choices"] = [
                [k, ch]
                for k in ("Offers", "Birthday offers", "Review reminders", "Newsletter")
                for ch in ("Email", "SMS", "Push")
                if choices.get((mid, k, ch))
            ]
        if r["imported_tier_id"] is not None:
            m["imported_tier"] = ref.level(r["imported_tier_id"])
        if r["card_token"]:
            m["card"] = dict(token=r["card_token"], until=epoch(r["token_expires_at"]))
        if r["recovery_expires_at"]:
            m["recovery_deadline"] = epoch(r["recovery_expires_at"])
        out[pk] = m
    return out


def save_member(ref, pk, m):
    c = ref.c
    card = m.get("card") or {}
    update(
        c,
        models.Member,
        models.Member.member_id,
        pk,
        dict(
            fields(m, M, ["ended", "review_due"]),
            accepted_terms=m["terms"] or None,
            card_token=card.get("token"),
            token_expires_at=clock(card.get("until")),
            recovery_expires_at=clock(m.get("recovery_deadline")),
            imported_tier_id=ref.tier(m.get("imported_tier")),
        ),
    )
    for i, child in enumerate(m.get("linked", [])):
        update(
            c, models.Member, models.Member.member_code, child, {"merge_sequence": i}
        )
    replace_rows(
        c,
        models.MembershipHistory,
        models.MembershipHistory.member_id,
        pk,
        [
            dict(
                member_id=pk,
                sequence_no=i,
                changed_on=day,
                previous_tier_id=ref.tier(ref.codes.index(old)),
                new_tier_id=ref.tier(ref.names.index(name)),
                reason=reason,
                rule_version=ver,
            )
            for i, (day, old, name, reason, ver) in enumerate(m["history"])
        ],
    )
    replace_rows(
        c,
        models.StudentVerification,
        models.StudentVerification.member_id,
        pk,
        [
            dict(
                member_id=pk,
                sequence_no=i,
                verified_at=dt(at),
                evidence=ev,
                verified_by=who,
            )
            for i, (at, ev, who, until) in enumerate(m.get("student_history", []))
        ],
    )
    replace_rows(
        c,
        models.OpeningPurchase,
        models.OpeningPurchase.member_id,
        pk,
        [
            dict(
                member_id=pk,
                sequence_no=i,
                delivered_on=x["date"],
                eligible_rsd=x["amount"],
                receipt_reference=x["reference"],
            )
            for i, x in enumerate(m.get("opening_spend", []))
        ],
    )


def save_grants(ref, pk, m):
    c = ref.c
    for i, g in enumerate(m["grants"]):
        source = g["source"]
        key = g["ref"]
        item = source in ("Purchase", "Student laptop", "Review")
        req = source == "Manual" and key in ref.requests
        partner = source == "Partner"
        put(
            c,
            models.PointGrant,
            dict(
                fields(g, G),
                member_id=pk,
                sequence_no=i,
                issued_at=dt(g["date"]),
                expires_on=g["expiry"] or None,
                external_reference=None if item or req or partner else key,
                unit_ref=key if item else None,
                order_ref=key if partner else None,
                request_code=key if req else None,
            ),
            True,
        )
    # A reversal may have been covered by a later grant in this transaction.
    for g in m["grants"]:
        if "coverage" in g:
            write_allocations(c, "covered_grant", g["id"], g["coverage"])


def ledger(ref):
    c = ref.c
    parts = allocations(c, "change_id")
    out = {}
    for r in rows(
        c,
        projection(models.PointBalance, models.Transaction.order_ref, models.Reward.sku)
        .outerjoin(
            models.Transaction,
            models.Transaction.transaction_id == models.PointBalance.transaction_id,
        )
        .outerjoin(
            models.RewardClaim,
            models.RewardClaim.change_id == models.PointBalance.change_id,
        )
        .outerjoin(models.RewardClaim.reward)
        .where(models.PointBalance.event_ref.is_not(None)),
    ):
        pk = r["change_id"]
        after = int(r["balance_after"])
        e = dict(
            actor=r["actor_label"],
            date=stamp(r["change_date"]),
            processed=stamp(r["processed_at"]),
            channel=r["channel_label"],
            purchase_id=r["item_ref"]
            or r["request_code"]
            or r["external_reference"]
            or r["order_ref"]
            or "",
            reason=r["reason"],
            tier=ref.tier_name(r["tier_id"]),
            version=r["rule_version"],
            amount_rsd=r["credit_rsd"],
            balance_before=after - r["points_amount"],
            balance_after=after,
            reserved=r["reserved_points"],
            available=max(0, after - r["reserved_points"]),
            allocations=parts[pk],
        )
        if r["grant_code"]:
            e["grant_id"] = r["grant_code"]
        if r["sku"] or r["change_type"] in ("Discount", "Restored", "Released"):
            e["reward_id"] = r["sku"] or ref.reward_items.get(r["item_ref"], "")
        out[pk] = e
    return out


def event_fields(ref, e, order, pk):
    key = e["purchase_id"]
    item = key if order and key != order.get("order_ref") and key in ref.units else None
    req = key if key in ref.requests else None
    return dict(
        actor_label=e["actor"],
        processed_at=dt(e["processed"]),
        channel_label=e["channel"],
        grant_code=e.get("grant_id"),
        item_ref=item,
        external_reference=None if item or req or pk else key,
        request_code=req,
        reason=e["reason"],
        tier_id=ref.tier(ref.names.index(e["tier"])),
        rule_version=e["version"],
        reserved_points=e["reserved"],
    )
