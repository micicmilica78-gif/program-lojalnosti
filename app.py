
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'my_secret_key'


# ==========================================
# MODULES
# ==========================================

MODULES = {
    'items': {
        'name': 'Items',
        'categories': {
            'Product Catalog': [
                'Item Library', 'Categories', 'Brands',
                'Product Variants', 'Units'
            ],
            'Product Customization': ['Modifiers', 'Custom Attributes'],
            'Inventory Management': ['Inventory'],
            'Pricing & Channels': [
                'Price Lists', 'Discounts', 'Channel Listings', 'Image Library'
            ]
        }
    },
    'reports': {
        'name': 'Reports',
        'categories': {
            'Sales Analytics': [
                'Sales Summary', 'Sales Trends', 'Item Sales',
                'Category Sales', 'Discount Performance'
            ],
            'Loyalty Analytics': [
                'Loyalty Overview', 'Points Issued', 'Points Redeemed',
                'Outstanding Points', 'Reward Redemption'
            ],
            'Customer Analytics': [
                'Customer Acquisition', 'Customer Activity',
                'Customer Retention', 'Repeat Purchase Rate',
                'Membership Growth', 'Membership Distribution'
            ],
            'Financial Reports': ['Transactions', 'Refunds', 'Reconciliation'],
            'Operations & Custom Reports': [
                'Activity Log', 'Custom Reports', 'Reporting Timeframes'
            ]
        }
    },
    'payments': {
        'name': 'Payment and Invoices',
        'categories': {
            'Transactions': ['All Transactions', 'Transaction Details', 'Refunds', 'Voids'],
            'Orders': [
                'Overview', 'All Orders', 'Shipments',
                'Order Partners', 'Fulfillment Settings'
            ],
            'Payments & Invoices': ['Invoices', 'Payment Methods', 'Disputes']
        }
    },
    'staff': {
        'name': 'Staff',
        'categories': {
            'Team Management': ['Team Members', 'Roles & Permissions', 'Store Assignments'],
            'Scheduling': ['Schedule', 'Availability', 'Time Off'],
            'Time Tracking': ['Workday', 'Timecards', 'Staff Activity']
        }
    },
    'customers': {
        'name': 'Customers',
        'categories': {
            'Customer Directory': ['Customer Directory', 'Customer Profiles', 'Customer Groups'],
            'Memberships': ['Memberships', 'Membership Levels'],
            'Points & Rewards': ['Points & Rewards'],
            'Customer Activity': ['Customer Activity', 'Feedback', 'QR Codes']
        }
    },
    'settings': {
        'name': 'Settings',
        'categories': {
            'Account Settings': [
                'Personal Information', 'My Business', 'Notifications', 'Security'
            ],
            'Loyalty Program Settings': [
                'Points Rules', 'Redemption Rules', 'Membership Levels',
                'Points Expiration', 'Membership Registration'
            ],
            'Store Management': ['Store Locations', 'Store Information', 'Sales Channels'],
            'Device Management': ['Devices', 'Device Codes', 'Printer Profiles', 'Kiosk'],
            'Integrations': ['POS Integration', 'E-commerce Integration', 'API & Connections']
        }
    }
}


# ==========================================
# BUSINESS INFORMATION
# ==========================================

BUSINESS_DATA = {
    'business_name': 'Business name',
    'business_id': 'BUS-001',
    'business_type': 'Electronics Retail',
    'country': 'Serbia',
    'currency': 'RSD',
    'branch_name': 'Main Branch',
    'branch_city': 'Belgrade',
    'branch_address': 'Branch address'
}


# ==========================================
# DEMO PRODUCTS
# ==========================================

DEMO_PRODUCTS = [
    {'id': 1, 'name': 'iPhone 16 Pro', 'sku': 'APP-IP16P-256', 'brand': 'Apple',
     'category': 'Smartphones', 'price': 145000, 'stock': 12,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 2, 'name': 'Galaxy S25 Ultra', 'sku': 'SAM-S25U-256', 'brand': 'Samsung',
     'category': 'Smartphones', 'price': 159000, 'stock': 8,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 3, 'name': 'MacBook Air M4', 'sku': 'APP-MBA-M4', 'brand': 'Apple',
     'category': 'Laptops & Computers', 'price': 145000, 'stock': 5,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 4, 'name': 'Sony WH-1000XM5', 'sku': 'SON-WH1000XM5', 'brand': 'Sony',
     'category': 'Audio & Headphones', 'price': 42000, 'stock': 0,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 5, 'name': 'ASUS ROG Strix G16', 'sku': 'ASU-ROG-G16', 'brand': 'ASUS',
     'category': 'Laptops & Computers', 'price': 189000, 'stock': 3,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 6, 'name': 'Samsung 55 OLED S90D', 'sku': 'SAM-TV-S90D', 'brand': 'Samsung',
     'category': 'TVs & Monitors', 'price': 135000, 'stock': 7,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 7, 'name': 'Apple Watch Series 10', 'sku': 'APP-AW-S10', 'brand': 'Apple',
     'category': 'Smartwatches', 'price': 52000, 'stock': 0,
     'status': 'Inactive', 'unit_id': 'UNIT-001'},
    {'id': 8, 'name': 'Logitech MX Master 3S', 'sku': 'LOG-MX-M3S', 'brand': 'Logitech',
     'category': 'Accessories', 'price': 14500, 'stock': 18,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 9, 'name': 'PlayStation 5 Slim', 'sku': 'SON-PS5-SLIM', 'brand': 'Sony',
     'category': 'Gaming', 'price': 65000, 'stock': 4,
     'status': 'Active', 'unit_id': 'UNIT-001'},
    {'id': 10, 'name': 'iPad Air M3', 'sku': 'APP-IPAD-AIR-M3', 'brand': 'Apple',
     'category': 'Tablets', 'price': 89000, 'stock': 9,
     'status': 'Active', 'unit_id': 'UNIT-001'}
]


# ==========================================
# DEMO CATEGORIES
# ==========================================

DEMO_CATEGORIES = [
    {'id': 'CAT-001', 'name': 'Smartphones', 'description': 'Mobile phones and smartphones.', 'icon': '📱', 'status': 'Active'},
    {'id': 'CAT-002', 'name': 'Laptops & Computers', 'description': 'Laptops, desktop computers and accessories.', 'icon': '💻', 'status': 'Active'},
    {'id': 'CAT-003', 'name': 'Audio & Headphones', 'description': 'Headphones, speakers and audio equipment.', 'icon': '🎧', 'status': 'Active'},
    {'id': 'CAT-004', 'name': 'TVs & Monitors', 'description': 'Televisions, monitors and display equipment.', 'icon': '📺', 'status': 'Active'},
    {'id': 'CAT-005', 'name': 'Smartwatches', 'description': 'Smartwatches and wearable technology.', 'icon': '⌚', 'status': 'Active'},
    {'id': 'CAT-006', 'name': 'Accessories', 'description': 'Computer and electronic accessories.', 'icon': '🖱️', 'status': 'Active'},
    {'id': 'CAT-007', 'name': 'Gaming', 'description': 'Gaming consoles and gaming equipment.', 'icon': '🎮', 'status': 'Active'},
    {'id': 'CAT-008', 'name': 'Tablets', 'description': 'Tablets and tablet accessories.', 'icon': '📲', 'status': 'Active'}
]


# ==========================================
# DEMO BRANDS
# ==========================================

DEMO_BRANDS = [
    {'id': 'BR-001', 'name': 'Apple', 'description': 'Consumer electronics, computers and mobile devices.', 'country': 'United States', 'status': 'Active'},
    {'id': 'BR-002', 'name': 'Samsung', 'description': 'Smartphones, televisions and consumer electronics.', 'country': 'South Korea', 'status': 'Active'},
    {'id': 'BR-003', 'name': 'Sony', 'description': 'Audio equipment, gaming and entertainment technology.', 'country': 'Japan', 'status': 'Active'},
    {'id': 'BR-004', 'name': 'ASUS', 'description': 'Computers, laptops and gaming hardware.', 'country': 'Taiwan', 'status': 'Active'},
    {'id': 'BR-005', 'name': 'Logitech', 'description': 'Computer peripherals and accessories.', 'country': 'Switzerland', 'status': 'Active'},
    {'id': 'BR-006', 'name': 'Xiaomi', 'description': 'Smart devices and consumer electronics.', 'country': 'China', 'status': 'Inactive'}
]


# ==========================================
# DEMO PRODUCT VARIANTS
# ==========================================

DEMO_VARIANTS = [
    {
        'id': 'VAR-001', 'product_id': 1, 'product_name': 'iPhone 16 Pro',
        'sku': 'APP-IP16P-256-NAT', 'variant_name': 'Natural Titanium / 256 GB',
        'attributes': {'Color': 'Natural Titanium', 'Storage': '256 GB'},
        'price': 145000, 'stock': 5, 'status': 'Active'
    },
    {
        'id': 'VAR-002', 'product_id': 1, 'product_name': 'iPhone 16 Pro',
        'sku': 'APP-IP16P-512-NAT', 'variant_name': 'Natural Titanium / 512 GB',
        'attributes': {'Color': 'Natural Titanium', 'Storage': '512 GB'},
        'price': 165000, 'stock': 3, 'status': 'Active'
    },
    {
        'id': 'VAR-003', 'product_id': 1, 'product_name': 'iPhone 16 Pro',
        'sku': 'APP-IP16P-256-BLK', 'variant_name': 'Black Titanium / 256 GB',
        'attributes': {'Color': 'Black Titanium', 'Storage': '256 GB'},
        'price': 145000, 'stock': 4, 'status': 'Active'
    },
    {
        'id': 'VAR-004', 'product_id': 1, 'product_name': 'iPhone 16 Pro',
        'sku': 'APP-IP16P-1TB-DES', 'variant_name': 'Desert Titanium / 1 TB',
        'attributes': {'Color': 'Desert Titanium', 'Storage': '1 TB'},
        'price': 195000, 'stock': 0, 'status': 'Active'
    },
    {
        'id': 'VAR-005', 'product_id': 2, 'product_name': 'Galaxy S25 Ultra',
        'sku': 'SAM-S25U-256-TIT', 'variant_name': 'Titanium Gray / 256 GB',
        'attributes': {'Color': 'Titanium Gray', 'Storage': '256 GB'},
        'price': 159000, 'stock': 4, 'status': 'Active'
    },
    {
        'id': 'VAR-006', 'product_id': 2, 'product_name': 'Galaxy S25 Ultra',
        'sku': 'SAM-S25U-512-BLK', 'variant_name': 'Titanium Black / 512 GB',
        'attributes': {'Color': 'Titanium Black', 'Storage': '512 GB'},
        'price': 175000, 'stock': 2, 'status': 'Active'
    },
    {
        'id': 'VAR-007', 'product_id': 3, 'product_name': 'MacBook Air M4',
        'sku': 'APP-MBA-M4-16-256', 'variant_name': 'Sky Blue / 16 GB / 256 GB',
        'attributes': {'Color': 'Sky Blue', 'RAM': '16 GB', 'Storage': '256 GB'},
        'price': 145000, 'stock': 3, 'status': 'Active'
    },
    {
        'id': 'VAR-008', 'product_id': 3, 'product_name': 'MacBook Air M4',
        'sku': 'APP-MBA-M4-16-512', 'variant_name': 'Midnight / 16 GB / 512 GB',
        'attributes': {'Color': 'Midnight', 'RAM': '16 GB', 'Storage': '512 GB'},
        'price': 165000, 'stock': 2, 'status': 'Active'
    },
    {
        'id': 'VAR-009', 'product_id': 5, 'product_name': 'ASUS ROG Strix G16',
        'sku': 'ASU-ROG-G16-16-1TB', 'variant_name': 'Eclipse Gray / 16 GB / 1 TB',
        'attributes': {'Color': 'Eclipse Gray', 'RAM': '16 GB', 'Storage': '1 TB'},
        'price': 189000, 'stock': 3, 'status': 'Active'
    },
    {
        'id': 'VAR-010', 'product_id': 10, 'product_name': 'iPad Air M3',
        'sku': 'APP-IPAD-AIR-M3-128-BLU', 'variant_name': 'Blue / 128 GB',
        'attributes': {'Color': 'Blue', 'Storage': '128 GB'},
        'price': 89000, 'stock': 5, 'status': 'Active'
    },
    {
        'id': 'VAR-011', 'product_id': 10, 'product_name': 'iPad Air M3',
        'sku': 'APP-IPAD-AIR-M3-256-PUR', 'variant_name': 'Purple / 256 GB',
        'attributes': {'Color': 'Purple', 'Storage': '256 GB'},
        'price': 105000, 'stock': 4, 'status': 'Active'
    }
]


# ==========================================
# DEMO UNITS
# ==========================================

DEMO_UNITS = [
    {'id': 'UNIT-001', 'name': 'Piece', 'symbol': 'pcs', 'type': 'Count',
     'description': 'Individual products and items.', 'status': 'Active'},
    {'id': 'UNIT-002', 'name': 'Pair', 'symbol': 'pr', 'type': 'Count',
     'description': 'Products sold as a set of two.', 'status': 'Active'},
    {'id': 'UNIT-003', 'name': 'Pack', 'symbol': 'pack', 'type': 'Count',
     'description': 'Products grouped and sold in packs.', 'status': 'Active'},
    {'id': 'UNIT-004', 'name': 'Kilogram', 'symbol': 'kg', 'type': 'Weight',
     'description': 'Unit for measuring product weight.', 'status': 'Active'},
    {'id': 'UNIT-005', 'name': 'Liter', 'symbol': 'L', 'type': 'Volume',
     'description': 'Unit for measuring liquid volume.', 'status': 'Active'},
    {'id': 'UNIT-006', 'name': 'Meter', 'symbol': 'm', 'type': 'Length',
     'description': 'Unit for measuring length.', 'status': 'Inactive'}
]


# ==========================================
# DEMO MODIFIERS
# ==========================================

DEMO_MODIFIERS = [
    {
        'id': 'MOD-001',
        'name': 'Extended Warranty',
        'code': 'EXT-WARRANTY',
        'description': 'Additional warranty coverage for selected products.',
        'selection_type': 'Single',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 3, 5, 6, 10],
        'options': [
            {'name': '1 Year', 'price': 5000},
            {'name': '2 Years', 'price': 9000},
            {'name': '3 Years', 'price': 12500}
        ]
    },
    {
        'id': 'MOD-002',
        'name': 'Device Setup',
        'code': 'DEVICE-SETUP',
        'description': 'Initial device setup and configuration service.',
        'selection_type': 'Single',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 3, 5, 7, 10],
        'options': [
            {'name': 'Basic Setup', 'price': 1500},
            {'name': 'Advanced Setup', 'price': 3000}
        ]
    },
    {
        'id': 'MOD-003',
        'name': 'Data Transfer',
        'code': 'DATA-TRANSFER',
        'description': 'Transfer contacts, photos and files from an old device.',
        'selection_type': 'Single',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 7, 10],
        'options': [
            {'name': 'Standard Transfer', 'price': 2000},
            {'name': 'Full Data Transfer', 'price': 4000}
        ]
    },
    {
        'id': 'MOD-004',
        'name': 'Gift Wrapping',
        'code': 'GIFT-WRAPPING',
        'description': 'Gift packaging service for eligible products.',
        'selection_type': 'Single',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 4, 7, 8, 10],
        'options': [
            {'name': 'Standard Gift Wrap', 'price': 500},
            {'name': 'Premium Gift Wrap', 'price': 1000}
        ]
    },
    {
        'id': 'MOD-005',
        'name': 'Screen Protection',
        'code': 'SCREEN-PROTECTION',
        'description': 'Optional screen protector installation.',
        'selection_type': 'Multiple',
        'required': False,
        'status': 'Inactive',
        'product_ids': [1, 2, 7, 10],
        'options': [
            {'name': 'Standard Film', 'price': 1000},
            {'name': 'Tempered Glass', 'price': 1800},
            {'name': 'Premium Glass', 'price': 2800}
        ]
    }
]


# ==========================================
# DEMO CUSTOM ATTRIBUTES
# ==========================================

DEMO_CUSTOM_ATTRIBUTES = [
    {
        'id': 'ATTR-001',
        'name': 'Processor',
        'code': 'PROCESSOR',
        'description': 'Processor model installed in the device.',
        'input_type': 'Dropdown',
        'required': False,
        'status': 'Active',
        'product_ids': [3, 5],
        'options': [
            'Apple M4',
            'Intel Core i5',
            'Intel Core i7',
            'Intel Core i9',
            'AMD Ryzen 7',
            'AMD Ryzen 9'
        ]
    },
    {
        'id': 'ATTR-002',
        'name': 'Operating System',
        'code': 'OPERATING-SYSTEM',
        'description': 'Operating system supported by the product.',
        'input_type': 'Dropdown',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 3, 5, 7, 9, 10],
        'options': [
            'iOS',
            'Android',
            'macOS',
            'Windows 11',
            'PlayStation OS'
        ]
    },
    {
        'id': 'ATTR-003',
        'name': 'Connectivity',
        'code': 'CONNECTIVITY',
        'description': 'Available wireless and wired connectivity options.',
        'input_type': 'Multi-select',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        'options': [
            'Wi-Fi',
            'Bluetooth',
            '5G',
            'NFC',
            'USB-C',
            'HDMI'
        ]
    },
    {
        'id': 'ATTR-004',
        'name': 'Screen Type',
        'code': 'SCREEN-TYPE',
        'description': 'Display technology used by the product.',
        'input_type': 'Dropdown',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 3, 5, 6, 7, 10],
        'options': [
            'OLED',
            'AMOLED',
            'IPS',
            'Liquid Retina',
            'Super Retina XDR'
        ]
    },
    {
        'id': 'ATTR-005',
        'name': 'Weight',
        'code': 'WEIGHT',
        'description': 'Product weight in grams.',
        'input_type': 'Number',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        'options': []
    },
    {
        'id': 'ATTR-006',
        'name': 'Water Resistant',
        'code': 'WATER-RESISTANT',
        'description': 'Indicates whether the product is water resistant.',
        'input_type': 'Boolean',
        'required': False,
        'status': 'Active',
        'product_ids': [1, 2, 7],
        'options': []
    },
    {
        'id': 'ATTR-007',
        'name': 'Warranty Information',
        'code': 'WARRANTY-INFO',
        'description': 'Additional warranty information for the product.',
        'input_type': 'Text',
        'required': False,
        'status': 'Inactive',
        'product_ids': [1, 2, 3, 5],
        'options': []
    }
]


# ==========================================
# LOGIN
# ==========================================

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        session['username'] = username
        return redirect(url_for('welcome_page'))

    return render_template('login.html')


# ==========================================
# FORGOT PASSWORD
# ==========================================

@app.route('/forgot-password')
def forgot_password():
    return render_template('forgot_password.html')


# ==========================================
# WELCOME PAGE
# ==========================================

@app.route('/welcome-page')
def welcome_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'welcome_page.html',
        username=session['username']
    )


# ==========================================
# MODULE PAGE
# ==========================================

@app.route('/module/<module>')
def module_page(module):
    if 'username' not in session:
        return redirect(url_for('login'))

    if module not in MODULES:
        return redirect(url_for('welcome_page'))

    if module == 'items':
        return redirect(url_for('item_library'))

    module_data = MODULES[module]

    return render_template(
        'modules/module_page.html',
        username=session['username'],
        module=module,
        module_name=module_data['name'],
        categories=module_data['categories'],
        **BUSINESS_DATA
    )


# ==========================================
# ITEM LIBRARY
# ==========================================

@app.route('/module/items/item-library')
def item_library():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/item_library.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        active_item='Item Library',
        products=DEMO_PRODUCTS,
        **BUSINESS_DATA
    )


# ==========================================
# CATEGORIES
# ==========================================

@app.route('/module/items/categories')
def categories_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/categories.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        product_categories=DEMO_CATEGORIES,
        active_item='Categories',
        products=DEMO_PRODUCTS,
        **BUSINESS_DATA
    )


# ==========================================
# BRANDS
# ==========================================

@app.route('/module/items/brands')
def brands_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/brands.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        brands=DEMO_BRANDS,
        products=DEMO_PRODUCTS,
        active_item='Brands',
        **BUSINESS_DATA
    )


# ==========================================
# PRODUCT VARIANTS
# ==========================================

@app.route('/module/items/product-variants')
def product_variants_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/product_variants.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        variants=DEMO_VARIANTS,
        products=DEMO_PRODUCTS,
        active_item='Product Variants',
        **BUSINESS_DATA
    )


# ==========================================
# UNITS
# ==========================================

@app.route('/module/items/units')
def units_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/units.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        units=DEMO_UNITS,
        products=DEMO_PRODUCTS,
        active_item='Units',
        **BUSINESS_DATA
    )


# ==========================================
# MODIFIERS
# ==========================================

@app.route('/module/items/modifiers')
def modifiers_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/modifiers.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        modifiers=DEMO_MODIFIERS,
        products=DEMO_PRODUCTS,
        active_item='Modifiers',
        **BUSINESS_DATA
    )


# ==========================================
# CUSTOM ATTRIBUTES
# ==========================================

@app.route('/module/items/custom-attributes')
def custom_attributes_page():
    if 'username' not in session:
        return redirect(url_for('login'))

    return render_template(
        'modules/custom_attributes.html',
        username=session['username'],
        module='items',
        module_name='Items',
        categories=MODULES['items']['categories'],
        custom_attributes=DEMO_CUSTOM_ATTRIBUTES,
        products=DEMO_PRODUCTS,
        active_item='Custom Attributes',
        **BUSINESS_DATA
    )


# ==========================================
# SETTINGS URL
# ==========================================

@app.route('/settings')  
def settings():
    return redirect(url_for('module_page', module='settings'))


# ==========================================
# LOGOUT
# ==========================================

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == '__main__':
    app.run(debug=True)
