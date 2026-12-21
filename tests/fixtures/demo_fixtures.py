"""Illustrative input records shared by the Flask pages and demo builder.

Keep these templates separate from the mutable state of an individual login.
"""

from .demo_data import EXTRAS, build
from loyalty import ROLES

BUSINESS_DATA = {
    "business_name": "Business name",
    "business_id": "BUS-001",
    "business_type": "Electronics Retail",
    "country": "Serbia",
    "currency": "RSD",
    "branch_name": "Main Branch",
    "branch_city": "Belgrade",
    "branch_address": "Branch address",
}

DEMO_STORE_LOCATIONS = [
    {
        "key": "primary",
        "name": BUSINESS_DATA["branch_name"],
        "city": BUSINESS_DATA["branch_city"],
        "country": BUSINESS_DATA["country"],
        "address": BUSINESS_DATA["branch_address"],
        "role": "Primary branch",
        "schematic_x": 52,
        "schematic_y": 48,
    },
    dict(
        key="west",
        name="West Branch",
        city="Belgrade",
        country="Serbia",
        address="Demo location",
        role="Demo branch",
        schematic_x=24,
        schematic_y=66,
    ),
]

DEMO_DEVICES = []
DEMO_DEVICE_CODES = []
DEMO_PRINTER_PROFILES = []
DEMO_KIOSKS = []
DEMO_POS_INTEGRATIONS = []
DEMO_ECOMMERCE_INTEGRATIONS = []
DEMO_API_CONNECTIONS = []


# Staff and scheduling
DEMO_STAFF_MEMBERS = [
    dict(
        id="TEAM-006",
        name="Sky Miller",
        email="sky.miller@example.test",
        role="Cashier",
        store_name="West Branch",
        status="Active",
    ),
    {
        "id": "TEAM-001",
        "name": "Alex Morgan",
        "email": "alex.morgan@example.test",
        "role": "Store Manager",
        "store_name": BUSINESS_DATA["branch_name"],
        "status": "Active",
    },
    {
        "id": "TEAM-002",
        "name": "Jordan Lee",
        "email": "jordan.lee@example.test",
        "role": "Cashier",
        "store_name": BUSINESS_DATA["branch_name"],
        "status": "Active",
    },
    {
        "id": "TEAM-003",
        "name": "Casey Morgan",
        "email": "casey.morgan@example.test",
        "role": "Inventory Associate",
        "store_name": BUSINESS_DATA["branch_name"],
        "status": "Invited",
    },
    {
        "id": "TEAM-005",
        "name": "Morgan Taylor",
        "email": "morgan.taylor@example.test",
        "role": "Cashier",
        "store_name": BUSINESS_DATA["branch_name"],
        "status": "Active",
    },
    {
        "id": "TEAM-004",
        "name": "Riley Brooks",
        "email": "riley.brooks@example.test",
        "role": "Cashier",
        "store_name": "",
        "status": "Inactive",
    },
]

DEMO_STAFF_ROLES = [
    dict(
        name=name,
        description=desc,
        assigned_count=sum(person["role"] == name for person in DEMO_STAFF_MEMBERS),
    )
    for name, desc in ROLES.items()
]
DEMO_STAFF_PERMISSION_MATRIX = DEMO_STAFF_ROLES
for person in DEMO_STAFF_MEMBERS:
    person["store_id"] = next(
        (
            store["key"]
            for store in DEMO_STORE_LOCATIONS
            if store["name"] == person["store_name"]
        ),
        "",
    )

DEMO_STAFF_SCHEDULE = [
    {
        "id": "SHIFT-001",
        "member_id": "TEAM-001",
        "weekday": 0,
        "start_time": "09:00",
        "end_time": "17:00",
    },
    {
        "id": "SHIFT-002",
        "member_id": "TEAM-002",
        "weekday": 1,
        "start_time": "10:00",
        "end_time": "18:00",
    },
    {
        "id": "SHIFT-003",
        "member_id": "TEAM-001",
        "weekday": 2,
        "start_time": "09:00",
        "end_time": "17:00",
    },
    {
        "id": "SHIFT-004",
        "member_id": "TEAM-002",
        "weekday": 3,
        "start_time": "10:00",
        "end_time": "18:00",
    },
    {
        "id": "SHIFT-005",
        "member_id": "TEAM-001",
        "weekday": 4,
        "start_time": "10:00",
        "end_time": "18:00",
    },
    {
        "id": "SHIFT-006",
        "member_id": "TEAM-002",
        "weekday": 5,
        "start_time": "09:00",
        "end_time": "15:00",
    },
]

DEMO_STAFF_AVAILABILITY = [
    {
        "member_id": "TEAM-001",
        "days": [
            {"status": "available", "start_time": "09:00", "end_time": "18:00"},
            {"status": "available", "start_time": "09:00", "end_time": "18:00"},
            {"status": "available", "start_time": "09:00", "end_time": "18:00"},
            {"status": "available", "start_time": "09:00", "end_time": "18:00"},
            {"status": "available", "start_time": "09:00", "end_time": "18:00"},
            {"status": "unavailable"},
            {"status": "unavailable"},
        ],
    },
    {
        "member_id": "TEAM-002",
        "days": [
            {"status": "unavailable"},
            {"status": "available", "start_time": "10:00", "end_time": "18:00"},
            {"status": "available", "start_time": "10:00", "end_time": "18:00"},
            {"status": "available", "start_time": "10:00", "end_time": "18:00"},
            {"status": "available", "start_time": "10:00", "end_time": "18:00"},
            {"status": "available", "start_time": "09:00", "end_time": "16:00"},
            {"status": "unavailable"},
        ],
    },
    {"member_id": "TEAM-003", "days": [{"status": "not-set"} for _ in range(7)]},
    {"member_id": "TEAM-004", "days": [{"status": "not-set"} for _ in range(7)]},
]

DEMO_STAFF_TIME_OFF = [
    {
        "id": "TIMEOFF-001",
        "member_id": "TEAM-002",
        "type": "Personal leave",
        "start_date": "2026-12-21",
        "end_date": "2026-12-22",
        "status": "Pending",
        "submitted_date": "2026-12-10",
    },
    {
        "id": "TIMEOFF-002",
        "member_id": "TEAM-001",
        "type": "Annual leave",
        "start_date": "2027-01-11",
        "end_date": "2027-01-12",
        "status": "Approved",
        "submitted_date": "2026-12-02",
    },
]

DEMO_STAFF_TIMECARDS = [
    {
        "id": "TC-001",
        "member_id": "TEAM-001",
        "date": "2026-12-11",
        "clock_in": "09:02",
        "clock_out": "17:04",
        "recorded_duration": "8h 02m",
        "status": "Closed",
    },
    {
        "id": "TC-002",
        "member_id": "TEAM-002",
        "date": "2026-12-12",
        "clock_in": "09:57",
        "clock_out": "15:03",
        "recorded_duration": "5h 06m",
        "status": "Closed",
    },
    {
        "id": "TC-003",
        "member_id": "TEAM-001",
        "date": "2026-12-10",
        "clock_in": "09:07",
        "clock_out": "17:02",
        "recorded_duration": "7h 55m",
        "status": "Closed",
    },
]

DEMO_STAFF_ACTIVITY = [
    {
        "id": "ACT-001",
        "member_id": "TEAM-002",
        "occurred_at": "2026-12-13T10:04:00",
        "event": "Viewed weekly schedule",
        "reference": "Schedule",
        "area": "Scheduling",
    },
    {
        "id": "ACT-002",
        "member_id": "TEAM-001",
        "occurred_at": "2026-12-12T16:42:00",
        "event": "Viewed weekly schedule",
        "reference": "Schedule",
        "area": "Scheduling",
    },
    {
        "id": "ACT-003",
        "member_id": "TEAM-002",
        "occurred_at": "2026-12-12T15:03:00",
        "event": "Closed timecard",
        "reference": "TC-002",
        "area": "Timecards",
    },
    {
        "id": "ACT-004",
        "member_id": "TEAM-001",
        "occurred_at": "2026-12-11T17:04:00",
        "event": "Closed timecard",
        "reference": "TC-001",
        "area": "Timecards",
    },
    {
        "id": "ACT-005",
        "member_id": "TEAM-001",
        "occurred_at": "2026-12-10T17:02:00",
        "event": "Closed timecard",
        "reference": "TC-003",
        "area": "Timecards",
    },
]


DEMO_PRODUCTS = [
    {
        "id": 1,
        "name": "iPhone 16 Pro",
        "sku": "APP-IP16P-256",
        "brand": "Apple",
        "category": "Smartphones",
        "price": 145000,
        "stock": 12,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 2,
        "name": "Galaxy S25 Ultra",
        "sku": "SAM-S25U-256",
        "brand": "Samsung",
        "category": "Smartphones",
        "price": 159000,
        "stock": 6,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 3,
        "name": "MacBook Air M4",
        "sku": "APP-MBA-M4",
        "brand": "Apple",
        "category": "Laptops & Computers",
        "price": 145000,
        "stock": 5,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 4,
        "name": "Sony WH-1000XM5",
        "sku": "SON-WH1000XM5",
        "brand": "Sony",
        "category": "Audio & Headphones",
        "price": 42000,
        "stock": 0,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 5,
        "name": "ASUS ROG Strix G16",
        "sku": "ASU-ROG-G16",
        "brand": "ASUS",
        "category": "Laptops & Computers",
        "price": 189000,
        "stock": 3,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 6,
        "name": "Samsung 55 OLED S90D",
        "sku": "SAM-TV-S90D",
        "brand": "Samsung",
        "category": "TVs & Monitors",
        "price": 135000,
        "stock": 7,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 7,
        "name": "Apple Watch Series 10",
        "sku": "APP-AW-S10",
        "brand": "Apple",
        "category": "Smartwatches",
        "price": 52000,
        "stock": 0,
        "status": "Inactive",
        "unit_id": "UNIT-001",
    },
    {
        "id": 8,
        "name": "Logitech MX Master 3S",
        "sku": "LOG-MX-M3S",
        "brand": "Logitech",
        "category": "Accessories",
        "price": 14500,
        "stock": 18,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 9,
        "name": "PlayStation 5 Slim",
        "sku": "SON-PS5-SLIM",
        "brand": "Sony",
        "category": "Gaming",
        "price": 65000,
        "stock": 4,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
    {
        "id": 10,
        "name": "iPad Air M3",
        "sku": "APP-IPAD-AIR-M3",
        "brand": "Apple",
        "category": "Tablets",
        "price": 89000,
        "stock": 9,
        "status": "Active",
        "unit_id": "UNIT-001",
    },
]


for index, (sku, name, price, stock, category) in enumerate(EXTRAS, 11):
    DEMO_PRODUCTS.append(
        dict(
            id=index,
            name=name,
            price=price,
            stock=stock,
            category=category,
            sku=sku,
            brand="Demo",
            status="Active",
            unit_id="UNIT-001",
        )
    )

# Demo categories

DEMO_CATEGORIES = [
    {
        "id": "CAT-001",
        "name": "Smartphones",
        "description": "Mobile phones and smartphones.",
        "icon": "📱",
        "status": "Active",
    },
    {
        "id": "CAT-002",
        "name": "Laptops & Computers",
        "description": "Laptops, desktop computers and accessories.",
        "icon": "💻",
        "status": "Active",
    },
    {
        "id": "CAT-003",
        "name": "Audio & Headphones",
        "description": "Headphones, speakers and audio equipment.",
        "icon": "🎧",
        "status": "Active",
    },
    {
        "id": "CAT-004",
        "name": "TVs & Monitors",
        "description": "Televisions, monitors and display equipment.",
        "icon": "📺",
        "status": "Active",
    },
    {
        "id": "CAT-005",
        "name": "Smartwatches",
        "description": "Smartwatches and wearable technology.",
        "icon": "⌚",
        "status": "Active",
    },
    {
        "id": "CAT-006",
        "name": "Accessories",
        "description": "Computer and electronic accessories.",
        "icon": "🖱️",
        "status": "Active",
    },
    {
        "id": "CAT-007",
        "name": "Gaming",
        "description": "Gaming consoles and gaming equipment.",
        "icon": "🎮",
        "status": "Active",
    },
    {
        "id": "CAT-008",
        "name": "Tablets",
        "description": "Tablets and tablet accessories.",
        "icon": "📲",
        "status": "Active",
    },
]


# Demo brands

DEMO_BRANDS = [
    {
        "id": "BR-001",
        "name": "Apple",
        "description": "Consumer electronics, computers and mobile devices.",
        "country": "United States",
        "status": "Active",
    },
    {
        "id": "BR-002",
        "name": "Samsung",
        "description": "Smartphones, televisions and consumer electronics.",
        "country": "South Korea",
        "status": "Active",
    },
    {
        "id": "BR-003",
        "name": "Sony",
        "description": "Audio equipment, gaming and entertainment technology.",
        "country": "Japan",
        "status": "Active",
    },
    {
        "id": "BR-004",
        "name": "ASUS",
        "description": "Computers, laptops and gaming hardware.",
        "country": "Taiwan",
        "status": "Active",
    },
    {
        "id": "BR-005",
        "name": "Logitech",
        "description": "Computer peripherals and accessories.",
        "country": "Switzerland",
        "status": "Active",
    },
    {
        "id": "BR-006",
        "name": "Xiaomi",
        "description": "Smart devices and consumer electronics.",
        "country": "China",
        "status": "Inactive",
    },
]


# Demo product variants

DEMO_VARIANTS = [
    {
        "id": "VAR-001",
        "product_id": 1,
        "product_name": "iPhone 16 Pro",
        "sku": "APP-IP16P-256-NAT",
        "variant_name": "Natural Titanium / 256 GB",
        "attributes": {"Color": "Natural Titanium", "Storage": "256 GB"},
        "price": 145000,
        "stock": 5,
        "status": "Active",
    },
    {
        "id": "VAR-002",
        "product_id": 1,
        "product_name": "iPhone 16 Pro",
        "sku": "APP-IP16P-512-NAT",
        "variant_name": "Natural Titanium / 512 GB",
        "attributes": {"Color": "Natural Titanium", "Storage": "512 GB"},
        "price": 165000,
        "stock": 3,
        "status": "Active",
    },
    {
        "id": "VAR-003",
        "product_id": 1,
        "product_name": "iPhone 16 Pro",
        "sku": "APP-IP16P-256-BLK",
        "variant_name": "Black Titanium / 256 GB",
        "attributes": {"Color": "Black Titanium", "Storage": "256 GB"},
        "price": 145000,
        "stock": 4,
        "status": "Active",
    },
    {
        "id": "VAR-004",
        "product_id": 1,
        "product_name": "iPhone 16 Pro",
        "sku": "APP-IP16P-1TB-DES",
        "variant_name": "Desert Titanium / 1 TB",
        "attributes": {"Color": "Desert Titanium", "Storage": "1 TB"},
        "price": 195000,
        "stock": 0,
        "status": "Active",
    },
    {
        "id": "VAR-005",
        "product_id": 2,
        "product_name": "Galaxy S25 Ultra",
        "sku": "SAM-S25U-256-TIT",
        "variant_name": "Titanium Gray / 256 GB",
        "attributes": {"Color": "Titanium Gray", "Storage": "256 GB"},
        "price": 159000,
        "stock": 4,
        "status": "Active",
    },
    {
        "id": "VAR-006",
        "product_id": 2,
        "product_name": "Galaxy S25 Ultra",
        "sku": "SAM-S25U-512-BLK",
        "variant_name": "Titanium Black / 512 GB",
        "attributes": {"Color": "Titanium Black", "Storage": "512 GB"},
        "price": 175000,
        "stock": 2,
        "status": "Active",
    },
    {
        "id": "VAR-007",
        "product_id": 3,
        "product_name": "MacBook Air M4",
        "sku": "APP-MBA-M4-16-256",
        "variant_name": "Sky Blue / 16 GB / 256 GB",
        "attributes": {"Color": "Sky Blue", "RAM": "16 GB", "Storage": "256 GB"},
        "price": 145000,
        "stock": 3,
        "status": "Active",
    },
    {
        "id": "VAR-008",
        "product_id": 3,
        "product_name": "MacBook Air M4",
        "sku": "APP-MBA-M4-16-512",
        "variant_name": "Midnight / 16 GB / 512 GB",
        "attributes": {"Color": "Midnight", "RAM": "16 GB", "Storage": "512 GB"},
        "price": 165000,
        "stock": 2,
        "status": "Active",
    },
    {
        "id": "VAR-009",
        "product_id": 5,
        "product_name": "ASUS ROG Strix G16",
        "sku": "ASU-ROG-G16-16-1TB",
        "variant_name": "Eclipse Gray / 16 GB / 1 TB",
        "attributes": {"Color": "Eclipse Gray", "RAM": "16 GB", "Storage": "1 TB"},
        "price": 189000,
        "stock": 3,
        "status": "Active",
    },
    {
        "id": "VAR-010",
        "product_id": 10,
        "product_name": "iPad Air M3",
        "sku": "APP-IPAD-AIR-M3-128-BLU",
        "variant_name": "Blue / 128 GB",
        "attributes": {"Color": "Blue", "Storage": "128 GB"},
        "price": 89000,
        "stock": 5,
        "status": "Active",
    },
    {
        "id": "VAR-011",
        "product_id": 10,
        "product_name": "iPad Air M3",
        "sku": "APP-IPAD-AIR-M3-256-PUR",
        "variant_name": "Purple / 256 GB",
        "attributes": {"Color": "Purple", "Storage": "256 GB"},
        "price": 105000,
        "stock": 4,
        "status": "Active",
    },
]


# Demo inventory settings

DEMO_INVENTORY_SETTINGS = {"low_stock_threshold": 3}


# Demo price lists

DEMO_PRICE_LISTS = [
    {
        "id": "PL-001",
        "name": "Standard Retail",
        "scope": "All sales",
        "status": "Active",
        "is_default": True,
        "overrides": {},
    },
    {
        "id": "PL-002",
        "name": "Online Store",
        "scope": "E-commerce",
        "status": "Active",
        "is_default": False,
        "overrides": {
            "APP-IP16P-256-NAT": 143000,
            "SAM-S25U-256-TIT": 157000,
            "APP-MBA-M4-16-512": 163000,
        },
    },
]


# Demo discounts

DEMO_DISCOUNTS = [
    {
        "id": "DISC-001",
        "name": "Smartphone Week",
        "type": "Percentage",
        "value": 10,
        "scope": "categories",
        "targets": ["CAT-001"],
        "channels": ["Retail Store", "Online Store"],
        "start_date": "2026-12-01",
        "end_date": "2026-12-31",
        "status": "Active",
    },
    {
        "id": "DISC-002",
        "name": "Accessories Offer",
        "type": "Fixed amount",
        "value": 2000,
        "scope": "categories",
        "targets": ["CAT-006"],
        "channels": ["Online Store"],
        "start_date": "2026-12-20",
        "end_date": "2027-01-10",
        "status": "Active",
    },
    {
        "id": "DISC-003",
        "name": "Laptop Promotion Draft",
        "type": "Percentage",
        "value": 5,
        "scope": "products",
        "targets": ["3", "5"],
        "channels": ["Retail Store"],
        "start_date": "",
        "end_date": "",
        "status": "Draft",
    },
]


# Demo payment transactions

DEMO_TRANSACTIONS = [
    {
        "id": "TXN-2026-0149",
        "reference": "ORD-2026-0149",
        "date": "2026-12-12T13:15:00+01:00",
        "member_id": "",
        "channel": "Retail Store",
        "payment_method": "Cash",
        "status": "Completed",
        "subtotal_rsd": 89000,
        "promotion_name": "",
        "promotion_discount_rsd": 0,
        "loyalty_points_used": 0,
        "loyalty_credit_rsd": 0,
        "amount_rsd": 89000,
        "refunded_rsd": 0,
        "items": [
            {
                "name": "iPad Air M3",
                "sku": "APP-IPAD-AIR-M3",
                "quantity": 1,
                "unit_price_rsd": 89000,
            }
        ],
    },
    {
        "id": "TXN-2026-0148",
        "reference": "ORD-2026-0148",
        "date": "2026-12-11T14:32:00+01:00",
        "member_id": "LM-018",
        "channel": "Retail Store",
        "payment_method": "Card",
        "status": "Completed",
        "subtotal_rsd": 145000,
        "promotion_name": "Smartphone Week",
        "promotion_discount_rsd": 14500,
        "loyalty_points_used": 0,
        "loyalty_credit_rsd": 0,
        "amount_rsd": 130500,
        "refunded_rsd": 0,
        "items": [
            {
                "name": "iPhone 16 Pro",
                "sku": "APP-IP16P-256",
                "quantity": 1,
                "unit_price_rsd": 145000,
            }
        ],
    },
    {
        "id": "TXN-2026-0147",
        "reference": "ORD-2026-0147",
        "date": "2026-12-11T12:06:00+01:00",
        "member_id": "LM-021",
        "channel": "Retail Store",
        "payment_method": "Card",
        "status": "Completed",
        "subtotal_rsd": 145000,
        "promotion_name": "",
        "promotion_discount_rsd": 0,
        "loyalty_points_used": 500,
        "loyalty_credit_rsd": 500,
        "amount_rsd": 144500,
        "refunded_rsd": 0,
        "items": [
            {
                "name": "MacBook Air M4",
                "sku": "APP-MBA-M4",
                "quantity": 1,
                "unit_price_rsd": 145000,
            }
        ],
    },
    {
        "id": "TXN-2026-0146",
        "reference": "ORD-2026-0146",
        "date": "2026-12-11T10:18:00+01:00",
        "member_id": "",
        "channel": "Online Store",
        "payment_method": "Card",
        "status": "Completed",
        "subtotal_rsd": 157000,
        "promotion_name": "",
        "promotion_discount_rsd": 0,
        "loyalty_points_used": 0,
        "loyalty_credit_rsd": 0,
        "amount_rsd": 157000,
        "refunded_rsd": 0,
        "items": [
            {
                "name": "Galaxy S25 Ultra",
                "sku": "SAM-S25U-256-TIT",
                "quantity": 1,
                "unit_price_rsd": 157000,
            }
        ],
    },
    {
        "id": "TXN-2026-0145",
        "reference": "ORD-2026-0145",
        "date": "2026-12-10T16:41:00+01:00",
        "member_id": "",
        "channel": "Retail Store",
        "payment_method": "Cash",
        "status": "Refunded",
        "subtotal_rsd": 42000,
        "promotion_name": "",
        "promotion_discount_rsd": 0,
        "loyalty_points_used": 0,
        "loyalty_credit_rsd": 0,
        "amount_rsd": 42000,
        "refunded_rsd": 42000,
        "items": [
            {
                "name": "Sony WH-1000XM5",
                "sku": "SON-WH1000XM5",
                "quantity": 1,
                "unit_price_rsd": 42000,
            }
        ],
    },
    {
        "id": "TXN-2026-0144",
        "reference": "ORD-2026-0144",
        "date": "2026-12-10T11:25:00+01:00",
        "member_id": "",
        "channel": "Online Store",
        "payment_method": "Card",
        "status": "Pending",
        "subtotal_rsd": 189000,
        "promotion_name": "",
        "promotion_discount_rsd": 0,
        "loyalty_points_used": 0,
        "loyalty_credit_rsd": 0,
        "amount_rsd": 189000,
        "refunded_rsd": 0,
        "items": [
            {
                "name": "ASUS ROG Strix G16",
                "sku": "ASU-ROG-G16",
                "quantity": 1,
                "unit_price_rsd": 189000,
            }
        ],
    },
    {
        "id": "TXN-2026-0143",
        "reference": "ORD-2026-0143",
        "date": "2026-12-09T09:52:00+01:00",
        "member_id": "LM-018",
        "channel": "Retail Store",
        "payment_method": "Card",
        "status": "Voided",
        "subtotal_rsd": 145000,
        "promotion_name": "Smartphone Week",
        "promotion_discount_rsd": 14500,
        "loyalty_points_used": 0,
        "loyalty_credit_rsd": 0,
        "amount_rsd": 130500,
        "refunded_rsd": 0,
        "items": [
            {
                "name": "iPhone 16 Pro",
                "sku": "APP-IP16P-256",
                "quantity": 1,
                "unit_price_rsd": 145000,
            }
        ],
    },
]


DEMO_CHANNEL_LISTINGS = [
    {"id": "CL-001", "product_id": 1, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-002", "product_id": 1, "channel": "Online Store", "status": "Published"},
    {"id": "CL-003", "product_id": 2, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-004", "product_id": 2, "channel": "Online Store", "status": "Draft"},
    {"id": "CL-005", "product_id": 3, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-006", "product_id": 3, "channel": "Online Store", "status": "Published"},
    {"id": "CL-007", "product_id": 4, "channel": "Retail Store", "status": "Draft"},
    {"id": "CL-008", "product_id": 4, "channel": "Online Store", "status": "Hidden"},
    {"id": "CL-009", "product_id": 5, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-010", "product_id": 5, "channel": "Online Store", "status": "Draft"},
    {"id": "CL-011", "product_id": 6, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-012", "product_id": 6, "channel": "Online Store", "status": "Published"},
    {"id": "CL-013", "product_id": 8, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-014", "product_id": 8, "channel": "Online Store", "status": "Published"},
    {"id": "CL-015", "product_id": 9, "channel": "Retail Store", "status": "Published"},
    {"id": "CL-016", "product_id": 9, "channel": "Online Store", "status": "Draft"},
    {
        "id": "CL-017",
        "product_id": 10,
        "channel": "Retail Store",
        "status": "Published",
    },
    {
        "id": "CL-018",
        "product_id": 10,
        "channel": "Online Store",
        "status": "Published",
    },
]


# Demo image library

DEMO_IMAGE_LIBRARY = [
    {
        "id": "IMG-001",
        "product_id": 1,
        "label": "Front product view",
        "alt_text": "iPhone 16 Pro front view",
        "is_primary": True,
        "preview_category": "Smartphones",
    },
    {
        "id": "IMG-002",
        "product_id": 1,
        "label": "Rear product view",
        "alt_text": "iPhone 16 Pro rear view",
        "is_primary": False,
        "preview_category": "Smartphones",
    },
    {
        "id": "IMG-003",
        "product_id": 2,
        "label": "Primary product image",
        "alt_text": "Galaxy S25 Ultra front view",
        "is_primary": True,
        "preview_category": "Smartphones",
    },
    {
        "id": "IMG-004",
        "product_id": 3,
        "label": "Primary product image",
        "alt_text": "MacBook Air M4 open on a desk",
        "is_primary": True,
        "preview_category": "Laptops & Computers",
    },
    {
        "id": "IMG-005",
        "product_id": 4,
        "label": "Primary product image",
        "alt_text": "",
        "is_primary": True,
        "preview_category": "Audio & Headphones",
    },
    {
        "id": "IMG-006",
        "product_id": 5,
        "label": "Primary product image",
        "alt_text": "ASUS ROG Strix G16 laptop front view",
        "is_primary": True,
        "preview_category": "Laptops & Computers",
    },
    {
        "id": "IMG-007",
        "product_id": 6,
        "label": "Primary product image",
        "alt_text": "Samsung 55 OLED television front view",
        "is_primary": True,
        "preview_category": "TVs & Monitors",
    },
    {
        "id": "IMG-008",
        "product_id": 8,
        "label": "Primary product image",
        "alt_text": "Logitech MX Master 3S wireless mouse",
        "is_primary": True,
        "preview_category": "Accessories",
    },
    {
        "id": "IMG-009",
        "product_id": 9,
        "label": "Primary product image",
        "alt_text": "PlayStation 5 Slim console",
        "is_primary": True,
        "preview_category": "Gaming",
    },
    {
        "id": "IMG-010",
        "product_id": 10,
        "label": "Primary product image",
        "alt_text": "iPad Air M3 tablet front view",
        "is_primary": True,
        "preview_category": "Tablets",
    },
    {
        "id": "IMG-011",
        "product_id": None,
        "label": "Unassigned product image",
        "alt_text": "Wireless mouse product image",
        "is_primary": False,
        "preview_category": "Accessories",
    },
]


# Demo units

DEMO_UNITS = [
    {
        "id": "UNIT-001",
        "name": "Piece",
        "symbol": "pcs",
        "type": "Count",
        "description": "Individual products and items.",
        "status": "Active",
    },
    {
        "id": "UNIT-002",
        "name": "Pair",
        "symbol": "pr",
        "type": "Count",
        "description": "Products sold as a set of two.",
        "status": "Active",
    },
    {
        "id": "UNIT-003",
        "name": "Pack",
        "symbol": "pack",
        "type": "Count",
        "description": "Products grouped and sold in packs.",
        "status": "Active",
    },
    {
        "id": "UNIT-004",
        "name": "Kilogram",
        "symbol": "kg",
        "type": "Weight",
        "description": "Unit for measuring product weight.",
        "status": "Active",
    },
    {
        "id": "UNIT-005",
        "name": "Liter",
        "symbol": "L",
        "type": "Volume",
        "description": "Unit for measuring liquid volume.",
        "status": "Active",
    },
    {
        "id": "UNIT-006",
        "name": "Meter",
        "symbol": "m",
        "type": "Length",
        "description": "Unit for measuring length.",
        "status": "Inactive",
    },
]


# Demo modifiers

DEMO_MODIFIERS = [
    {
        "id": "MOD-001",
        "name": "Extended Warranty",
        "code": "EXT-WARRANTY",
        "description": "Additional warranty coverage for selected products.",
        "selection_type": "Single",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 3, 5, 6, 10],
        "options": [
            {"name": "1 Year", "price": 5000},
            {"name": "2 Years", "price": 9000},
            {"name": "3 Years", "price": 12500},
        ],
    },
    {
        "id": "MOD-002",
        "name": "Device Setup",
        "code": "DEVICE-SETUP",
        "description": "Initial device setup and configuration service.",
        "selection_type": "Single",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 3, 5, 7, 10],
        "options": [
            {"name": "Basic Setup", "price": 1500},
            {"name": "Advanced Setup", "price": 3000},
        ],
    },
    {
        "id": "MOD-003",
        "name": "Data Transfer",
        "code": "DATA-TRANSFER",
        "description": "Transfer contacts, photos and files from an old device.",
        "selection_type": "Single",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 7, 10],
        "options": [
            {"name": "Standard Transfer", "price": 2000},
            {"name": "Full Data Transfer", "price": 4000},
        ],
    },
    {
        "id": "MOD-004",
        "name": "Gift Wrapping",
        "code": "GIFT-WRAPPING",
        "description": "Gift packaging service for eligible products.",
        "selection_type": "Single",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 4, 7, 8, 10],
        "options": [
            {"name": "Standard Gift Wrap", "price": 500},
            {"name": "Premium Gift Wrap", "price": 1000},
        ],
    },
    {
        "id": "MOD-005",
        "name": "Screen Protection",
        "code": "SCREEN-PROTECTION",
        "description": "Optional screen protector installation.",
        "selection_type": "Multiple",
        "required": False,
        "status": "Inactive",
        "product_ids": [1, 2, 7, 10],
        "options": [
            {"name": "Standard Film", "price": 1000},
            {"name": "Tempered Glass", "price": 1800},
            {"name": "Premium Glass", "price": 2800},
        ],
    },
]


# Demo custom attributes

DEMO_CUSTOM_ATTRIBUTES = [
    {
        "id": "ATTR-001",
        "name": "Processor",
        "code": "PROCESSOR",
        "description": "Processor model installed in the device.",
        "input_type": "Dropdown",
        "required": False,
        "status": "Active",
        "product_ids": [3, 5],
        "options": [
            "Apple M4",
            "Intel Core i5",
            "Intel Core i7",
            "Intel Core i9",
            "AMD Ryzen 7",
            "AMD Ryzen 9",
        ],
    },
    {
        "id": "ATTR-002",
        "name": "Operating System",
        "code": "OPERATING-SYSTEM",
        "description": "Operating system supported by the product.",
        "input_type": "Dropdown",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 3, 5, 7, 9, 10],
        "options": ["iOS", "Android", "macOS", "Windows 11", "PlayStation OS"],
    },
    {
        "id": "ATTR-003",
        "name": "Connectivity",
        "code": "CONNECTIVITY",
        "description": "Available wireless and wired connectivity options.",
        "input_type": "Multi-select",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "options": ["Wi-Fi", "Bluetooth", "5G", "NFC", "USB-C", "HDMI"],
    },
    {
        "id": "ATTR-004",
        "name": "Screen Type",
        "code": "SCREEN-TYPE",
        "description": "Display technology used by the product.",
        "input_type": "Dropdown",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 3, 5, 6, 7, 10],
        "options": ["OLED", "AMOLED", "IPS", "Liquid Retina", "Super Retina XDR"],
    },
    {
        "id": "ATTR-005",
        "name": "Weight",
        "code": "WEIGHT",
        "description": "Product weight in grams.",
        "input_type": "Number",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "options": [],
    },
    {
        "id": "ATTR-006",
        "name": "Water Resistant",
        "code": "WATER-RESISTANT",
        "description": "Indicates whether the product is water resistant.",
        "input_type": "Boolean",
        "required": False,
        "status": "Active",
        "product_ids": [1, 2, 7],
        "options": [],
    },
    {
        "id": "ATTR-007",
        "name": "Warranty Information",
        "code": "WARRANTY-INFO",
        "description": "Additional warranty information for the product.",
        "input_type": "Text",
        "required": False,
        "status": "Inactive",
        "product_ids": [1, 2, 3, 5],
        "options": [],
    },
]


def create_demo():
    """Build a fresh workspace with the online price overrides and both stores."""
    online_prices = next(
        price_list["overrides"]
        for price_list in DEMO_PRICE_LISTS
        if price_list["id"] == "PL-002"
    )
    return build(
        DEMO_PRODUCTS,
        DEMO_VARIANTS,
        online_prices,
        DEMO_TRANSACTIONS,
        DEMO_DISCOUNTS,
        DEMO_CATEGORIES,
        DEMO_STORE_LOCATIONS,
        DEMO_STAFF_MEMBERS,
    )
