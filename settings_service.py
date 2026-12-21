"""Persist account preferences separately for each administrator."""

from flask import request, g, redirect


def account_settings(d, page):
    prefs = d.preferences.setdefault(str(d.operator_id), {})
    if request.method != "POST":
        return prefs
    f = request.form
    if page == "notifications":
        prefs["notifications"] = [
            k for k in ("sales", "inventory", "loyalty", "security") if k in f
        ]
    elif page == "personal-information":
        prefs["profile"] = {
            k: f.get(k, "").strip()[:150] for k in ("displayName", "email", "phone")
        }
    elif page == "my-business":
        keys = dict(
            businessName="business_name",
            businessType="business_type",
            businessCountry="country",
            branchName="branch_name",
            branchCity="branch_city",
            branchAddress="branch_address",
        )
        values = {v: f.get(k, "").strip()[:150] for k, v in keys.items()}
        if not values["business_name"] or not values["branch_name"]:
            return "Enter a business and branch name.", 400
        d.preferences["business"] = values
        g.store.db.update(
            "Sales_Channels",
            g.store.branch["primary"],
            dict(
                channel_name=values["branch_name"],
                sales_channel_address=values["branch_address"],
            ),
        )
    d.log("Settings saved", page)
    return redirect(request.path)
