
/* ==========================================
   PRODUCT VARIANTS
========================================== */

(() => {

    'use strict';

    const variants = window.INITIAL_VARIANTS || [];
    const products = window.VARIANT_PRODUCTS || [];

    let selectedVariantId = null;


    // ======================================
    // ELEMENTS
    // ======================================

    const totalVariants = document.getElementById('totalVariants');
    const activeVariants = document.getElementById('activeVariants');
    const inactiveVariants = document.getElementById('inactiveVariants');
    const productsWithVariants = document.getElementById('productsWithVariants');

    const variantsCount = document.getElementById('variantsCount');
    const variantsTableBody = document.getElementById('variantsTableBody');
    const variantsEmptyState = document.getElementById('variantsEmptyState');

    const variantSearch = document.getElementById('variantSearch');
    const variantProductFilter = document.getElementById('variantProductFilter');
    const variantStatusFilter = document.getElementById('variantStatusFilter');
    const variantSort = document.getElementById('variantSort');

    const variantModal = document.getElementById('variantModal');
    const variantDetailsModal = document.getElementById('variantDetailsModal');

    const variantForm = document.getElementById('variantForm');
    const variantModalTitle = document.getElementById('variantModalTitle');

    const variantEditId = document.getElementById('variantEditId');
    const variantProduct = document.getElementById('variantProduct');
    const variantSku = document.getElementById('variantSku');

    const variantColor = document.getElementById('variantColor');
    const variantStorage = document.getElementById('variantStorage');
    const variantRam = document.getElementById('variantRam');
    const variantSize = document.getElementById('variantSize');

    const variantPrice = document.getElementById('variantPrice');
    const variantStock = document.getElementById('variantStock');
    const variantStatus = document.getElementById('variantStatus');

    const saveVariantButton = document.getElementById('saveVariantButton');

    const detailsVariantName = document.getElementById('detailsVariantName');
    const detailsVariantProduct = document.getElementById('detailsVariantProduct');
    const detailsVariantId = document.getElementById('detailsVariantId');
    const detailsVariantSku = document.getElementById('detailsVariantSku');
    const detailsVariantPrice = document.getElementById('detailsVariantPrice');
    const detailsVariantStock = document.getElementById('detailsVariantStock');
    const detailsVariantStatus = document.getElementById('detailsVariantStatus');
    const detailsVariantAttributes = document.getElementById('detailsVariantAttributes');


    // ======================================
    // HELPERS
    // ======================================

    function escapeHTML(value) {

        return String(value ?? '').replace(/[&<>"']/g, character => {

            const entities = {
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#039;'
            };

            return entities[character];

        });

    }


    function formatPrice(price) {

        return new Intl.NumberFormat('sr-RS', {
            maximumFractionDigits: 0
        }).format(Number(price) || 0) + ' RSD';

    }


    function getProduct(productId) {

        return products.find(product =>
            Number(product.id) === Number(productId)
        );

    }


    function getVariantName(attributes) {

        const values = Object.values(attributes).filter(Boolean);

        return values.length ? values.join(' / ') : 'Standard Variant';

    }


    function generateVariantId() {

        let number = 1;

        while (variants.some(variant => variant.id === `VAR-${String(number).padStart(3, '0')}`)) {
            number++;
        }

        return `VAR-${String(number).padStart(3, '0')}`;

    }


    function openModal(modal) {

        modal.hidden = false;
        modal.classList.add('active');

    }


    function closeModal(modal) {

        modal.classList.remove('active');
        modal.hidden = true;

    }


    function closeAllModals() {

        closeModal(variantModal);
        closeModal(variantDetailsModal);

    }


    // ======================================
    // PRODUCT FILTER OPTIONS
    // ======================================

    function populateProductFilter() {

        variantProductFilter.innerHTML = '<option value="">All Products</option>';

        products.forEach(product => {

            const option = document.createElement('option');

            option.value = product.id;
            option.textContent = product.name;

            variantProductFilter.appendChild(option);

        });

    }


    // ======================================
    // STATISTICS
    // ======================================

    function updateStatistics() {

        const active = variants.filter(variant => variant.status === 'Active').length;

        const inactive = variants.filter(variant => variant.status === 'Inactive').length;

        const productIds = new Set(
            variants.map(variant => Number(variant.product_id))
        );

        totalVariants.textContent = variants.length;
        activeVariants.textContent = active;
        inactiveVariants.textContent = inactive;
        productsWithVariants.textContent = productIds.size;

    }


    // ======================================
    // FILTERING AND SORTING
    // ======================================

    function getFilteredVariants() {

        let filtered = [...variants];

        const searchValue = variantSearch.value.trim().toLowerCase();
        const productValue = variantProductFilter.value;
        const statusValue = variantStatusFilter.value;
        const sortValue = variantSort.value;


        if (searchValue) {

            filtered = filtered.filter(variant => {

                const product = getProduct(variant.product_id);

                const searchableText = [
                    variant.id,
                    variant.sku,
                    variant.variant_name,
                    variant.product_name,
                    product ? product.name : '',
                    ...Object.values(variant.attributes || {})
                ].join(' ').toLowerCase();

                return searchableText.includes(searchValue);

            });

        }


        if (productValue) {

            filtered = filtered.filter(variant =>
                Number(variant.product_id) === Number(productValue)
            );

        }


        if (statusValue) {

            filtered = filtered.filter(variant =>
                variant.status === statusValue
            );

        }


        switch (sortValue) {

            case 'name-asc':
                filtered.sort((a, b) =>
                    a.variant_name.localeCompare(b.variant_name)
                );
                break;

            case 'name-desc':
                filtered.sort((a, b) =>
                    b.variant_name.localeCompare(a.variant_name)
                );
                break;

            case 'price-asc':
                filtered.sort((a, b) =>
                    Number(a.price) - Number(b.price)
                );
                break;

            case 'price-desc':
                filtered.sort((a, b) =>
                    Number(b.price) - Number(a.price)
                );
                break;

            case 'stock-desc':
                filtered.sort((a, b) =>
                    Number(b.stock) - Number(a.stock)
                );
                break;

        }

        return filtered;

    }


    // ======================================
    // RENDER ATTRIBUTES
    // ======================================

    function renderAttributes(attributes) {

        const entries = Object.entries(attributes || {});

        if (!entries.length) {
            return '<span class="attribute-tag">Standard</span>';
        }

        return entries.map(([key, value]) => `
            <span class="attribute-tag">
                ${escapeHTML(key)}: ${escapeHTML(value)}
            </span>
        `).join('');

    }


    // ======================================
    // RENDER TABLE
    // ======================================

    function renderVariants() {

        updateStatistics();

        const filtered = getFilteredVariants();

        variantsCount.textContent =
            `${filtered.length} ${filtered.length === 1 ? 'variant' : 'variants'}`;

        variantsTableBody.innerHTML = '';

        variantsEmptyState.hidden = filtered.length !== 0;


        filtered.forEach(variant => {

            const product = getProduct(variant.product_id);

            const productName = product
                ? product.name
                : variant.product_name || 'Unknown Product';

            const statusClass = variant.status === 'Active'
                ? 'active'
                : 'inactive';

            const stockClass = Number(variant.stock) === 0
                ? 'out-of-stock'
                : '';

            const row = document.createElement('tr');

            row.dataset.id = variant.id;

            row.innerHTML = `

                <td>
                    <div class="variant-name-cell">

                        <div class="variant-icon">◇</div>

                        <div>
                            <div class="variant-name-text">
                                ${escapeHTML(variant.variant_name)}
                            </div>

                            <div class="variant-id-text">
                                ${escapeHTML(variant.id)}
                            </div>
                        </div>

                    </div>
                </td>

                <td>
                    <span class="variant-product-cell">
                        ${escapeHTML(productName)}
                    </span>
                </td>

                <td>
                    <span class="variant-sku">
                        ${escapeHTML(variant.sku)}
                    </span>
                </td>

                <td>
                    <div class="variant-attributes">
                        ${renderAttributes(variant.attributes)}
                    </div>
                </td>

                <td>
                    <span class="variant-price">
                        ${formatPrice(variant.price)}
                    </span>
                </td>

                <td>
                    <span class="variant-stock ${stockClass}">
                        ${Number(variant.stock)} units
                    </span>
                </td>

                <td>
                    <span class="variant-status ${statusClass}">
                        ${escapeHTML(variant.status)}
                    </span>
                </td>

                <td>
                    <div class="variant-actions">

                        <button type="button"
                                class="variant-action-button"
                                data-action="details"
                                title="View details">
                            ↗
                        </button>

                        <button type="button"
                                class="variant-action-button"
                                data-action="edit"
                                title="Edit variant">
                            ✎
                        </button>

                        <button type="button"
                                class="variant-action-button"
                                data-action="delete"
                                title="Delete variant">
                            ×
                        </button>

                    </div>
                </td>

            `;

            variantsTableBody.appendChild(row);

        });

    }


    // ======================================
    // RESET FORM
    // ======================================

    function resetVariantForm() {

        variantForm.reset();

        variantEditId.value = '';
        variantStock.value = 0;
        variantStatus.value = 'Active';

    }


    // ======================================
    // OPEN CREATE MODAL
    // ======================================

    function openCreateModal() {

        resetVariantForm();

        variantModalTitle.textContent = 'Add Variant';
        saveVariantButton.textContent = 'Save Variant';

        openModal(variantModal);

    }


    // ======================================
    // OPEN EDIT MODAL
    // ======================================

    function openEditModal(id) {

        const variant = variants.find(item => item.id === id);

        if (!variant) return;

        resetVariantForm();

        variantEditId.value = variant.id;
        variantProduct.value = variant.product_id;
        variantSku.value = variant.sku;

        const attributes = variant.attributes || {};

        variantColor.value = attributes.Color || '';
        variantStorage.value = attributes.Storage || '';
        variantRam.value = attributes.RAM || '';
        variantSize.value = attributes.Size || '';

        variantPrice.value = variant.price;
        variantStock.value = variant.stock;
        variantStatus.value = variant.status;

        variantModalTitle.textContent = 'Edit Variant';
        saveVariantButton.textContent = 'Save Changes';

        closeModal(variantDetailsModal);
        openModal(variantModal);

    }


    // ======================================
    // SAVE VARIANT
    // ======================================

    function saveVariant(event) {

        event.preventDefault();

        const editId = variantEditId.value;

        const productId = Number(variantProduct.value);
        const product = getProduct(productId);

        const sku = variantSku.value.trim();

        const price = Number(variantPrice.value);
        const stock = Number(variantStock.value);

        if (!product) {
            alert('Please select a valid product.');
            return;
        }

        if (!sku) {
            alert('Please enter a variant SKU.');
            return;
        }

        if (variantPrice.value === '' || !Number.isFinite(price) || price < 0) {
            alert('Please enter a valid price.');
            return;
        }

        if (variantStock.value === '' || !Number.isInteger(stock) || stock < 0) {
            alert('Please enter a valid stock quantity.');
            return;
        }

        const duplicateSku = variants.some(variant =>
            variant.sku.toLowerCase() === sku.toLowerCase() &&
            variant.id !== editId
        );

        if (duplicateSku) {
            alert('A variant with this SKU already exists.');
            return;
        }


        const attributes = {};

        if (variantColor.value.trim()) {
            attributes.Color = variantColor.value.trim();
        }

        if (variantStorage.value.trim()) {
            attributes.Storage = variantStorage.value.trim();
        }

        if (variantRam.value.trim()) {
            attributes.RAM = variantRam.value.trim();
        }

        if (variantSize.value.trim()) {
            attributes.Size = variantSize.value.trim();
        }


        const variantData = {

            product_id: productId,
            product_name: product.name,

            sku: sku,
            variant_name: getVariantName(attributes),

            attributes: attributes,

            price: price,
            stock: stock,

            status: variantStatus.value

        };


        if (editId) {

            const index = variants.findIndex(variant => variant.id === editId);

            if (index !== -1) {

                variants[index] = {
                    ...variants[index],
                    ...variantData
                };

            }

        } else {

            variants.push({

                id: generateVariantId(),

                ...variantData

            });

        }


        closeModal(variantModal);
        resetVariantForm();
        renderVariants();

    }


    // ======================================
    // VARIANT DETAILS
    // ======================================

    function openDetailsModal(id) {

        const variant = variants.find(item => item.id === id);

        if (!variant) return;

        selectedVariantId = id;

        const product = getProduct(variant.product_id);

        detailsVariantName.textContent = variant.variant_name;

        detailsVariantProduct.textContent = product
            ? product.name
            : variant.product_name || 'Unknown Product';

        detailsVariantId.textContent = variant.id;
        detailsVariantSku.textContent = variant.sku;
        detailsVariantPrice.textContent = formatPrice(variant.price);
        detailsVariantStock.textContent = `${variant.stock} units`;
        detailsVariantStatus.textContent = variant.status;


        const entries = Object.entries(variant.attributes || {});

        detailsVariantAttributes.innerHTML = entries.length

            ? entries.map(([key, value]) => `
                <div class="details-attribute-item">
                    <span>${escapeHTML(key)}</span>
                    <strong>${escapeHTML(value)}</strong>
                </div>
            `).join('')

            : `
                <div class="details-attribute-item">
                    <span>Attributes</span>
                    <strong>Standard variant</strong>
                </div>
            `;


        openModal(variantDetailsModal);

    }


    // ======================================
    // DELETE VARIANT
    // ======================================

    function deleteVariant(id) {

        const variant = variants.find(item => item.id === id);

        if (!variant) return;

        const confirmed = confirm(
            `Are you sure you want to delete "${variant.variant_name}"?`
        );

        if (!confirmed) return;

        const index = variants.findIndex(item => item.id === id);

        if (index !== -1) {
            variants.splice(index, 1);
        }

        closeModal(variantDetailsModal);

        selectedVariantId = null;

        renderVariants();

    }


    // ======================================
    // TABLE ACTIONS
    // ======================================

    variantsTableBody.addEventListener('click', event => {

        const button = event.target.closest('[data-action]');

        if (button) {

            event.stopPropagation();

            const row = button.closest('tr');
            const id = row.dataset.id;

            const action = button.dataset.action;

            if (action === 'details') {
                openDetailsModal(id);
            }

            if (action === 'edit') {
                openEditModal(id);
            }

            if (action === 'delete') {
                deleteVariant(id);
            }

            return;

        }

        const row = event.target.closest('tr');

        if (row) {
            openDetailsModal(row.dataset.id);
        }

    });


    // ======================================
    // EVENT LISTENERS
    // ======================================

    document.getElementById('createVariantButton')
        .addEventListener('click', openCreateModal);

    document.getElementById('emptyCreateVariantButton')
        .addEventListener('click', openCreateModal);

    variantForm.addEventListener('submit', saveVariant);

    variantSearch.addEventListener('input', renderVariants);

    variantProductFilter.addEventListener('change', renderVariants);

    variantStatusFilter.addEventListener('change', renderVariants);

    variantSort.addEventListener('change', renderVariants);


    document.getElementById('closeVariantModal')
        .addEventListener('click', () => closeModal(variantModal));

    document.getElementById('cancelVariantModal')
        .addEventListener('click', () => closeModal(variantModal));

    document.getElementById('closeVariantDetails')
        .addEventListener('click', () => closeModal(variantDetailsModal));

    document.getElementById('closeVariantDetailsButton')
        .addEventListener('click', () => closeModal(variantDetailsModal));


    document.getElementById('editVariantFromDetails')
        .addEventListener('click', () => {

            if (selectedVariantId) {
                openEditModal(selectedVariantId);
            }

        });


    // Close when clicking outside modal

    [variantModal, variantDetailsModal].forEach(modal => {

        modal.addEventListener('click', event => {

            if (event.target === modal) {
                closeModal(modal);
            }

        });

    });


    // Close with Escape

    document.addEventListener('keydown', event => {

        if (event.key === 'Escape') {
            closeAllModals();
        }

    });


    // ======================================
    // INITIALIZE
    // ======================================

    populateProductFilter();
    renderVariants();

})();
