document.addEventListener('DOMContentLoaded', () => {
    const products = (Array.isArray(window.INITIAL_PRODUCTS) ? window.INITIAL_PRODUCTS : [])
        .map(product => ({ ...product }));

    const variants = (Array.isArray(window.INITIAL_VARIANTS) ? window.INITIAL_VARIANTS : [])
        .map(variant => ({
            ...variant,
            attributes: { ...(variant.attributes || {}) }
        }));

    const units = Array.isArray(window.INITIAL_UNITS) ? window.INITIAL_UNITS : [];
    const settings = window.INVENTORY_SETTINGS || {};
    const reorderThreshold = Math.max(0, Number(settings.low_stock_threshold) || 3);
    const escapeHTML = window.AppUtils.escapeHTML;

    const searchInput = document.getElementById('inventorySearch');
    const categoryFilter = document.getElementById('inventoryCategoryFilter');
    const statusFilter = document.getElementById('inventoryStatusFilter');
    const sortSelect = document.getElementById('inventorySort');
    const tableBody = document.getElementById('inventoryTableBody');
    const emptyState = document.getElementById('inventoryEmptyState');
    const adjustmentModal = document.getElementById('stockAdjustmentModal');
    const detailsModal = document.getElementById('inventoryDetailsModal');
    const adjustmentForm = document.getElementById('stockAdjustmentForm');
    const adjustmentItem = document.getElementById('adjustmentItem');
    const adjustmentType = document.getElementById('adjustmentType');
    const adjustmentQuantity = document.getElementById('adjustmentQuantity');
    const adjustmentReason = document.getElementById('adjustmentReason');
    const adjustmentNote = document.getElementById('adjustmentNote');
    const adjustmentError = document.getElementById('adjustmentError');

    const productMap = new Map(products.map(product => [Number(product.id), product]));
    const variantProductIds = new Set(variants.map(variant => Number(variant.product_id)));

    const inventoryItems = variants
        .map(variant => {
            const product = productMap.get(Number(variant.product_id));
            if (!product) return null;

            return {
                id: 'variant:' + variant.id,
                productId: Number(product.id),
                variantId: variant.id,
                name: variant.variant_name,
                parentName: product.name,
                sku: variant.sku,
                brand: product.brand,
                category: product.category,
                unitSymbol: getUnitSymbol(product.unit_id),
                productStatus: product.status,
                reserved: Number(variant.reserved) || 0,
                onHand: Number(variant.stock) || 0,
                reorderAt: reorderThreshold
            };
        })
        .filter(Boolean)
        .concat(
            products
                .filter(product => !variantProductIds.has(Number(product.id)))
                .map(product => ({
                    id: 'product:' + product.id,
                    productId: Number(product.id),
                    variantId: null,
                    name: product.name,
                    parentName: '',
                    sku: product.sku,
                    brand: product.brand,
                    category: product.category,
                    unitSymbol: getUnitSymbol(product.unit_id),
                    productStatus: product.status,
                    reserved: Number(product.reserved) || 0,
                    onHand: Number(product.stock) || 0,
                    reorderAt: reorderThreshold
                }))
        );

    const movements = (window.STOCK_HISTORY || []).map(entry => ({
        ...entry,
        itemId: inventoryItems.find(row => row.sku === entry.sku)?.id
    }));

    let selectedDetailsId = null;
    let returnFocusElement = null;

    function getUnitSymbol(unitId) {
        const unit = units.find(item => item.id === unitId);
        return unit ? unit.symbol : 'pcs';
    }

    function formatQuantity(quantity) {
        return new Intl.NumberFormat('en-US', {
            maximumFractionDigits: 0
        }).format(Number(quantity) || 0);
    }

    function getStockStatus(item) {
        if (item.onHand - item.reserved <= 0) return 'out-of-stock';
        if (item.onHand - item.reserved <= item.reorderAt) return 'low-stock';
        return 'in-stock';
    }

    function getStockStatusLabel(item) {
        const status = getStockStatus(item);
        if (status === 'out-of-stock') return 'Out of stock';
        if (status === 'low-stock') return 'Low stock';
        return 'In stock';
    }

    function getFilteredItems() {
        const searchTerm = searchInput.value.trim().toLowerCase();
        const selectedCategory = categoryFilter.value;
        const selectedStatus = statusFilter.value;
        const sortValue = sortSelect.value;

        const filtered = inventoryItems.filter(item => {
            const searchText = [
                item.name,
                item.parentName,
                item.sku,
                item.brand,
                item.category
            ].join(' ').toLowerCase();

            const matchesSearch = searchText.includes(searchTerm);
            const matchesCategory = !selectedCategory || item.category === selectedCategory;
            const stockStatus = getStockStatus(item);
            const matchesStatus =
                selectedStatus === 'all' ||
                (selectedStatus === 'attention' && stockStatus !== 'in-stock') ||
                stockStatus === selectedStatus;

            return matchesSearch && matchesCategory && matchesStatus;
        });

        if (sortValue === 'quantity-asc') {
            filtered.sort((a, b) => a.onHand - b.onHand || a.name.localeCompare(b.name));
        } else if (sortValue === 'quantity-desc') {
            filtered.sort((a, b) => b.onHand - a.onHand || a.name.localeCompare(b.name));
        } else {
            filtered.sort((a, b) => a.name.localeCompare(b.name));
        }

        return filtered;
    }

    function updateSummary() {
        const lowStock = inventoryItems.filter(item => getStockStatus(item) === 'low-stock').length;
        const outOfStock = inventoryItems.filter(item => getStockStatus(item) === 'out-of-stock').length;
        const totalUnits = inventoryItems.reduce((sum, item) => sum + item.onHand, 0);

        document.getElementById('trackedSkuCount').textContent = inventoryItems.length;
        document.getElementById('unitsOnHand').textContent = formatQuantity(totalUnits);
        document.getElementById('lowStockCount').textContent = lowStock;
        document.getElementById('outOfStockCount').textContent = outOfStock;

        const alert = document.getElementById('inventoryAlert');
        alert.hidden = lowStock + outOfStock === 0;
        document.getElementById('inventoryAlertTitle').textContent =
            lowStock + outOfStock + ' SKUs need attention';

        const description = [];
        if (lowStock > 0) description.push(lowStock + ' at or below the reorder level');
        if (outOfStock > 0) description.push(outOfStock + ' out of stock');
        document.getElementById('inventoryAlertDescription').textContent = description.join(' · ');
    }

    function renderInventory() {
        const filteredItems = getFilteredItems();

        tableBody.innerHTML = filteredItems.map(item => {
            const status = getStockStatus(item);
            const itemSubtitle = item.variantId
                ? '<span class="inventory-item-subtitle">Variant of ' +
                    escapeHTML(item.parentName) + '</span>'
                : item.productStatus === 'Inactive'
                    ? '<span class="inactive-item-label">Inactive product</span>'
                    : '';

            return '<tr>' +
                '<td><div class="inventory-item-name">' + escapeHTML(item.name) +
                    itemSubtitle + '</div></td>' +
                '<td><span class="inventory-sku">' + escapeHTML(item.sku) + '</span></td>' +
                '<td>' + escapeHTML(item.category) + '</td>' +
                '<td><span class="inventory-quantity ' +
                    (item.onHand === 0 ? 'zero' : '') + '">' +
                    formatQuantity(item.onHand) + ' ' + escapeHTML(item.unitSymbol) +
                    (item.reserved ? ' · ' + item.reserved + ' held' : '') +
                    '</span></td>' +
                '<td><span class="inventory-reorder">≤ ' +
                    formatQuantity(item.reorderAt) + ' ' + escapeHTML(item.unitSymbol) +
                    '</span></td>' +
                '<td><span class="inventory-status ' + status + '">' +
                    getStockStatusLabel(item) + '</span></td>' +
                '<td class="inventory-row-actions">' +
                    '<button type="button" data-action="details" data-id="' +
                        escapeHTML(item.id) + '" aria-label="View details for ' +
                        escapeHTML(item.name) + '">Details</button>' +
                    '<button type="button" class="row-adjust-button" data-action="adjust" data-id="' +
                        escapeHTML(item.id) + '" aria-label="Adjust stock for ' +
                        escapeHTML(item.name) + '">Adjust</button>' +
                '</td>' +
            '</tr>';
        }).join('');

        const resultCount = filteredItems.length;
        document.getElementById('inventoryResultCount').textContent =
            resultCount + (resultCount === 1 ? ' SKU' : ' SKUs');
        emptyState.hidden = resultCount > 0;
        document.querySelector('.inventory-table').hidden = resultCount === 0;
        updateSummary();
    }

    function populateAdjustmentItems() {
        const selectedValue = adjustmentItem.value;
        adjustmentItem.innerHTML = '<option value="">Select an item</option>' +
            inventoryItems
                .slice()
                .sort((a, b) => a.name.localeCompare(b.name))
                .map(item => '<option value="' + escapeHTML(item.id) + '">' +
                    escapeHTML(item.name) + ' · ' + escapeHTML(item.sku) +
                    '</option>')
                .join('');

        if (selectedValue) adjustmentItem.value = selectedValue;
    }

    function showModal(modal, focusSelector, triggerElement) {
        returnFocusElement = triggerElement || document.activeElement;
        modal.hidden = false;
        document.body.classList.add('inventory-modal-open');

        const focusTarget = focusSelector
            ? modal.querySelector(focusSelector)
            : modal.querySelector('button, input, select, textarea');
        if (focusTarget) focusTarget.focus();
    }

    function hideModal(modal, restoreFocus = true) {
        modal.hidden = true;
        if (adjustmentModal.hidden && detailsModal.hidden) {
            document.body.classList.remove('inventory-modal-open');
        }

        if (restoreFocus && returnFocusElement && returnFocusElement.isConnected) {
            returnFocusElement.focus();
        }
    }

    function openAdjustmentModal(itemId, returnElement) {
        adjustmentForm.reset();
        adjustmentQuantity.value = '1';
        adjustmentError.hidden = true;
        adjustmentError.textContent = '';
        populateAdjustmentItems();

        if (itemId) adjustmentItem.value = itemId;
        showModal(adjustmentModal, '#adjustmentItem', returnElement);
    }

    function renderHistory(itemId) {
        const historyList = document.getElementById('inventoryHistoryList');
        const itemMovements = movements
            .filter(movement => movement.itemId === itemId)
            .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
            .slice(0, 5);

        if (itemMovements.length === 0) {
            historyList.innerHTML =
                '<p class="inventory-history-note">No stock activity recorded yet.</p>';
            return;
        }

        historyList.innerHTML = itemMovements.map(movement => {
            const isNegative = movement.change < 0;
            const changeLabel = (isNegative ? '−' : '+') +
                formatQuantity(Math.abs(movement.change));

            return '<article class="inventory-history-item">' +
                '<span class="inventory-history-reason">' +
                    escapeHTML(movement.reason) + '</span>' +
                '<span class="inventory-history-change ' +
                    (isNegative ? 'negative' : '') + '">' +
                    changeLabel + '</span>' +
                '<span class="inventory-history-note">' +
                    escapeHTML(movement.note || 'No note provided') + '</span>' +
                '<time class="inventory-history-date" datetime="' +
                    escapeHTML(movement.createdAt) + '">' +
                    escapeHTML(new Intl.DateTimeFormat('en-GB', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                    }).format(new Date(movement.createdAt))) +
                '</time>' +
            '</article>';
        }).join('');
    }

    function openDetailsModal(itemId) {
        const item = inventoryItems.find(entry => entry.id === itemId);
        if (!item) return;

        selectedDetailsId = itemId;
        document.getElementById('inventoryDetailsTitle').textContent = item.name;
        document.getElementById('inventoryDetailsSubtitle').textContent =
            item.variantId ? 'Variant of ' + item.parentName : item.parentName || item.sku;
        document.getElementById('detailsSku').textContent = item.sku;
        document.getElementById('detailsCategory').textContent = item.category;
        document.getElementById('detailsOnHand').textContent =
            formatQuantity(item.onHand) + ' ' + item.unitSymbol;
        document.getElementById('detailsReorderLevel').textContent =
            formatQuantity(item.reorderAt) + ' ' + item.unitSymbol;
        document.getElementById('detailsBrand').textContent = item.brand || '—';

        renderHistory(itemId);
        showModal(detailsModal, '.inventory-modal-close');
    }

    function saveAdjustment(event) {
        event.preventDefault();
        adjustmentError.hidden = true;
        adjustmentError.textContent = '';

        const item = inventoryItems.find(entry => entry.id === adjustmentItem.value);
        const quantity = Number(adjustmentQuantity.value);

        if (!item || !Number.isInteger(quantity) || quantity <= 0) {
            adjustmentError.textContent = 'Choose an item and enter a whole quantity greater than zero.';
            adjustmentError.hidden = false;
            return;
        }

        const change = adjustmentType.value === 'decrease' ? -quantity : quantity;
        const nextQuantity = item.onHand + change;

        if (nextQuantity < item.reserved || quantity > 10000) {
            adjustmentError.textContent = 'Keep all reserved units on hand. Available units: ' +
                (item.onHand - item.reserved) + '. Maximum adjustment: 10,000.';
            adjustmentError.hidden = false;
            adjustmentQuantity.focus();
            return;
        }
        const values = {action: 'stock', sku: item.sku, amount: change,
            origin: 'inventory', reason: adjustmentReason.value, note: adjustmentNote.value.trim()};
        for (const [name, value] of Object.entries(values)) {
            const el = document.createElement('input');
            el.type = 'hidden';
            el.name = name;
            el.value = value;
            adjustmentForm.append(el);
        }
        adjustmentForm.submit();
    }

    function trapModalFocus(event) {
        const activeModal = !adjustmentModal.hidden
            ? adjustmentModal
            : !detailsModal.hidden
                ? detailsModal
                : null;

        if (!activeModal || event.key !== 'Tab') return;

        const focusable = Array.from(activeModal.querySelectorAll(
            'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled])'
        )).filter(element => element.tabIndex >= 0 && element.getClientRects().length);

        if (focusable.length === 0) return;

        const first = focusable[0];
        const last = focusable[focusable.length - 1];

        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }

    tableBody.addEventListener('click', event => {
        const button = event.target.closest('[data-action]');
        if (!button) return;

        if (button.dataset.action === 'details') {
            openDetailsModal(button.dataset.id);
        } else if (button.dataset.action === 'adjust') {
            openAdjustmentModal(button.dataset.id);
        }
    });

    searchInput.addEventListener('input', renderInventory);
    categoryFilter.addEventListener('change', renderInventory);
    statusFilter.addEventListener('change', renderInventory);
    sortSelect.addEventListener('change', renderInventory);

    document.getElementById('adjustStockButton')
        .addEventListener('click', () => openAdjustmentModal());

    document.getElementById('viewAttentionButton')
        .addEventListener('click', () => {
            statusFilter.value = 'attention';
            renderInventory();
        });

    document.getElementById('resetInventoryFilters')
        .addEventListener('click', () => {
            searchInput.value = '';
            categoryFilter.value = '';
            statusFilter.value = 'all';
            sortSelect.value = 'name-asc';
            renderInventory();
        });

    document.getElementById('adjustFromDetailsButton')
        .addEventListener('click', () => {
            const itemId = selectedDetailsId;
            detailsModal.hidden = true;
            openAdjustmentModal(itemId, document.getElementById('adjustStockButton'));
        });

    adjustmentForm.addEventListener('submit', saveAdjustment);

    document.querySelectorAll('[data-close-modal]').forEach(button => {
        button.addEventListener('click', () => {
            const modal = document.getElementById(button.dataset.closeModal);
            if (modal) hideModal(modal);
        });
    });

    [adjustmentModal, detailsModal].forEach(modal => {
        modal.addEventListener('click', event => {
            if (event.target === modal) hideModal(modal);
        });
    });

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            if (!adjustmentModal.hidden) hideModal(adjustmentModal);
            else if (!detailsModal.hidden) hideModal(detailsModal);
        }
        trapModalFocus(event);
    });

    renderInventory();
});
