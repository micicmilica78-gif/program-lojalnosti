"""ORM projections between the loyalty catalog and normalized MariaDB tables."""

from sqlalchemy import Integer, cast, func, select, update

from models import (
    Brand,
    ItemAmounts,
    Product,
    ProductCategory,
    ProductInventory,
    ProductVariant,
    RefundDetails,
    TransactionItem,
)
from orm import add, projection

PROJECTIONS = {
    "Refunds": projection(RefundDetails),
    "Products": select(
        Product.product_id,
        Product.sku,
        Product.product_name.label("name"),
        Brand.brand_name.label("brand"),
        ProductCategory.category_name.label("category"),
        cast(Product.price, Integer).label("price"),
        cast(func.coalesce(Product.online_price, Product.price), Integer).label(
            "online_price"
        ),
        Product.eligible,
        Product.status,
    )
    .outerjoin(Product.brand)
    .join(Product.category),
    "Product_Categories": select(
        ProductCategory.category_id,
        ProductCategory.category_name.label("name"),
        func.coalesce(ProductCategory.description, "").label("description"),
        ProductCategory.icon,
        ProductCategory.status,
    ),
    "Stock": select(
        ProductInventory.inventory_id.label("stock_id"),
        ProductInventory.sales_channel_id,
        Product.sku,
        ProductInventory.quantity,
    ).join(ProductInventory.product),
    "Order_Units": select(
        ItemAmounts.transaction_item_id.label("unit_id"),
        ItemAmounts.transaction_id,
        ItemAmounts.unit_ref,
        Product.sku,
        ItemAmounts.unit_state,
        cast(ItemAmounts.unit_price, Integer).label("paid"),
        cast(ItemAmounts.eligible, Integer).label("eligible"),
        ItemAmounts.delivered_at,
    )
    .select_from(ItemAmounts)
    .join(ProductVariant, ProductVariant.variant_id == ItemAmounts.variant_id)
    .join(ProductVariant.product)
    .where(ItemAmounts.unit_ref.is_not(None)),
}


def brand_id(session, name):
    pk = session.scalar(select(Brand.brand_id).where(Brand.brand_name == name))
    return pk if pk is not None else add(session, Brand, brand_name=name).brand_id


def category_id(session, name):
    pk = session.scalar(
        select(ProductCategory.category_id).where(ProductCategory.category_name == name)
    )
    if pk is None:
        raise ValueError("Unknown category")
    return pk


def product_id(session, sku):
    pk = session.scalar(select(Product.product_id).where(Product.sku == sku))
    if pk is None:
        raise ValueError("Unknown product SKU")
    return pk


def write(session, table, values, key=None):
    v = dict(values)
    if table == "Products":
        model = Product
        if "name" in v:
            v["product_name"] = v.pop("name")
        if "brand" in v:
            v["brand_id"] = brand_id(session, v.pop("brand"))
        if "category" in v:
            v["category_id"] = category_id(session, v.pop("category"))
    elif table == "Product_Categories":
        model = ProductCategory
        if "name" in v:
            v["category_name"] = v.pop("name")
    elif table == "Stock":
        model = ProductInventory
        if "sku" in v:
            v["product_id"] = product_id(session, v.pop("sku"))
    else:
        raise ValueError("Read-only projection")
    pk = model.__mapper__.primary_key[0].key
    if key is None:
        return getattr(add(session, model, **v), pk)
    changed = session.execute(
        update(model).where(getattr(model, pk) == key).values(v)
    ).rowcount
    if model is Product:
        product = session.get(Product, key, populate_existing=True)
        if product:
            session.execute(
                update(ProductVariant)
                .where(ProductVariant.product_id == key, ProductVariant.is_default == 1)
                .values(status=product.status, price=product.price)
            )
    return changed


def set_stock(session, channel, sku, quantity):
    pid = product_id(session, sku)
    stock = session.scalar(
        select(ProductInventory)
        .where(
            ProductInventory.product_id == pid,
            ProductInventory.sales_channel_id == channel,
        )
        .with_for_update()
    )
    if stock is None:
        stock = ProductInventory(product_id=pid, sales_channel_id=channel)
        session.add(stock)
    stock.quantity = quantity
    session.flush()


def default_variant(session, pid):
    product = session.get(Product, pid, with_for_update=True, populate_existing=True)
    if product is None:
        raise ValueError("Product not found.")
    existing = session.scalar(
        select(ProductVariant.variant_id).where(
            ProductVariant.product_id == pid, ProductVariant.is_default == 1
        )
    )
    if existing is not None:
        return existing
    return add(
        session,
        ProductVariant,
        product=product,
        sku=f"DEFAULT-{pid}",
        variant_name="Default",
        price=product.price,
        status=product.status,
        is_default=1,
    ).variant_id


def save_unit(session, transaction_id, unit, delivered):
    pid = product_id(session, unit["sku"])
    item = session.scalar(
        select(TransactionItem).where(TransactionItem.unit_ref == unit["id"])
    )
    if item is None:
        item = TransactionItem(
            transaction_id=transaction_id,
            variant_id=default_variant(session, pid),
            quantity=1,
            unit_ref=unit["id"],
        )
        session.add(item)
    item.unit_state = unit["state"]
    item.delivered_at = delivered
    session.flush()
    return item.transaction_item_id
