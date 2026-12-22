"""Operations, consent decisions, support requests and feedback."""

import sqlalchemy as sa

import models as m
from loyalty import severity
from membership_store import bools
from orm import projection, rows
from records import (
    clock,
    dt,
    fields,
    grouped,
    new_due,
    project,
    put,
    replace_rows,
    sequence_number,
    stamp,
    update,
)
from sales_store import save_quotes

AUDIT = dict(
    id="reference_code",
    date="occurred_at",
    actor="actor_label",
    action="action_name",
    ref="subject_reference",
    reason="reason",
    version="rule_version",
    operator_id="admin_id",
)
MESSAGE = dict(
    date="created_at",
    member="member_code",
    kind="message_type",
    ref="subject_reference",
    channel="channel",
    text="body",
    status="delivery_status",
    message_id="message_code",
    last_attempt="last_attempt",
    attempts="attempts",
    promo="promotional",
)
REQUEST = dict(
    id="request_code",
    kind="request_type",
    mid="member_code",
    reason="reason",
    amount="points_delta",
    proof="evidence",
    actor="actor",
    employee="submitted_by",
    opened="opened_at",
    status="status",
    deadline="review_deadline",
    posted="posted_at",
    decided="decided_at",
    reviewer="reviewer",
    decision_reason="decision_reason",
    identity_verified="identity_verified",
)
REVIEW = dict(
    id="review_code",
    member="member_code",
    unit="unit_ref",
    text="body",
    rating="rating",
    rewarded="rewarded",
    accepted="accepted_at",
    version="rule_version",
    date="submitted_on",
    status="status",
    award_date="awarded_on",
    exception="edit_exception",
    reversed="reversed",
)
STOCK = dict(
    sku="sku",
    reason="reason",
    note="note",
    createdAt="created_at",
    change="quantity_delta",
)
HISTORIES = ("audit", "access", "consent_log", "stock_history")


def numbered(c, model, code):
    return rows(c, projection(model).order_by(sequence_number(code).desc()))


def load(ref, d):
    c = ref.c
    for r in rows(
        c, projection(m.ActivityLog).order_by(m.ActivityLog.record_no.desc())
    ):
        d.audit.append(
            dict(
                project(r, AUDIT),
                severity=severity(r["action_name"]),
                operator_id=r["admin_id"],
            )
        )
    for r in numbered(c, m.Message, m.Message.message_code):
        x = bools(project(r, MESSAGE), "promo")
        x["key"] = tuple(x[k] for k in ("member", "kind", "ref", "channel"))
        d.messages.append(x)
    ref.messages = {x["message_id"]: x.copy() for x in d.messages}
    d.access = [
        [stamp(r["occurred_at"]), r["viewer_name"], r["member_code"] or "", r["page"]]
        for r in rows(
            c, projection(m.MemberAccess).order_by(m.MemberAccess.access_id.desc())
        )
    ]
    for i, r in enumerate(rows(c, projection(m.Alert).order_by(m.Alert.alert_id))):
        d.alarms.append(
            [stamp(r["raised_on"]), r["raised_by"], r["issue"], r["subject_reference"]]
        )
        if r["resolved_at"]:
            d.decisions[i] = [
                stamp(r["resolved_at"]),
                r["resolved_by"],
                r["resolution"],
            ]
    d.reconciliations = [
        [
            stamp(r["business_day"]),
            r["issue_count"],
            r["order_count"],
            r["change_count"],
        ]
        for r in rows(
            c,
            projection(m.DailyReconciliation).order_by(
                m.DailyReconciliation.business_day.desc()
            ),
        )
    ]
    d.birthday_checks = {
        (r["member_code"], r["check_year"])
        for r in rows(c, projection(m.BirthdayCheck))
    }
    d.budget_warnings = {
        (r["budget_name"], r["threshold_percent"])
        for r in rows(c, projection(m.BudgetWarning))
    }
    d.consent_log = [
        [
            stamp(r["decided_at"]),
            r["member_code"],
            r["topic"],
            r["channel"],
            r["decision"],
            r["origin"],
            r["rule_version"],
        ]
        for r in rows(
            c,
            projection(m.CommunicationConsent).order_by(
                m.CommunicationConsent.decision_id.desc()
            ),
        )
    ]
    d.stock_history = [
        dict(project(r, STOCK), store=ref.store[r["store_id"]])
        for r in rows(
            c, projection(m.StockMovement).order_by(m.StockMovement.movement_id.desc())
        )
    ]
    d.scans = {
        (r["scan_token"], r["checkout_key"], r["cashier_label"]): r["member_code"]
        for r in rows(c, projection(m.CardScan))
    }
    d.used_forms = {
        r["submission_code"]: (r["request_hash"], r["quote_code"] or r["redirect_url"])
        for r in rows(c, projection(m.FormSubmission))
    }
    ref.form_keys = set(d.used_forms)
    ref.scan_keys = set(d.scans)
    ref.counts = {k: len(getattr(d, k)) for k in HISTORIES}
    for r in numbered(c, m.ServiceRequest, m.ServiceRequest.request_code):
        x = bools(project(r, REQUEST), "identity_verified")
        x.update(
            date=x["opened"][:10],
            target=r["target_member"]
            or stamp(r["corrected_birth_date"])
            or r["other_target"]
            or "",
            deadline=x.get("deadline", ""),
        )
        d.requests.append(x)
        if r["retained_debt"] is not None:
            closed = dict(
                ref=x["id"],
                debt=r["retained_debt"],
                welcome=bool(r["previous_welcome"]),
            )
            if r["restored_to"]:
                closed["applied"] = r["restored_to"]
            d.closed[x["mid"]] = closed
    ref.requests = {x["id"] for x in d.requests}


def save_requests(ref, d):
    for x in d.requests:
        member = x["kind"] in ("Merge", "Restore verified debt")
        dob = x["kind"] == "Date of birth"
        target = x.get("target") or None
        data = fields(x, REQUEST, ("opened", "posted", "decided", "deadline"))
        data.update(
            target_member=target if member else None,
            corrected_birth_date=target if dob else None,
            other_target=None if member or dob else target,
        )
        old = d.closed.get(x["mid"], {})
        if old.get("ref") == x["id"]:
            data.update(
                retained_debt=old["debt"],
                previous_welcome=old["welcome"],
                restored_to=old.get("applied"),
            )
        put(ref.c, m.ServiceRequest, data, True)
        ref.requests.add(x["id"])


def load_reviews(ref, d):
    notes = grouped(
        ref.c,
        m.ReviewNote,
        m.ReviewNote.review_code,
        m.ReviewNote.sequence_no,
        lambda x: x["note"],
    )
    for r in numbered(ref.c, m.Review, m.Review.review_code):
        x = bools(project(r, REVIEW), "rewarded", "exception", "reversed")
        order, sku, cash = ref.by_unit[x["unit"]]
        bonus = min(100, cash // 100) if x["rewarded"] else 0
        x.update(
            order=order,
            sku=sku,
            due=new_due(x["date"]),
            accepted=x.get("accepted", ""),
            history=notes[x["id"]],
            bonus=bonus,
            awarded=bonus if r["awarded_on"] else 0,
        )
        d.reviews.append(x)


def save_reviews(c, items):
    for x in items:
        put(c, m.Review, fields(x, REVIEW, ("accepted", "date", "award_date")), True)
        replace_rows(
            c,
            m.ReviewNote,
            m.ReviewNote.review_code,
            x["id"],
            [
                dict(review_code=x["id"], sequence_no=i, note=note)
                for i, note in enumerate(x["history"])
            ],
        )


def save(ref, d, changed):
    c = ref.c

    def added(key):
        seq = getattr(d, key)
        size = ref.counts[key]
        if len(seq) < size:
            raise ValueError("History cannot be truncated")
        return enumerate(reversed(seq[: len(seq) - size]), size + 1)

    put(
        c,
        m.ActivityLog,
        [dict(fields(x, AUDIT, ("date",)), record_no=i) for i, x in added("audit")],
    )
    put(
        c,
        m.Message,
        [
            fields(x, MESSAGE, ("date", "last_attempt"))
            for x in d.messages
            if x != ref.messages.get(x["message_id"])
        ],
        True,
    )
    put(
        c,
        m.MemberAccess,
        [
            dict(
                access_id=i,
                occurred_at=dt(when),
                viewer_name=name,
                member_code=mid or None,
                page=view,
            )
            for i, (when, name, mid, view) in added("access")
        ],
    )
    put(
        c,
        m.CommunicationConsent,
        [
            dict(
                decision_id=i,
                decided_at=dt(when),
                member_code=mid,
                topic=k,
                channel=ch,
                decision=choice,
                origin=source,
                rule_version=ver,
            )
            for i, (when, mid, k, ch, choice, source, ver) in added("consent_log")
        ],
    )
    put(
        c,
        m.StockMovement,
        [
            dict(
                fields(x, STOCK, ("createdAt",)),
                movement_id=i,
                store_id=ref.branch[x["store"]],
            )
            for i, x in added("stock_history")
        ],
    )
    if changed("alarms", "decisions"):
        for i, (day, who, issue, key) in enumerate(d.alarms):
            at, actor, why = d.decisions.get(i, (None, None, None))
            put(
                c,
                m.Alert,
                dict(
                    alert_id=i + 1,
                    raised_on=day,
                    raised_by=who,
                    issue=issue,
                    subject_reference=key,
                    resolved_at=dt(at),
                    resolved_by=actor,
                    resolution=why,
                ),
                True,
            )
    if changed("reconciliations"):
        put(
            c,
            m.DailyReconciliation,
            [
                dict(
                    business_day=day,
                    issue_count=issues,
                    order_count=orders,
                    change_count=events,
                )
                for day, issues, orders, events in d.reconciliations
            ],
            True,
        )
    if changed("birthday_checks"):
        put(
            c,
            m.BirthdayCheck,
            [dict(member_code=mid, check_year=y) for mid, y in d.birthday_checks],
            True,
        )
    if changed("budget_warnings"):
        c.execute(sa.delete(m.BudgetWarning))
        put(
            c,
            m.BudgetWarning,
            [
                dict(budget_name=label, threshold_percent=n)
                for label, n in d.budget_warnings
            ],
        )
    if changed("pending_sync"):
        for unit, x in d.pending_sync.items():
            update(
                c,
                m.TransactionItem,
                m.TransactionItem.unit_ref,
                unit,
                dict(
                    sync_started_at=clock(x["started"]),
                    sync_checks=x["checks"],
                    sync_escalated=x.get("escalated", False),
                    synced_at=dt(x.get("resolved")),
                ),
            )
    if changed("reviews"):
        save_reviews(c, d.reviews)
    put(
        c,
        m.CardScan,
        [
            dict(
                scan_token=k[0], checkout_key=k[1], cashier_label=k[2], member_code=mid
            )
            for k, mid in d.scans.items()
            if k not in ref.scan_keys
        ],
    )
    save_quotes(ref, d)
    put(
        c,
        m.FormSubmission,
        [
            dict(
                submission_code=key,
                request_hash=digest,
                quote_code=dest if dest in d.drafts else None,
                redirect_url=None if dest in d.drafts else dest,
            )
            for key, (digest, dest) in d.used_forms.items()
            if key not in ref.form_keys
        ],
    )
