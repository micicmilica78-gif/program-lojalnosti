"""Per-login demo workspaces. The session holds the username and workspace key."""

import re
from collections import OrderedDict
from copy import deepcopy
from decimal import Decimal
from functools import partial
from hashlib import sha256
from io import BytesIO
from secrets import token_urlsafe
from threading import RLock

from flask import (
    Response,
    abort,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from demo_access import APPROVERS, EMPLOYEES, operator
from loyalty import (
    ROLES,
    check,
    day_of,
    earnings,
    shift,
    shipping,
    wallet,
)

# Preserve the original workspace helper imports for callers.
from program_actions import administer as administer
from program_actions import correct_balance as correct_balance
from program_actions import integer as integer
from program_actions import perform

PAGES = {
    "customers": [
        ("directory", "Customer Directory", "customer_directory", "members"),
        ("profiles", "Customer Profiles", "customer_profiles", "profile"),
        ("groups", "Customer Groups", "customer_groups", "members"),
        ("activity", "Customer Activity", "customer_activity", "activity"),
        ("portal", "Member Portal", "portal", "portal"),
        ("register", "Member Registration", "register", "register"),
        ("requests", "Member Requests", "requests", "requests"),
        ("student", "Student Verification", "student", "student"),
        ("notifications", "Notifications & Consents", "consents", "consents"),
        ("catalog", "Reward Catalog", "catalog", "catalog"),
        ("points", "Points Management", "management", "management"),
        ("reviews", "Reviews", "reviews", "reviews"),
    ],
    "settings": [
        ("points-rules", "Points Rules", "points_rules", "rules"),
        ("redemption-rules", "Redemption Rules", "redemption_rules", "redemption"),
        (
            "membership-levels",
            "Membership Levels",
            "membership_level_settings",
            "levels",
        ),
        (
            "membership-registration",
            "Membership Registration",
            "membership_registration",
            "registration",
        ),
    ],
    "payments": [
        ("refunds", "Refunds", "refunds", "refunds"),
        ("voids", "Voids", "voids", "voids"),
        ("orders/all", "All Orders", "all_orders", "orders"),
        ("orders/shipments", "Shipments", "shipments", "shipments"),
        ("orders/partners", "Order Partners", "order_partners", "partners"),
        (
            "orders/fulfillment-settings",
            "Fulfillment Settings",
            "fulfillment_settings",
            "fulfillment",
        ),
        ("pos", "POS Checkout", "pos", "pos"),
        ("cart", "Online Cart", "cart", "cart"),
        ("incidents", "Payment Incidents", "incidents", "incidents"),
    ],
    "reports": [
        ("dashboard", "Dashboard", "dashboard", "dashboard"),
        ("budgets", "Budgets & Profitability", "budgets", "budgets"),
        ("campaigns", "Campaigns & Reviews", "campaigns", "campaigns"),
        ("audit", "Audit Log", "audit", "audit"),
    ],
    "items": [
        ("promotions", "Promotions", "promotions", "promotions"),
        ("access", "Early Access", "early_access", "launch"),
        ("availability", "Stock Reservations", "reservations", "inventory"),
    ],
}
MAX_WORKSPACES = 48
spaces = OrderedDict()
lock = RLock()


def current():
    """Load and tick the current login once per request under the workspace lock."""
    if "demo" not in g:
        key = session.setdefault("workspace", token_urlsafe(18))
        if key not in spaces:
            if len(spaces) >= MAX_WORKSPACES:
                spaces.popitem(last=False)
            spaces[key] = factory()
        spaces.move_to_end(key)
        g.demo = spaces[key]
        g.demo.tick()
    return g.demo


OLD_LINKS = {
    "customers/feedback": "reviews_page",
    "customers/memberships": "customer_directory_page",
    "customers/membership-levels": "membership_level_settings_page",
    "customers/points-rewards": "management_page",
    "customers/qr-codes": "customer_profiles_page",
    "payments/orders": "all_orders_page",
    "reports/activity-log": "audit_page",
}


def redirect_old(endpoint):
    return redirect(
        url_for(
            endpoint,
            **{
                key: request.args[key]
                for key in ("member_id", "order", "store", "comparison")
                if key in request.args
            },
        )
    )


PAGE_DESCRIPTIONS = {
    "members": "Find members and review account status, level and eligible spending.",
    "profile": "Review a member’s balance, purchases and support history.",
    "register": "Create a temporary account or complete full registration.",
    "portal": "View your digital card, points, benefits and receipts.",
    "management": "Track grants, reservations and adjustments for one account.",
    "requests": "Review account requests and check posted adjustments.",
    "student": "Verify student eligibility and review the renewal date.",
    "consents": "Review channel permissions and simulated deliveries.",
    "reviews": "Moderate verified reviews and track reward decisions.",
    "activity": "Search point changes and purchases across members.",
    "catalog": "Manage reward offers, compatibility and availability.",
    "dashboard": "Monitor the loyalty program and explore demo workflows.",
    "budgets": "Monitor benefit costs and simulate future program rules.",
    "audit": "Trace business events, access and decisions in this demo.",
    "campaigns": "Compare campaign costs and review outcomes.",
    "inventory": "Check sale and reward holds against physical stock.",
    "launch": "Manage release dates and early purchasing for Special Tier members.",
    "promotions": "Review retail discounts and set up member offers.",
    "pos": "Identify the customer and review the purchase before payment.",
    "cart": "Estimate points, choose rewards and confirm delivery.",
    "incidents": "Resolve uncertain payments and retry receipt synchronization.",
    "orders": "Find orders, review payments and manage fulfillment.",
    "partners": "Review qualifying partner payments and bonus eligibility.",
    "refunds": "Check returned units and their original payment amounts.",
    "voids": "Review cancelled units and released reservations.",
    "shipments": "Track dispatch and delivery of online orders.",
    "registration": "Review enrollment, activation and account status rules.",
    "levels": "Review tier thresholds, benefits and level changes.",
    "redemption": "Review spending limits, point reservations and consent.",
    "rules": "Review earning rates and estimate points on a purchase.",
    "fulfillment": "Review shipping thresholds, delivery fees and pickup.",
}


def number_text(value):
    if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return format(value, ",").translate(str.maketrans(",.", ".,"))
    return value


def display_value(value):
    if isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:[+-]\d\d:\d\d)?)?", value
    ):
        return value[:16].replace("T", " ")
    return number_text(value)


def install(app, modules, business, create, page_links):
    global factory
    factory = create
    links = dict(page_links)
    for path, endpoint in OLD_LINKS.items():
        app.add_url_rule(
            "/module/" + path, "legacy_" + endpoint, partial(redirect_old, endpoint)
        )
    for module, entries in PAGES.items():
        categories = modules[module]["categories"]
        for path, title, name, view in entries:
            endpoint = name + "_page"
            links[module, title] = endpoint
            app.add_url_rule(
                "/module/" + module + "/" + path,
                endpoint,
                partial(
                    render_work,
                    module,
                    title,
                    view,
                    categories,
                    dict(business, module_name=modules[module]["name"]),
                ),
                methods=["GET", "POST"],
            )
    app.jinja_env.globals.update(
        program_links=links,
        roles=ROLES,
        approvers=APPROVERS,
        employees=EMPLOYEES,
        wallet=wallet,
        shift=shift,
        day_of=day_of,
        shipping=shipping,
        earnings=earnings,
        token=token_urlsafe,
    )
    app.jinja_env.filters.update(num=number_text, display=display_value)

    @app.before_request
    def lock_demo():
        if request.endpoint != "static":
            lock.acquire()
            g.locked = True

    @app.teardown_request
    def unlock_demo(error):
        if g.pop("locked", False):
            lock.release()

    @app.context_processor
    def demo_context():
        return {"demo": current()} if session.get("role") == "admin" and request.endpoint not in {"account_home", "login", "database_index", "database_table", "welcome_page"} else {}

    @app.get("/demo/card/<mid>")
    def qr_image(mid):
        if "username" not in session:
            abort(403)
        d = current()
        m = d.members.get(mid)
        if not m or m["status"] not in ("Temporary", "Active"):
            abort(404)
        try:
            import qrcode
            from qrcode.image.svg import SvgPathImage
        except ImportError:
            return Response(
                '<svg xmlns="http://www.w3.org/2000/svg" width="205" height="120"><text x="2" y="55">Install qrcode from requirements</text></svg>',
                mimetype="image/svg+xml",
            )
        stream = BytesIO()
        qrcode.make(d.issue_card(m)["token"], image_factory=SvgPathImage).save(stream)
        return Response(
            stream.getvalue(),
            mimetype="image/svg+xml",
            headers={"Cache-Control": "no-store"},
        )


def discard_workspace():
    """Forget this login's workspace on sign-out."""
    spaces.pop(session.get("workspace"), None)


def _retain_failed_attempt(original, attempt):
    """Keep only alarms and accepted scans when a form fails validation."""
    if attempt.alarms != original.alarms:
        original.alarms = attempt.alarms
    # A valid identification is consumed even if cart validation then fails.
    for scan, identified in attempt.scans.items():
        if scan not in original.scans:
            original.scans[scan] = identified
            original.members[identified]["card"] = None
            original.log(
                "Card accepted", scan[1], scan[2] + " · invalid cart", "Cashier"
            )


def render_work(module, title, view, categories, business):
    if "username" not in session:
        return redirect(url_for("login"))
    d = current()
    mid = request.form.get("member_id") or request.args.get("member_id", d.active_id)
    if mid not in d.members:
        abort(404)
    if any(value not in d.stores for value in request.values.getlist("store")):
        abort(400)
    context = {}
    if request.method == "POST":
        clone = deepcopy(d)
        try:
            clone.actor = operator(view, request.form)
            check(
                not (view == "catalog" and request.args.get("mode") == "member"),
                "Member catalog is read-only.",
            )
            nonce = request.form.get("event_id")
            if nonce:
                digest = sha256(
                    repr((view, mid, sorted(request.form.lists()))).encode()
                ).hexdigest()
                if nonce in d.used_forms:
                    saved, location = d.used_forms[nonce]
                    if saved != digest:
                        clone.alarms.append(
                            [d.stamp, clone.actor, "Conflicting event", nonce[:40]]
                        )
                        raise ValueError(
                            "Event already processed with different details."
                        )
                    if request.form["action"] in ("quote", "quote_points"):
                        saved_quote = d.drafts[location][1]
                        return render_page(
                            d,
                            module,
                            title,
                            view,
                            categories,
                            business,
                            saved_quote["member_id"] or mid,
                            dict(
                                quote=saved_quote,
                                key=location,
                                notice="Existing estimate. Availability will be rechecked.",
                            ),
                        )
                    return redirect(location)
            if request.form["action"] == "reserve":
                params = d.drafts[request.form["key"]][0]
                check(
                    (view == "pos") == (params["location"] == "Retail Store")
                    and (not params["mid"] or params["mid"] == mid),
                    "Reopen checkout for this customer and channel.",
                )
            if request.form.get("action") == "reset":
                spaces[session["workspace"]] = factory()
                return redirect(url_for("dashboard_page"))
            result = perform(clone, clone.members[mid], request.form, context)
            if nonce and not isinstance(result, Response):
                clone.used_forms[nonce] = (
                    digest,
                    context.get("key") or context.get("redirect", request.full_path),
                )
            spaces[session["workspace"]] = g.demo = d = clone
            if isinstance(result, Response):
                return result
            if context.get("redirect"):
                return redirect(context["redirect"])
            mid = context.pop("mid", mid)
            context["notice"] = result
        except (
            KeyError,
            ValueError,
            StopIteration,
            OverflowError,
            IndexError,
        ) as error:
            context = {
                "error": (
                    str(error)
                    if type(error) is ValueError
                    else "The selection is no longer available."
                )
            }
            _retain_failed_attempt(d, clone)
    return render_page(d, module, title, view, categories, business, mid, context)


def render_page(d, module, title, view, categories, business, mid, context):
    m = d.members[mid]
    store = request.form.get("store") or request.args.get("store", "primary")
    if (
        view in ("pos", "cart")
        and request.args.get("recheck")
        and not context.get("quote")
    ):
        old = next(
            (
                o
                for o in d.orders
                if o["id"] == request.args["recheck"]
                and o["member_id"] == mid
                and o.get("recheck")
                and (view == "pos") == (o["channel"] == "Retail Store")
            ),
            None,
        )
        if old:
            context["recheck"] = old["recheck"]
            store = request.args.get("store", old["store"])
    if view == "portal" and m["status"] in ("Temporary", "Active"):
        d.issue_card(m)
    if view in ("profile", "portal"):
        d.access.insert(0, [d.now(), session["username"], mid, view])
    return render_template(
        "program/base.html",
        module=module,
        active_item=title,
        page_title=title,
        store=store,
        group_title=next(
            group for group, pages in categories.items() if title in pages
        ),
        page_description=(
            "Browse rewards and check eligibility for your account."
            if view == "catalog" and request.args.get("mode") == "member"
            else (
                "Explore active members by level and student status."
                if title == "Customer Groups"
                else PAGE_DESCRIPTIONS[view]
            )
        ),
        view=view,
        categories=categories,
        username=session["username"],
        m=m,
        mid=mid,
        w=wallet(m),
        d=d,
        orders=[o for o in d.orders if o["member_id"] in (mid, *m.get("linked", []))],
        **business,
        **context,
    )
