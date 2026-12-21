"""Map application catalog fields onto the existing normalized tables."""

PROJECTIONS = {
    "Refunds": "SELECT * FROM refund_details",
    "Products": """SELECT p.product_id,p.sku,p.product_name AS name,b.brand_name AS brand,
        c.category_name AS category,CAST(p.price AS SIGNED) AS price,
        CAST(COALESCE(p.online_price,p.price) AS SIGNED) AS online_price,
        p.eligible,p.status FROM products p
        LEFT JOIN brands b ON b.brand_id=p.brand_id
        JOIN product_categories c ON c.category_id=p.category_id""",
    "Product_Categories": """SELECT category_id,category_name AS name,
        COALESCE(description,'') AS description,icon,status FROM product_categories""",
    "Stock": """SELECT i.inventory_id AS stock_id,i.sales_channel_id,p.sku,i.quantity
        FROM product_inventory i JOIN products p ON p.product_id=i.product_id""",
    "Order_Units": """SELECT i.transaction_item_id AS unit_id,i.transaction_id,i.unit_ref,
        p.sku,i.unit_state,CAST(i.unit_price AS SIGNED) AS paid,CAST(i.eligible AS SIGNED) AS eligible,
        i.delivered_at FROM item_amounts i
        JOIN product_variants v ON v.variant_id=i.variant_id
        JOIN products p ON p.product_id=v.product_id WHERE i.unit_ref IS NOT NULL""",
}


def brand_id(cursor, name):
    cursor.execute("SELECT brand_id FROM brands WHERE brand_name=%s", (name,))
    row = cursor.fetchone()
    if row:
        return row["brand_id"]
    cursor.execute("INSERT INTO brands(brand_name) VALUES(%s)", (name,))
    return cursor.lastrowid


def category_id(cursor, name):
    cursor.execute(
        "SELECT category_id FROM product_categories WHERE category_name=%s", (name,)
    )
    row = cursor.fetchone()
    if not row:
        raise ValueError("Unknown category")
    return row["category_id"]


def product_id(cursor, sku):
    cursor.execute("SELECT product_id FROM products WHERE sku=%s", (sku,))
    row = cursor.fetchone()
    if not row:
        raise ValueError("Unknown product SKU")
    return row["product_id"]


def write(cursor, table, values, key=None):
    v = dict(values)
    physical = table.lower()
    pk = {
        "Products": "product_id",
        "Product_Categories": "category_id",
        "Stock": "inventory_id",
    }[table]
    if table == "Products":
        physical = "products"
        if "name" in v:
            v["product_name"] = v.pop("name")
        if "brand" in v:
            v["brand_id"] = brand_id(cursor, v.pop("brand"))
        if "category" in v:
            v["category_id"] = category_id(cursor, v.pop("category"))
    elif table == "Product_Categories":
        physical = "product_categories"
        if "name" in v:
            v["category_name"] = v.pop("name")
    elif table == "Stock":
        physical = "product_inventory"
        if "sku" in v:
            v["product_id"] = product_id(cursor, v.pop("sku"))
    if key is None:
        cols = ",".join(f"`{k}`" for k in v)
        cursor.execute(
            f'INSERT INTO `{physical}` ({cols}) VALUES ({",".join(["%s"] * len(v))})',
            tuple(v.values()),
        )
        return cursor.lastrowid
    sets = ",".join(f"`{k}`=%s" for k in v)
    cursor.execute(
        f"UPDATE `{physical}` SET {sets} WHERE `{pk}`=%s", (*v.values(), key)
    )
    changed = cursor.rowcount
    if table == "Products":
        cursor.execute(
            """UPDATE product_variants v JOIN products p USING(product_id)
            SET v.status=p.status,v.price=p.price WHERE v.product_id=%s AND v.is_default=1""",
            (key,),
        )
    return changed


def set_stock(cursor, channel, sku, quantity):
    pid = product_id(cursor, sku)
    cursor.execute(
        "SELECT inventory_id FROM product_inventory WHERE product_id=%s AND sales_channel_id=%s FOR UPDATE",
        (pid, channel),
    )
    row = cursor.fetchone()
    if row:
        cursor.execute(
            "UPDATE product_inventory SET quantity=%s WHERE inventory_id=%s",
            (quantity, row["inventory_id"]),
        )
    else:
        cursor.execute(
            "INSERT INTO product_inventory(product_id,sales_channel_id,quantity) VALUES(%s,%s,%s)",
            (pid, channel, quantity),
        )


def default_variant(cursor, pid):
    cursor.execute(
        "SELECT product_id FROM products WHERE product_id=%s FOR UPDATE", (pid,)
    )
    if not cursor.fetchone():
        raise ValueError("Product not found.")
    cursor.execute(
        "SELECT variant_id FROM product_variants WHERE product_id=%s AND is_default=1",
        (pid,),
    )
    existing = cursor.fetchone()
    if existing:
        return existing["variant_id"]
    cursor.execute(
        """INSERT INTO product_variants(product_id,sku,variant_name,price,status,is_default)
        SELECT product_id,CONCAT('DEFAULT-',product_id),'Default',price,status,1
        FROM products WHERE product_id=%s""",
        (pid,),
    )
    return cursor.lastrowid


def save_unit(cursor, transaction_id, unit, delivered):
    pid = product_id(cursor, unit["sku"])
    cursor.execute(
        "SELECT transaction_item_id FROM transaction_items WHERE unit_ref=%s",
        (unit["id"],),
    )
    row = cursor.fetchone()
    values = (unit["state"], delivered)
    if row:
        cursor.execute(
            """UPDATE transaction_items SET unit_state=%s,
            delivered_at=%s WHERE transaction_item_id=%s""",
            (*values, row["transaction_item_id"]),
        )
        return row["transaction_item_id"]
    cursor.execute(
        """INSERT INTO transaction_items(transaction_id,variant_id,quantity,unit_ref,unit_state,delivered_at)
                    VALUES(%s,%s,1,%s,%s,%s)""",
        (transaction_id, default_variant(cursor, pid), unit["id"], *values),
    )
    return cursor.lastrowid
