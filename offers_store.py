"""Versioned campaigns, price offers, rewards and program settings."""

import models as m
from membership_store import bools
from orm import projection, rows
from records import dt, fields, grouped, project, put, sequence_number, stamp, update

CAMPAIGN = dict(
    id="campaign_code",
    version="revision",
    name="name",
    channel="channel_scope",
    payment="payment_method",
    description="description",
    start="starts_on",
    end="ends_on",
    status="status",
    author="author",
    rate_bps="rate_bps",
    threshold="minimum_amount",
    budget="budget_rsd",
    priority="priority",
    limit="member_limit",
    held="held_rsd",
    spent="spent_rsd",
    admin_id="admin_id",
    compatible="stackable",
)
OFFER = dict(
    id="offer_code",
    version="revision",
    name="name",
    status="status",
    scope="scope",
    type="discount_type",
    author="author",
    admin_id="admin_id",
    value="discount_value",
)
REWARD = dict(
    channel="channel_scope",
    description="description",
    cost="procurement_cost",
    limit="member_limit",
    version="offer_version",
    packing="packing_cost",
    pickup="pickup_cost",
    joint="joint_shipping_cost",
    active="active",
)
ARCHIVE = dict(
    REWARD,
    version="revision",
    sku="sku",
    name="reward_name",
    points="points_required",
    start="starts_on",
    end="ends_on",
)


# A reward names its compatible category in the program; the tables store the
# category id, so renaming a category keeps the link (schema 8).
def reward_projection(model):
    return projection(
        model, m.ProductCategory.category_name.label("match_category_name")
    ).outerjoin(model.matching_category)


def reward_match(row, x):
    if row["match_category_name"] is not None:
        x["match"] = row["match_category_name"]
    return x


def reward_category_id(d, x):
    name = x.get("match")
    return int(d.category_ids[name]) if name else None


PRODUCT = dict(
    launch="launch_date",
    launch_channel="launch_channel",
    sale="sale_percent",
    hours="early_access_hours",
    limit="early_access_limit",
    allowed="early_access_allowed",
)
RULE = dict(
    version="version_code",
    shipping="shipping_threshold",
    duration="spend_months",
    point_value_rsd="point_value_rsd",
    warranty_for_shipping="include_warranty",
)
PROPOSAL = dict(
    id="proposal_code",
    author="author",
    admin_id="admin_id",
    version="rule_version",
    assumptions="assumptions",
    status="status",
    approver="approver",
    approved_at="approved_at",
    decision="decision",
    rate="rate_bps",
    threshold="spend_threshold",
    birthday="birthday_points",
    extra="extra_cost",
    shipping="shipping_threshold",
    warranty_for_shipping="include_warranty",
    remaining="remaining_budget",
)
NOTICES = ["sales", "inventory", "loyalty", "security"]


def load_versions(ref, d, settings):
    c = ref.c
    rules = rows(c, projection(m.ProgramRule).order_by(m.ProgramRule.revision_no))

    def tier(r):
        idx = ref.level(r["tier_id"])
        return dict(
            id=ref.codes[idx],
            name=ref.names[idx],
            spend_threshold_rsd=r["threshold_rsd"],
            rate_bps=r["rate_bps"],
            birthday=r["birthday_points"],
        )

    tiers = grouped(
        c, m.TierHistory, m.TierHistory.version_code, m.TierHistory.tier_id, tier
    )
    for row in rules:
        rule = bools(project(row, RULE), "warranty_for_shipping")
        if row["version_code"] == settings["active_version"]:
            d.rules = rule
        elif row["superseded_at"]:
            d.rate_history.append(
                [stamp(row["superseded_at"]), rule, tiers[rule["version"]]]
            )
    for r in rows(
        c,
        projection(m.RuleProposal).order_by(
            sequence_number(m.RuleProposal.proposal_code).desc()
        ),
    ):
        proposal = bools(project(r, PROPOSAL), "warranty_for_shipping")
        proposal["level"] = ref.level(r["tier_id"])
        d.rule_changes.append(proposal)
        cost = (
            r["volume_rsd"] * proposal["rate"] * r["redemption_percent"] // 1000000
            + proposal["extra"]
        )
        d.simulations.append(
            [
                stamp(r["simulated_on"]),
                r["volume_rsd"],
                proposal["rate"],
                str(r["redemption_percent"]),
                cost,
                r["margin_rsd"] - cost,
                proposal["remaining"],
                proposal["assumptions"],
                proposal["id"],
            ]
        )
    ref.versions(d)
    archived = {}
    ref.promotions = {}
    for r in rows(
        c,
        projection(m.Campaign, m.ProductCategory.category_name)
        .outerjoin(m.Campaign.category)
        .order_by(sequence_number(m.Campaign.campaign_code), m.Campaign.revision),
    ):
        x = bools(project(r, CAMPAIGN), "compatible")
        x.update(
            tier=ref.level(r["tier_id"]),
            sku=r["sku"] or "",
            category=r["category_name"] or "",
            exclude=r["excluded_sku"] or "",
            pct=x["rate_bps"] // 100,
        )
        ref.promotions[x["id"], str(x["version"])] = x["name"]
        if r["archive_position"] is None:
            d.promos.append(x)
        else:
            archived[r["archive_position"]] = x
    for r in rows(
        c,
        reward_projection(m.RewardHistory),
    ):
        x = reward_match(r, bools(project(r, ARCHIVE), "active"))
        x.update(tier=ref.level(r["tier_id"]), match_sku=r["matching_sku"] or "")
        archived[r["archive_position"]] = x
    targets = {}
    for model, col in [(m.OfferTarget, "targets"), (m.OfferChannel, "channels")]:
        for r in rows(c, projection(model).order_by(model.sequence_no)):
            v = (
                r["channel_type"]
                if col == "channels"
                else str(r["product_id"] or r["category_id"])
            )
            targets.setdefault((r["offer_code"], r["revision"], col), []).append(v)
    for r in rows(c, projection(m.PriceOffer).order_by(m.PriceOffer.display_order)):
        x = project(r, OFFER)
        x.update(start_date=stamp(r["starts_on"]), end_date=stamp(r["ends_on"]))
        for name in ("targets", "channels"):
            x[name] = targets.get((x["id"], x["version"], name), [])
        ref.promotions[x["id"], str(x["version"])] = x["name"]
        if r["archive_position"] is None:
            d.discounts.append(x)
        else:
            archived[r["archive_position"]] = x
    d.versions = [archived[i] for i in sorted(archived)]
    ref.archives = len(d.versions)


def save_versions(ref, d, changed):
    c = ref.c
    if changed("rules", "rate_history"):
        for i, (when, rule, levels) in enumerate(d.rate_history):
            put(
                c,
                m.ProgramRule,
                dict(fields(rule, RULE), superseded_at=dt(when), revision_no=i),
                True,
            )
            for j, tier in enumerate(levels):
                put(
                    c,
                    m.TierHistory,
                    dict(
                        version_code=rule["version"],
                        tier_id=ref.tier(j),
                        threshold_rsd=tier["spend_threshold_rsd"],
                        rate_bps=tier["rate_bps"],
                        birthday_points=tier["birthday"],
                    ),
                    True,
                )
        put(c, m.ProgramRule, fields(d.rules, RULE), True)
    if changed("rule_changes", "simulations"):
        for x, s in zip(d.rule_changes, d.simulations, strict=True):
            if s[8] != x["id"]:
                raise ValueError("Mismatched rule and simulation")
            put(
                c,
                m.RuleProposal,
                dict(
                    fields(x, PROPOSAL, ["approved_at"]),
                    tier_id=ref.tier(x["level"]),
                    simulated_on=s[0],
                    volume_rsd=s[1],
                    redemption_percent=int(s[3]),
                    margin_rsd=s[5] + s[4],
                ),
                True,
            )

    def offer(x, archived=None, position=None):
        if "pct" in x:
            r = fields(x, CAMPAIGN)
            r.update(
                sku=x["sku"] or None,
                category_id=d.category_ids[x["category"]] if x["category"] else None,
                excluded_sku=x["exclude"] or None,
                tier_id=ref.tier(x["tier"]),
                archive_position=archived,
                rate_bps=x.get("rate_bps", x["pct"] * 100),
            )
            put(c, m.Campaign, r, True)
        elif "targets" in x:
            put(
                c,
                m.PriceOffer,
                dict(
                    fields(x, OFFER),
                    starts_on=x["start_date"] or None,
                    ends_on=x["end_date"] or None,
                    archive_position=archived,
                    display_order=position,
                ),
                True,
            )
            for i, value in enumerate(x["targets"]):
                put(
                    c,
                    m.OfferTarget,
                    dict(
                        offer_code=x["id"],
                        revision=x["version"],
                        sequence_no=i,
                        category_id=value if x["scope"] == "categories" else None,
                        product_id=value if x["scope"] != "categories" else None,
                    ),
                    True,
                )
            for i, value in enumerate(x["channels"]):
                put(
                    c,
                    m.OfferChannel,
                    dict(
                        offer_code=x["id"],
                        revision=x["version"],
                        sequence_no=i,
                        channel_type=value,
                    ),
                    True,
                )
        else:
            put(
                c,
                m.RewardHistory,
                dict(
                    fields(x, ARCHIVE),
                    tier_id=ref.tier(x["tier"]),
                    matching_category_id=reward_category_id(d, x),
                    matching_sku=x["match_sku"] or None,
                    archive_position=archived,
                ),
                True,
            )

    if changed("versions", "promos", "discounts"):
        for i, x in enumerate(d.versions[ref.archives :], ref.archives):
            offer(x, i)
        for i, x in enumerate(d.discounts):
            offer(x, position=i)
        for x in d.promos:
            offer(x)


def preferences(c, d, settings):
    d.preferences["business"] = project(
        settings,
        {k: k for k in ("business_name", "business_type", "country", "branch_city")},
    )
    for r in rows(
        c,
        projection(m.Administrator).where(
            m.Administrator.display_name.is_not(None)
            | m.Administrator.notify_sales.is_not(None)
        ),
    ):
        data = d.preferences.setdefault(str(r["admin_id"]), {})
        if r["display_name"] is not None:
            data["profile"] = dict(
                displayName=r["display_name"],
                email=r["profile_email"],
                phone=r["profile_phone"],
            )
        if r["notify_sales"] is not None:
            data["notifications"] = [k for k in NOTICES if r["notify_" + k]]


def save_settings(ref, d):
    c = ref.c
    business = d.preferences.get("business", {})
    update(
        c,
        m.ProgramSettings,
        m.ProgramSettings.id,
        1,
        dict(
            business_day=d.stamp,
            active_version=d.rules["version"],
            program_budget=d.budget,
            rewards_budget=d.catalog_budget,
            spent_rsd=d.cost,
            signing_secret=d.secret,
            **{
                k: business.get(k)
                for k in ("business_name", "business_type", "country", "branch_city")
            },
        ),
    )
    for k, data in d.preferences.items():
        if not k.isdigit():
            continue
        values = {}
        if "profile" in data:
            values.update(
                fields(
                    data["profile"],
                    dict(
                        displayName="display_name",
                        email="profile_email",
                        phone="profile_phone",
                    ),
                )
            )
        if "notifications" in data:
            values.update({"notify_" + n: n in data["notifications"] for n in NOTICES})
        update(c, m.Administrator, m.Administrator.admin_id, int(k), values)
