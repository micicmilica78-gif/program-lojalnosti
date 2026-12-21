"""Typed projections shared by the repositories. Only internal identifiers enter SQL."""

from collections import defaultdict
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
from loyalty import ZONE


def rows(c, sql, *args):
    c.execute(sql, args or None)
    return c.fetchall()


def grouped(c, table, key, order, convert):
    out = defaultdict(list)
    for row in rows(c, f"SELECT * FROM {table} ORDER BY {order}"):
        out[row[key]].append(convert(row))
    return out


def put(c, table, data, replace=False):
    if not data:
        return
    if isinstance(data, dict):
        data = [data]
    keys = tuple(data[0])
    fields = ",".join(f"`{k}`" for k in keys)
    values = ",".join(["%s"] * len(keys))
    suffix = ""
    if replace:
        suffix = " ON DUPLICATE KEY UPDATE " + ",".join(
            f"`{k}`=VALUES(`{k}`)" for k in keys
        )
    c.executemany(
        f"INSERT INTO `{table}` ({fields}) VALUES ({values})" + suffix,
        [tuple(d[k] for k in keys) for d in data],
    )


def update(c, table, key, pk, values):
    if values:
        cols = ",".join(f"`{k}`=%s" for k in values)
        c.execute(
            f"UPDATE `{table}` SET {cols} WHERE `{key}`=%s", (*values.values(), pk)
        )


def replace_rows(c, table, key, owner, data):
    c.execute(f"DELETE FROM {table} WHERE {key}=%s", (owner,))
    put(c, table, data)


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
            c, "SELECT * FROM membership_tiers ORDER BY membership_tier_id"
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
                    "SELECT sales_channel_id FROM sales_channels WHERE channel_type='Store' ORDER BY sales_channel_id",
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
            for r in rows(c, "SELECT * FROM sales_channels")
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
