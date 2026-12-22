"""Typed projections shared by the repositories. Only internal identifiers enter SQL."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.dialects.mysql import INTEGER, insert

import models as m
from loyalty import ZONE
from orm import projection, rows


def sequence_number(code):
    return sa.cast(sa.func.substring_index(code, "-", -1), INTEGER(unsigned=True))


def grouped(c, model, group_column, order, convert):
    out = defaultdict(list)
    for row in rows(c, projection(model).order_by(order)):
        out[row[group_column.key]].append(convert(row))
    return out


def put(c, model, data, replace=False):
    if not data:
        return
    if isinstance(data, dict):
        data = [data]
    if replace:
        # MariaDB must handle conflicts on every unique key, not just the PK.
        stmt = insert(model).values(data)
        stmt = stmt.on_duplicate_key_update(
            [(key, stmt.inserted[key]) for key in data[0]]
        )
        c.execute(stmt)
    else:
        c.execute(sa.insert(model), data, execution_options={"render_nulls": True})


def update(c, model, key, pk, values):
    if values:
        c.execute(sa.update(model).where(key == pk).values(values))


def replace_rows(c, model, key, owner, data):
    c.execute(sa.delete(model).where(key == owner))
    put(c, model, data)


def stamp(d):
    if not d:
        return ""
    # Program.now uses the Belgrade business day's midnight offset.
    if isinstance(d, datetime):
        offset = datetime.combine(d.date(), datetime.min.time(), ZONE).utcoffset()
        return d.replace(tzinfo=timezone(offset)).isoformat(timespec="seconds")
    return d.isoformat()


def dt(s):
    return datetime.fromisoformat(s).replace(tzinfo=None) if s else None


def clock(n):
    return datetime.fromtimestamp(n, timezone.utc).replace(tzinfo=None) if n else None


def epoch(t):
    return t.replace(tzinfo=timezone.utc).timestamp() if t else 0


def project(row, mapping):
    result = {}
    for attr, column in mapping.items():
        v = row[column]
        if v is None:
            continue
        if isinstance(v, date):
            v = stamp(v)
        if isinstance(v, Decimal):
            v = float(v)
        result[attr] = v
    return result


def fields(obj, mapping, dates=()):
    return {
        column: dt(obj.get(attr)) if attr in dates else obj.get(attr)
        for attr, column in mapping.items()
    }


class References:
    def __init__(self, c):
        self.c = c
        self.tiers = rows(
            c,
            projection(m.MembershipTier).order_by(m.MembershipTier.membership_tier_id),
        )
        self.ids = [r["membership_tier_id"] for r in self.tiers]
        self.names = [r["tier_name"] for r in self.tiers]
        self.codes = [f"level-{i+1}" for i in range(len(self.tiers))]
        self.store = {
            r["sales_channel_id"]: (
                "primary" if i == 0 else "store-" + str(r["sales_channel_id"])
            )
            for i, r in enumerate(
                rows(
                    c,
                    sa.select(m.SalesChannel.sales_channel_id)
                    .where(m.SalesChannel.channel_type == "Store")
                    .order_by(m.SalesChannel.sales_channel_id),
                )
            )
        }
        self.branch = {v: k for k, v in self.store.items()}
        self.channels = {
            r["sales_channel_id"]: {
                "Store": "Retail Store",
                "Online": "Online Store",
                "Mobile": "Mobile",
            }.get(r["channel_type"], r["channel_type"])
            for r in rows(c, projection(m.SalesChannel))
        }

    def tier(self, idx):
        return self.ids[idx] if idx is not None else None

    def level(self, pk):
        return self.ids.index(pk) if pk is not None else None

    def tier_name(self, pk):
        return self.names[self.level(pk)]

    def rule(self, version, idx, member=True):
        return self.rates[version, idx] if member else 0

    def versions(self, d):
        self.rates = {
            (r["version"], i): v["rate_bps"]
            for _, r, ls in d.rate_history
            for i, v in enumerate(ls)
        }
        self.rates.update(
            {(d.rules["version"], i): v["rate_bps"] for i, v in enumerate(d.levels)}
        )
        self.shipping = {r["version"]: r["shipping"] for _, r, ls in d.rate_history}
        self.shipping[d.rules["version"]] = d.rules["shipping"]


def new_due(value):
    day = date.fromisoformat(value)
    for i in range(3):
        day += timedelta(days=1)
        while day.weekday() > 4:
            day += timedelta(days=1)
    return day.isoformat()
