"""Catalog commands run within the same transaction as the inventory checks."""

import re

import sqlalchemy as sa
from flask import g, redirect, request
from sqlalchemy import exc as sa_exc

import models
from loyalty import check

CATEGORY_NAME_LIMIT = 100


def save_catalog(d, page):
    form = request.form
    db = g.store.db
    try:
        if page == "categories":
            pk = form.get("categoryEditId")
            check(not pk or pk.isdigit(), "Category not found.")
            row = db.get("Product_Categories", int(pk)) if pk else None
            if form.get("archive"):
                check(row, "Category not found.")
                check(
                    not db.list("Products", dict(category=row["name"])),
                    "Move products before removing a category.",
                )
                check(
                    not category_in_use(db.session, pk),
                    "Remove the category from promotions and rewards first.",
                )
                db.session.execute(
                    sa.delete(models.ProductCategory).where(
                        models.ProductCategory.category_id == pk
                    )
                )
            else:
                name = form["categoryName"].strip()
                check(
                    0 < len(name) <= CATEGORY_NAME_LIMIT
                    and form["categoryStatus"] in ("Active", "Inactive"),
                    "Check name and status.",
                )
                check(
                    not any(
                        r["id"] != pk and r["name"].casefold() == name.casefold()
                        for r in d.categories
                    ),
                    "Duplicate category.",
                )
                vals = dict(
                    name=name,
                    description=form["categoryDescription"],
                    icon=form["categoryIcon"][:30],
                    status=form["categoryStatus"],
                )
                if row:
                    # Campaigns, offers and rewards refer to the category id,
                    # so they follow the new name.
                    db.update("Product_Categories", pk, vals)
                else:
                    db.insert("Product_Categories", vals)
            d.log("Category updated", pk or form["categoryName"])
        else:
            pk = form.get("productId")
            old = db.get("Products", int(pk)) if pk else None
            if form.get("archive") and old:
                check(
                    old["sku"] not in d.rewards,
                    "Keep products linked to reward offers.",
                )
                db.update("Products", pk, dict(status="Inactive"))
                d.log("Product archived", old["sku"])
            else:
                sku = form["productSKU"].strip()
                check(
                    re.fullmatch(r"[A-Za-z0-9._-]{1,80}", sku)
                    and (not old or old["sku"] == sku),
                    "Existing SKUs are permanent.",
                )
                check(old or not db.list("Products", dict(sku=sku)), "Duplicate SKU.")
                amount = int(form["productStock"])
                price = int(form["productPrice"])
                online = int(form.get("onlinePrice") or price)
                check(
                    0 < price <= 10**9 and 0 < online <= 10**9 and 0 <= amount <= 10**8,
                    "Invalid price or stock.",
                )
                category = form["productCategory"]
                check(
                    category in d.category_ids
                    and form["productStatus"] in ("Active", "Inactive"),
                    "Check category and status.",
                )
                values = dict(
                    name=form["productName"].strip(),
                    sku=sku,
                    price=price,
                    online_price=online,
                    category=category,
                    brand=form["productBrand"].strip(),
                    eligible=int("eligible" in form),
                    status=form["productStatus"],
                )
                check(
                    0 < len(values["name"]) <= 180 and 0 < len(values["brand"]) <= 100,
                    "Enter a name and brand.",
                )
                if old:
                    check(
                        values["status"] == "Active" or sku not in d.rewards,
                        "Keep reward products active.",
                    )
                    check(
                        amount >= d.stock[sku] - d.available(sku),
                        "Quantity cannot fall below reservations.",
                    )
                    db.update("Products", pk, values)
                else:
                    db.insert("Products", values)
                d.stock[sku] = amount
                d.log("Product saved", sku, str(amount))
        return redirect(request.path)
    except (ValueError, KeyError) as e:
        return (str(e) if type(e) is ValueError else "Check all fields."), 400
    except sa_exc.IntegrityError:
        # A 4xx response rolls back the whole request transaction.
        return "The change conflicts with related records. Nothing was saved.", 409


def category_in_use(session, category_id):
    references = (
        models.Campaign.category_id,
        models.OfferTarget.category_id,
        models.Reward.matching_category_id,
        models.RewardHistory.matching_category_id,
    )
    return bool(
        session.scalar(
            sa.select(
                sa.or_(
                    *(sa.exists().where(field == category_id) for field in references)
                )
            )
        )
    )
