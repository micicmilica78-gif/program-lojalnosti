"""Flask entry point, module navigation and page-specific views."""

from functools import wraps
import os
import secrets

from sqlalchemy import exc as sa_exc
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from course_app import app as course_app
from db_management import install_management
from account_auth import install_auth, login_view

from flask import Flask, redirect, render_template, request, session, url_for

from workspace import current, install
from loyalty import ROLES
from catalog import CATEGORY_NAME_LIMIT, save_catalog
from settings_service import account_settings
from staff_accounts import install_staff

BUSINESS_DATA = dict(
    business_name="Business name",
    business_id="BUS-001",
    business_type="Electronics Retail",
    country="Serbia",
    currency="RSD",
    branch_name="Main Branch",
    branch_city="",
    branch_address="",
)
app = Flask(__name__)
app.add_url_rule(
    "/favicon.ico", endpoint="static", defaults={"filename": "favicon.ico"}
)
app.secret_key = os.environ.get("LOYALTY_SESSION_SECRET") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


def login_required(view):
    """Send visitors who are not signed in back to the login page."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapper


# Modules

MODULES = {
    "items": {
        "name": "Items",
        "categories": {
            "Product Catalog": ["Item Library", "Categories"],
            "Inventory Management": ["Inventory", "Stock Reservations"],
            "Pricing & Promotions": ["Discounts", "Promotions", "Early Access"],
        },
    },
    "reports": {
        "name": "Reports",
        "categories": {
            "Sales Analytics": [
                "Sales Summary",
                "Sales Trends",
                "Item Sales",
                "Category Sales",
                "Discount Performance",
            ],
            "Program Overview": [
                "Dashboard",
                "Budgets & Profitability",
                "Campaigns & Reviews",
            ],
            "Loyalty Analytics": [
                "Loyalty Overview",
                "Points Issued",
                "Points Redeemed",
                "Outstanding Points",
                "Reward Redemption",
            ],
            "Customer Analytics": [
                "Customer Acquisition",
                "Customer Activity",
                "Customer Retention",
                "Repeat Purchase Rate",
                "Membership Growth",
                "Membership Distribution",
            ],
            "Financial Reports": ["Transactions", "Refunds", "Reconciliation"],
            "Operations": ["Audit Log", "Custom Reports", "Reporting Timeframes"],
        },
    },
    "payments": {
        "name": "Payments",
        "categories": {
            "Transactions": [
                "All Transactions",
                "Transaction Details",
                "Refunds",
                "Voids",
            ],
            "Checkout": ["POS Checkout", "Online Cart", "Payment Incidents"],
            "Orders": [
                "All Orders",
                "Shipments",
                "Order Partners",
                "Fulfillment Settings",
            ],
        },
    },
    "staff": {
        "name": "Staff",
        "categories": {
            "Team Management": [
                "Team Members",
                "Roles & Permissions",
                "Store Assignments",
                "Employee Accounts",
            ],
            "Activity": ["Staff Activity"],
        },
    },
    "customers": {
        "name": "Customers",
        "categories": {
            "Members": [
                "Member Directory",
                "Customer Directory",
                "Customer Profiles",
                "Customer Groups",
                "Member Registration",
                "Member Requests",
                "Student Verification",
            ],
            "Points & Rewards": ["Points Management", "Reward Catalog"],
            "Engagement": ["Customer Activity", "Reviews", "Notifications & Consents"],
            "Member view": ["Member Portal"],
        },
    },
    "settings": {
        "name": "Settings",
        "categories": {
            "Account Settings": [
                "Personal Information",
                "My Business",
                "Notifications",
                "Security",
            ],
            "Loyalty Program Settings": [
                "Points Rules",
                "Redemption Rules",
                "Membership Levels",
                "Membership Registration",
            ],
            "Store Management": [
                "Store Locations",
                "Store Information",
                "Sales Channels",
            ],
            "Integrations": [
                "POS Integration",
                "E-commerce Integration",
                "API & Connections",
            ],
            "Database": ["Database Tables"],
        },
    },
}

# Page-specific routes. Shared program views are registered by workspace.install.
PAGE_LINKS = {
    ("items", "Item Library"): "item_library",
    ("items", "Categories"): "categories_page",
    ("items", "Inventory"): "inventory_page",
    ("items", "Discounts"): "discounts_page",
    ("staff", "Team Members"): "team_members_page",
    ("staff", "Roles & Permissions"): "roles_permissions_page",
    ("staff", "Store Assignments"): "store_assignments_page",
    ("staff", "Staff Activity"): "staff_activity_page",
    ("settings", "Personal Information"): "personal_information_page",
    ("settings", "My Business"): "my_business_page",
    ("settings", "Notifications"): "notifications_settings_page",
    ("settings", "Security"): "security_settings_page",
    ("settings", "Store Locations"): "store_locations_settings_page",
    ("settings", "Store Information"): "store_information_page",
    ("settings", "Sales Channels"): "sales_channels_settings_page",
    ("settings", "POS Integration"): "pos_integration_settings_page",
    ("settings", "E-commerce Integration"): "ecommerce_integration_settings_page",
    ("settings", "API & Connections"): "api_connections_settings_page",
    ("payments", "All Transactions"): "all_transactions_page",
    ("reports", "Sales Summary"): "sales_summary_page",
    ("reports", "Sales Trends"): "sales_trends_page",
    ("reports", "Item Sales"): "item_sales_page",
    ("reports", "Category Sales"): "category_sales_page",
    ("reports", "Discount Performance"): "discount_performance_page",
    ("reports", "Loyalty Overview"): "loyalty_overview_page",
    ("reports", "Points Issued"): "points_issued_page",
    ("reports", "Points Redeemed"): "points_redeemed_page",
    ("reports", "Outstanding Points"): "outstanding_points_page",
    ("reports", "Reward Redemption"): "reward_redemption_page",
    ("reports", "Customer Acquisition"): "customer_acquisition_report_page",
    ("reports", "Customer Activity"): "customer_activity_report_page",
    ("reports", "Customer Retention"): "customer_retention_report_page",
    ("reports", "Repeat Purchase Rate"): "repeat_purchase_rate_report_page",
    ("reports", "Membership Growth"): "membership_growth_report_page",
    ("reports", "Membership Distribution"): "membership_distribution_report_page",
    ("reports", "Transactions"): "financial_transactions_report_page",
    ("reports", "Refunds"): "financial_refunds_report_page",
    ("reports", "Reconciliation"): "financial_reconciliation_report_page",
    ("reports", "Custom Reports"): "custom_reports_page",
    ("reports", "Reporting Timeframes"): "reporting_timeframes_page",
    ("payments", "Transaction Details"): "transaction_details_page",
    ("customers", "Member Directory"): "account_home",
    ("staff", "Employee Accounts"): "staff_accounts_admin",
    ("settings", "Database Tables"): "database_index",
}

install(app, MODULES, BUSINESS_DATA, PAGE_LINKS)


@app.route("/", methods=["GET", "POST"])
def login():
    return login_view()


@app.route("/forgot-password")
def forgot_password():
    return render_template("auth/forgot_password.html")


@app.route("/welcome-page")
@login_required
def welcome_page():
    return render_template("auth/welcome_page.html", username=session["username"])


# Module entry points

MODULE_HOME = {
    "items": "item_library",
    "payments": "all_transactions_page",
    "customers": "customer_directory_page",
    "reports": "sales_summary_page",
    "staff": "team_members_page",
    "settings": "personal_information_page",
}


@app.route("/module/<module>")
@login_required
def module_page(module):
    return redirect(url_for(MODULE_HOME.get(module, "welcome_page")))


def _render_module(template, module, active_item, **context):
    """Add the same navigation and business context to each module page."""
    info = MODULES[module]
    return render_template(
        template,
        username=session["username"],
        module=module,
        module_name=info["name"],
        categories=info["categories"],
        active_item=active_item,
        **context,
        **dict(BUSINESS_DATA, **current().preferences.get("business", {})),
    )


def _render_report(report_page, page_title, page_description, **data):
    return _render_module(
        f"modules/reports/{report_page}.html",
        "reports",
        page_title,
        report_page=report_page,
        page_title=page_title,
        page_description=page_description,
        **data,
    )


# Reports


@login_required
def _render_sales_report(report_page, page_title, page_description):
    return _render_report(
        report_page,
        page_title,
        page_description,
        transactions=current().sales(),
        products=current().catalog(current().products),
        product_categories=current().categories,
    )


@app.route("/module/reports/sales-summary")
def sales_summary_page():
    return _render_sales_report(
        "sales_summary",
        "Sales Summary",
        "Review recorded sales totals across retail and online channels.",
    )


@app.route("/module/reports/sales-trends")
def sales_trends_page():
    return _render_sales_report(
        "sales_trends",
        "Sales Trends",
        "Explore daily completed sales across the available records.",
    )


@app.route("/module/reports/item-sales")
def item_sales_page():
    return _render_sales_report(
        "item_sales",
        "Item Sales",
        "Compare product quantities and recorded line values from completed sales.",
    )


@app.route("/module/reports/category-sales")
def category_sales_page():
    return _render_sales_report(
        "category_sales",
        "Category Sales",
        "Review completed item sales grouped by their catalog categories.",
    )


@app.route("/module/reports/discount-performance")
def discount_performance_page():
    return _render_sales_report(
        "discount_performance",
        "Discount Performance",
        "Review promotional discounts recorded on completed transactions.",
    )


@login_required
def _render_loyalty_report(report_page, page_title, page_description):
    return _render_report(
        report_page,
        page_title,
        page_description,
        customers=current().public_members(),
        point_events=current().events,
        reward_catalog=[dict(r, id=sku) for sku, r in current().rewards.items()],
        loyalty_rules=current().rules,
        membership_levels=current().levels,
    )


@app.route("/module/reports/loyalty-overview")
def loyalty_overview_page():
    return _render_loyalty_report(
        "loyalty_overview",
        "Loyalty Overview",
        "Review recorded loyalty participation, issued points, and redemptions.",
    )


@app.route("/module/reports/points-issued")
def points_issued_page():
    return _render_loyalty_report(
        "points_issued",
        "Points Issued",
        "Review point awards recorded in the loyalty ledger.",
    )


@app.route("/module/reports/points-redeemed")
def points_redeemed_page():
    return _render_loyalty_report(
        "points_redeemed",
        "Points Redeemed",
        "Review points used as purchase credit or for catalog rewards.",
    )


@app.route("/module/reports/outstanding-points")
def outstanding_points_page():
    return _render_loyalty_report(
        "outstanding_points",
        "Outstanding Points",
        "Review member balances and the nominal RSD value of unused points.",
    )


@app.route("/module/reports/reward-redemption")
def reward_redemption_page():
    return _render_loyalty_report(
        "reward_redemption",
        "Reward Redemption",
        "Review catalog rewards redeemed by loyalty members.",
    )


@login_required
def _render_customer_analytics_report(report_page, page_title, page_description):
    return _render_report(
        report_page,
        page_title,
        page_description,
        customers=current().public_members(),
        transactions=current().sales(),
        membership_levels=current().levels,
    )


@login_required
def _render_financial_report(report_page, page_title, page_description):
    return _render_report(
        report_page,
        page_title,
        page_description,
        transactions=current().transactions(),
    )


@app.route("/module/reports/financial-transactions")
def financial_transactions_report_page():
    return _render_financial_report(
        "financial_transactions",
        "Transactions",
        "Analyze recorded payment volume and average transaction value.",
    )


@app.route("/module/reports/refunds")
def financial_refunds_report_page():
    return _render_financial_report(
        "financial_refunds",
        "Refunds",
        "Analyze recorded refund amounts and rates across transactions.",
    )


@app.route("/module/reports/reconciliation")
def financial_reconciliation_report_page():
    return _render_financial_report(
        "financial_reconciliation",
        "Reconciliation",
        "Compare expected payment settlements with recorded account amounts.",
    )


@login_required
def _render_operations_report(report_page, page_title, page_description):
    return _render_report(
        report_page,
        page_title,
        page_description,
        transactions=current().transactions(),
        point_events=current().events,
        customers=current().public_members(),
        products=current().catalog(current().products),
    )


@app.route("/module/reports/custom-reports")
def custom_reports_page():
    return _render_operations_report(
        "custom_reports",
        "Custom Reports",
        "Build a read-only report from the available data.",
    )


@app.route("/module/reports/reporting-timeframes")
def reporting_timeframes_page():
    return _render_operations_report(
        "reporting_timeframes",
        "Reporting Timeframes",
        "Choose a comparison period to carry across the Reports workspace.",
    )


@app.route("/module/reports/customer-acquisition")
def customer_acquisition_report_page():
    return _render_customer_analytics_report(
        "customer_acquisition",
        "Customer Acquisition",
        "Review customer growth by recorded acquisition source and period.",
    )


@app.route("/module/reports/customer-activity")
def customer_activity_report_page():
    return _render_customer_analytics_report(
        "customer_activity_analytics",
        "Customer Activity",
        "Review purchase activity by weekday and hour in completed transactions.",
    )


@app.route("/module/reports/customer-retention")
def customer_retention_report_page():
    return _render_customer_analytics_report(
        "customer_retention",
        "Customer Retention",
        "Review first-observed purchase cohorts and their recorded return activity.",
    )


@app.route("/module/reports/repeat-purchase-rate")
def repeat_purchase_rate_report_page():
    return _render_customer_analytics_report(
        "repeat_purchase_rate",
        "Repeat Purchase Rate",
        "Review repeated purchases among identified members in available history.",
    )


@app.route("/module/reports/membership-growth")
def membership_growth_report_page():
    return _render_customer_analytics_report(
        "membership_growth",
        "Membership Growth",
        "Review member totals and registration growth represented in data.",
    )


@app.route("/module/reports/membership-distribution")
def membership_distribution_report_page():
    return _render_customer_analytics_report(
        "membership_distribution",
        "Membership Distribution",
        "Review member assignment across the three membership levels.",
    )


# Items


@app.route("/module/items/item-library", methods=["GET", "POST"])
@login_required
def item_library():
    if request.method == "POST":
        return save_catalog(current(), "item-library")
    return _render_module(
        "modules/items/item_library.html",
        "items",
        "Item Library",
        products=current().catalog(current().products),
    )


@app.route("/module/items/categories", methods=["GET", "POST"])
@login_required
def categories_page():
    if request.method == "POST":
        return save_catalog(current(), "categories")
    return _render_module(
        "modules/items/categories.html",
        "items",
        "Categories",
        category_name_limit=CATEGORY_NAME_LIMIT,
        product_categories=current().categories,
        products=current().catalog(current().products),
    )


@app.route("/module/items/inventory")
@login_required
def inventory_page():
    store = request.args.get("store", "primary")
    if store not in current().stores:
        return redirect(url_for("inventory_page"))
    return _render_module(
        "modules/items/inventory.html",
        "items",
        "Inventory",
        store=store,
        products=current().catalog(current().products, store),
        variants=current().catalog([], store),
        product_categories=current().categories,
        units=[dict(id="unit", name="Unit", abbreviation="pc")],
        inventory_settings=dict(low_stock_threshold=3),
    )


@app.route("/module/items/discounts")
@login_required
def discounts_page():
    return _render_module(
        "modules/items/discounts.html",
        "items",
        "Discounts",
        discounts=current().discounts,
        products=current().catalog(current().products),
        product_categories=current().categories,
    )


@app.route("/module/payments/transactions")
@login_required
def all_transactions_page():
    return _render_module(
        "modules/payments/all_transactions.html",
        "payments",
        "All Transactions",
        transactions=current().transactions(),
        loyalty_rules=current().rules,
    )


@app.route("/module/payments/transaction-details")
@login_required
def transaction_details_page():
    requested_id = request.args.get("transaction_id", "").strip()
    transactions = current().transactions()
    if requested_id.isdigit():
        from flask import g

        requested_id = next(
            (
                key.replace("ORD-", "TXN-")
                for key, r in g.store.orders.items()
                if r["transaction_id"] == int(requested_id)
            ),
            "SQL-" + requested_id,
        )
    if not transactions and not requested_id:
        return all_transactions_page()
    transaction = next(
        (item for item in transactions if item["id"] == requested_id),
        None if requested_id else transactions[0],
    )

    if not transaction:
        return "Transaction not found", 404
    return _render_module(
        "modules/payments/transaction_details.html",
        "payments",
        "Transaction Details",
        transaction=transaction,
        transactions=transactions,
        loyalty_rules=current().rules,
    )


@login_required
def _render_staff_page(active_item, template_name, page_key, page_description):
    roles = [
        dict(
            name=k,
            description=v,
            assigned_count=sum(person["role"] == k for person in current().staff),
        )
        for k, v in ROLES.items()
    ]
    return _render_module(
        f"modules/staff/{template_name}.html",
        "staff",
        active_item,
        page_key=page_key,
        page_title=active_item,
        page_description=page_description,
        staff_members=current().staff,
        staff_roles=roles,
        permission_matrix=roles,
        staff_activity=[
            dict(
                id=r["id"],
                occurred_at=r["date"],
                event=r["action"],
                area=r["actor"],
                reference=r["ref"],
                member_id="ADMIN-" + str(r.get("operator_id")),
                team_member_id="ADMIN-" + str(r.get("operator_id")),
                action=r["action"],
                description=r["reason"],
                store_name=current().stores["primary"],
                type=r["action"],
            )
            for r in current().audit
        ],
    )


@app.route("/module/staff/team-members")
def team_members_page():
    return _render_staff_page(
        "Team Members",
        "team_members",
        "team-members",
        "Review team member profiles, role assignments, and invitation status.",
    )


@app.route("/module/staff/roles-permissions")
def roles_permissions_page():
    return _render_staff_page(
        "Roles & Permissions",
        "roles_permissions",
        "roles-permissions",
        "Review example role presets and access areas for the staff prototype.",
    )


@app.route("/module/staff/store-assignments")
def store_assignments_page():
    return _render_staff_page(
        "Store Assignments",
        "store_assignments",
        "store-assignments",
        "Review which team members are assigned to the current store.",
    )


@app.route("/module/staff/activity")
def staff_activity_page():
    return _render_staff_page(
        "Staff Activity",
        "staff_activity",
        "staff-activity",
        "Review actions recorded under administrator accounts.",
    )


# Account settings


@login_required
def _render_account_settings_page(
    active_item, template_name, page_key, page_description
):
    prefs = account_settings(current(), page_key)
    if request.method == "POST":
        return prefs
    return _render_module(
        f"modules/settings/account_settings/{template_name}.html",
        "settings",
        active_item,
        profile=prefs.get("profile", {}),
        notifications=prefs.get("notifications", ["sales", "security"]),
        page_key=page_key,
        page_title=active_item,
        page_description=page_description,
    )


@app.route("/module/settings/personal-information", methods=["GET", "POST"])
def personal_information_page():
    return _render_account_settings_page(
        "Personal Information",
        "personal_information",
        "personal-information",
        "Review the profile details shown in the current account.",
    )


@app.route("/module/settings/my-business", methods=["GET", "POST"])
def my_business_page():
    return _render_account_settings_page(
        "My Business",
        "my_business",
        "my-business",
        "Review the business and primary branch details used in the prototype.",
    )


@app.route("/module/settings/notifications", methods=["GET", "POST"])
def notifications_settings_page():
    return _render_account_settings_page(
        "Notifications",
        "notifications",
        "notifications",
        "Manage notification preferences for the account.",
    )


@app.route("/module/settings/security")
def security_settings_page():
    return _render_account_settings_page(
        "Security",
        "security",
        "security",
        "Review security controls available in the current login.",
    )


# Store management settings


@login_required
def _render_store_management_page(
    active_item, template_name, page_key, page_description
):
    return _render_module(
        f"modules/settings/store_management/{template_name}.html",
        "settings",
        active_item,
        page_key=page_key,
        page_title=active_item,
        page_description=page_description,
        store_locations=current().locations,
    )


@app.route("/module/settings/store-locations")
def store_locations_settings_page():
    return _render_store_management_page(
        "Store Locations",
        "store_locations",
        "store-locations",
        "Review simulated branch locations and fulfillment points.",
    )


@app.route("/module/settings/store-information")
def store_information_page():
    return _render_store_management_page(
        "Store Information",
        "store_information",
        "store-information",
        "Review known branch details and operating information not yet configured.",
    )


@app.route("/module/settings/sales-channels")
def sales_channels_settings_page():
    return _render_store_management_page(
        "Sales Channels",
        "sales_channels",
        "sales-channels",
        "Review sales channels and the configuration details still to be defined.",
    )


# Device management settings


@login_required
def _render_integration_settings_page(
    active_item, template_name, page_key, page_description
):
    return _render_module(
        f"modules/settings/integrations/{template_name}.html",
        "settings",
        active_item,
        page_key=page_key,
        page_title=active_item,
        page_description=page_description,
        pos_integrations=[],
        ecommerce_integrations=[],
        api_connections=[],
        integration_locations=current().locations,
    )


@app.route("/module/settings/pos-integration")
def pos_integration_settings_page():
    return _render_integration_settings_page(
        "POS Integration",
        "pos_integration",
        "pos-integration",
        "Review point-of-sale provider setup and branch mapping placeholders.",
    )


@app.route("/module/settings/e-commerce-integration")
def ecommerce_integration_settings_page():
    return _render_integration_settings_page(
        "E-commerce Integration",
        "ecommerce_integration",
        "e-commerce-integration",
        "Review external storefront setup and the data synchronization scope still to be decided.",
    )


@app.route("/module/settings/api-connections")
def api_connections_settings_page():
    return _render_integration_settings_page(
        "API & Connections",
        "api_connections",
        "api-connections",
        "Review API access, webhooks, and external connection placeholders.",
    )


# Legacy settings entry and sign-out


@app.route("/settings")
def settings():
    return redirect(url_for("module_page", module="settings"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


install_auth(app)
install_management(app)
install_staff(app)


# Database errors never reach the user as an unexplained 500 page. Any 4xx/5xx
# response rolls back the request transaction, so nothing is saved partially.


@app.errorhandler(sa_exc.IntegrityError)
def database_conflict(error):
    app.logger.warning("Database constraint rejected a change: %s", error.orig.args[0])
    return "The change conflicts with related records. Nothing was saved.", 409


@app.errorhandler(sa_exc.DBAPIError)
def database_unavailable(error):
    app.logger.error("Database error: %s", type(error).__name__)
    return "Database unavailable. Check that MariaDB is running.", 503


# Both interfaces use the same repository and loyalty rules.

course_app.config.update(SESSION_COOKIE_NAME="course_session", SESSION_COOKIE_PATH="/course")
app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {"/course": course_app})

if __name__ == "__main__":
    app.run(host="127.0.0.1", debug=False)
