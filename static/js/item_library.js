
(() => {

// ==========================================
// ITEM LIBRARY
// ==========================================

// Load initial products safely
let products = Array.isArray(window.INITIAL_PRODUCTS)
    ? [...window.INITIAL_PRODUCTS]
    : [];

let currentMode = 'add';

// ==========================================
// ELEMENTS
// ==========================================

const tableBody = document.getElementById('productTableBody');
const searchInput = document.getElementById('productSearch');

const categoryFilter = document.getElementById('categoryFilter');
const brandFilter = document.getElementById('brandFilter');
const statusFilter = document.getElementById('statusFilter');

const itemModal = document.getElementById('itemModal');
const itemForm = document.getElementById('itemForm');

const modalTitle = document.getElementById('modalTitle');

const addItemButton = document.getElementById('addItemButton');
const closeModalButton = document.getElementById('closeModal');
const cancelModalButton = document.getElementById('cancelModal');

const saveItemButton = document.getElementById('saveItemButton');

// ==========================================
// VALIDATE REQUIRED ELEMENTS
// ==========================================

if (
    !tableBody ||
    !searchInput ||
    !categoryFilter ||
    !brandFilter ||
    !statusFilter ||
    !itemModal ||
    !itemForm ||
    !addItemButton ||
    !modalTitle ||
    !saveItemButton
) {
    console.error(
        'Item Library: One or more required HTML elements are missing.'
    );

    return;
}

// ==========================================
// FORMAT PRICE
// ==========================================

function formatPrice(price) {
    return new Intl.NumberFormat('sr-RS', {
        maximumFractionDigits: 0
    }).format(Number(price) || 0) + ' RSD';
}

// ==========================================
// SAFE HTML
// ==========================================

const escapeHTML = window.AppUtils.escapeHTML;

// ==========================================
// UPDATE STATISTICS
// ==========================================

function updateStatistics() {

    document.getElementById('totalItems').textContent =
        products.length;

    document.getElementById('activeItems').textContent =
        products.filter(p => p.status === 'Active').length;

    document.getElementById('totalCategories').textContent =
        new Set(products.map(p => p.category)).size;

    document.getElementById('outOfStock').textContent =
        products.filter(p => Number(p.stock) === 0).length;
}

// ==========================================
// RENDER PRODUCTS
// ==========================================

function renderProducts() {

    const searchValue = searchInput.value.toLowerCase().trim();

    const selectedCategory = categoryFilter.value;
    const selectedBrand = brandFilter.value;
    const selectedStatus = statusFilter.value;

    const filteredProducts = products.filter(product => {

        const matchesSearch = [
            product.name,
            product.sku,
            product.brand,
            product.category
        ].some(value =>
            String(value ?? '').toLowerCase().includes(searchValue)
        );

        const matchesCategory =
            !selectedCategory || product.category === selectedCategory;

        const matchesBrand =
            !selectedBrand || product.brand === selectedBrand;

        const matchesStatus =
            !selectedStatus || product.status === selectedStatus;

        return matchesSearch &&
            matchesCategory &&
            matchesBrand &&
            matchesStatus;
    });

    tableBody.innerHTML = '';

    filteredProducts.forEach(product => {

        const row = document.createElement('tr');

        const stockClass = Number(product.stock) === 0
            ? 'stock-empty'
            : '';

        const statusClass = product.status === 'Active'
            ? 'status-active'
            : 'status-inactive';

        row.innerHTML = `
            <td>
                <div class="product-name">
                    ${escapeHTML(product.name)}
                </div>
            </td>

            <td>
                <div class="product-sku">
                    ${escapeHTML(product.sku)}
                </div>
            </td>

            <td>
                <span class="product-brand">
                    ${escapeHTML(product.brand)}
                </span>
            </td>

            <td>${escapeHTML(product.category)}</td>

            <td>
                <span class="product-price">
                    ${formatPrice(product.price)}
                </span>
            </td>

            <td>
                <span class="stock-value ${stockClass}">
                    ${Number(product.stock)}
                </span>
            </td>

            <td>
                <span class="status-badge ${statusClass}">
                    ${escapeHTML(product.status)}
                </span>
            </td>

            <td class="row-actions">

                <button class="action-button"
                        data-action="menu"
                        data-id="${product.id}"
                        aria-label="Product actions">
                    &#8942;
                </button>

                <div class="action-menu"
                     data-menu="${product.id}"
                     hidden>

                    <button data-action="view" data-id="${product.id}">
                        View details
                    </button>

                    <button data-action="edit" data-id="${product.id}">
                        Edit
                    </button>

                    <button class="delete-action"
                            data-action="delete"
                            data-id="${product.id}">
                        Delete
                    </button>

                </div>
            </td>
        `;

        tableBody.appendChild(row);
    });

    document.getElementById('productCount').textContent =
        `${filteredProducts.length} ${
            filteredProducts.length === 1 ? 'product' : 'products'
        }`;

    document.getElementById('emptyState').hidden =
        filteredProducts.length !== 0;

    updateStatistics();
}

// ==========================================
// OPEN MODAL
// ==========================================

function openModal(mode, product = null) {

    currentMode = mode;

    itemForm.reset();

    document.getElementById('productId').value = '';

    itemForm.querySelectorAll('input, select').forEach(field => {
        field.disabled = mode === 'view';
    });

    if (mode === 'edit' || mode === 'view') {

        if (!product) return;

        document.getElementById('productId').value = product.id;
        document.getElementById('productName').value = product.name;
        document.getElementById('productSKU').value = product.sku;
        document.getElementById('productBrand').value = product.brand;
        document.getElementById('productCategory').value = product.category;
        document.getElementById('productPrice').value = product.price;
        document.getElementById('productStock').value = product.stock;
        document.getElementById('productStatus').value = product.status;

        modalTitle.textContent =
            mode === 'edit' ? 'Edit Item' : 'Item Details';

    } else {

        modalTitle.textContent = 'Add Item';
    }

    saveItemButton.hidden = mode === 'view';

    itemModal.hidden = false;
}

// ==========================================
// CLOSE MODAL
// ==========================================

function closeModal() {

    itemModal.hidden = true;

    itemForm.reset();

    itemForm.querySelectorAll('input, select').forEach(field => {
        field.disabled = false;
    });

    saveItemButton.hidden = false;
    currentMode = 'add';
}

// ==========================================
// ADD ITEM
// ==========================================

addItemButton.addEventListener('click', () => {
    openModal('add');
});

// ==========================================
// CLOSE BUTTONS
// ==========================================

closeModalButton?.addEventListener('click', closeModal);
cancelModalButton?.addEventListener('click', closeModal);

itemModal.addEventListener('click', event => {

    if (event.target === itemModal) {
        closeModal();
    }
});

// ==========================================
// SAVE ITEM
// ==========================================

itemForm.addEventListener('submit', event => {

    event.preventDefault();

    if (currentMode === 'view') return;

    const productId = document.getElementById('productId').value;

    const productData = {
        name: document.getElementById('productName').value.trim(),
        sku: document.getElementById('productSKU').value.trim(),
        brand: document.getElementById('productBrand').value,
        category: document.getElementById('productCategory').value,
        price: Number(document.getElementById('productPrice').value),
        stock: Number(document.getElementById('productStock').value),
        status: document.getElementById('productStatus').value
    };

    if (products.some(product =>
        String(product.sku).toLowerCase() === productData.sku.toLowerCase() &&
        Number(product.id) !== Number(productId)
    )) {
        alert('A product with this SKU already exists.');
        return;
    }

    if (productId) {

        const index = products.findIndex(
            product => Number(product.id) === Number(productId)
        );

        if (index !== -1) {
            products[index] = {
                ...products[index],
                ...productData
            };
        }

    } else {

        const newId = products.length
            ? Math.max(...products.map(product => Number(product.id))) + 1
            : 1;

        products.push({
            id: newId,
            ...productData
        });
    }

    closeModal();
    renderProducts();
});

// ==========================================
// TABLE ACTIONS
// ==========================================

tableBody.addEventListener('click', event => {

    const button = event.target.closest('[data-action]');

    if (!button) return;

    const action = button.dataset.action;
    const productId = Number(button.dataset.id);

    const product = products.find(
        item => Number(item.id) === productId
    );

    if (action === 'menu') {

        const currentMenu = tableBody.querySelector(
            `[data-menu="${productId}"]`
        );

        if (!currentMenu) return;

        const wasHidden = currentMenu.hidden;

        tableBody.querySelectorAll('.action-menu').forEach(menu => {
            menu.hidden = true;
        });

        currentMenu.hidden = !wasHidden;

        return;
    }

    if (!product) return;

    if (action === 'view') {
        openModal('view', product);
    }

    if (action === 'edit') {
        openModal('edit', product);
    }

    if (action === 'delete') {

        if (confirm(`Are you sure you want to delete ${product.name}?`)) {

            products = products.filter(
                item => Number(item.id) !== productId
            );

            renderProducts();
        }
    }
});

// ==========================================
// FILTER EVENTS
// ==========================================

searchInput.addEventListener('input', renderProducts);
categoryFilter.addEventListener('change', renderProducts);
brandFilter.addEventListener('change', renderProducts);
statusFilter.addEventListener('change', renderProducts);

// ==========================================
// INITIAL RENDER
// ==========================================

console.log('Item Library initialized.');
console.log('Products loaded:', products.length);

renderProducts();

})();
