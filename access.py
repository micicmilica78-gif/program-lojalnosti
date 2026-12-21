"""Simulated operators and constrained form actions in a disposable demo."""

from loyalty import check
from flask import current_app

ACTIONS = {
    "dashboard": {"Demo operator": "reset advance"},
    "portal": {
        "Member": "activate contact choices review edit remove request export revoke recovery"
    },
    "register": {"Member": "register"},
    "profile": {"Customer Support": "revoke"},
    "management": {"Customer Support": "request"},
    "requests": {
        "Member": "request",
        "Store Manager": "decide",
        "Finance": "decide",
        "Program Manager": "decide",
        "Customer Support": "decide",
    },
    "student": {"Customer Support": "student"},
    "consents": {"Marketing": "notify retry"},
    "reviews": {"Moderator": "moderate", "Customer Support": "allow_edit"},
    "catalog": {"Program Manager": "catalog"},
    "launch": {"Marketing": "launch"},
    "promotions": {
        "Marketing": "promo discount",
        "Program Manager": "approve discount_decision",
    },
    "inventory": {"Inventory Associate": "stock"},
    "pos": {"Cashier": "quote quote_points reserve"},
    "cart": {"Member": "quote quote_points reserve"},
    "orders": {
        "Cashier": "capture unknown fail deliver send cancel return exchange replace add_reward",
        "IT Administrator": "sync",
    },
    "incidents": {"IT Administrator": "sync"},
    "audit": {"Store Manager": "resolve", "Analyst": "extract", "Finance": "extract"},
    "budgets": {"Finance": "budget simulate", "Program Manager": "apply_rule"},
}
APPROVERS = {
    "Correction": ("Store Manager", "Finance"),
    "Debt removal": ("Finance",),
    "Merge": ("Program Manager",),
    "Restore verified debt": ("Finance",),
    "Suspend": ("Customer Support",),
    "Reactivate": ("Customer Support",),
    "Close account": ("Customer Support",),
    "Date of birth": ("Customer Support",),
    "Unauthorized spending": ("Customer Support",),
    "Account recovery": ("Customer Support",),
    "Access or correction": ("Customer Support",),
    "Suspension appeal": ("Customer Support",),
}


# A single demo login can exercise different named employees, including two support agents.
EMPLOYEES = {
    "Customer Support": ("SUP-01", "SUP-02"),
    "Store Manager": ("TEAM-001",),
    "Program Manager": ("PROGRAM-01",),
    "Finance": ("FIN-01",),
}


def employee(role, form, deciding=False):
    if role not in EMPLOYEES:
        return role
    people = EMPLOYEES[role]
    person = form.get("employee") or people[-1 if deciding else 0]
    check(person in people, "Choose an employee assigned to this role.")
    return person


def operator(view, form):
    action = form.get("action")
    if not (current_app.testing and current_app.config.get("TEST_PROGRAM")):
        check(action not in ("reset", "advance"), "Clock controls are disabled.")
    rules = ACTIONS.get(view, {})
    roles = [role for role, actions in rules.items() if action in actions.split()]
    role = form.get("actor") or (roles[0] if len(roles) == 1 else "")
    check(
        role in roles, "This action is unavailable for the selected demo role or page."
    )
    if action in ("quote", "quote_points"):
        check(
            (form.get("pos") == "yes") == (view == "pos"),
            "Use the correct sales channel.",
        )
        if (
            view == "pos"
            and current_app.testing
            and current_app.config.get("TEST_PROGRAM")
        ):
            check(
                form.get("cashier", "TEAM-002") in ("TEAM-002", "TEAM-005", "TEAM-006"),
                "Choose an assigned cashier.",
            )
        elif view != "pos":
            check(
                form.get("channel", "Online Store") in ("Online Store", "Mobile"),
                "Choose an online channel.",
            )
    if action == "request":
        kind = form["kind"]
        check(
            kind in APPROVERS
            and (view == "management")
            == (
                kind
                in (
                    "Correction",
                    "Debt removal",
                    "Merge",
                    "Suspend",
                    "Reactivate",
                    "Restore verified debt",
                )
            ),
            "Select an allowed request type.",
        )
    return role
