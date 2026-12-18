document.addEventListener('DOMContentLoaded', () => {
    const products = (Array.isArray(window.INITIAL_PRICE_PRODUCTS)
        ? window.INITIAL_PRICE_PRODUCTS
        : []).map(product => ({ ...product }));

    const variants = (Array.isArray(window.INITIAL_PRICE_VARIANTS)
        ? window.INITIAL_PRICE_VARIANTS
        : []).map(variant => ({ ...variant }));

    let priceLists = (Array.isArray(window.INITIAL_PRICE_LISTS)
        ? window.INITIAL_PRICE_LISTS
        : []).map(priceList => ({
            ...priceList,
            overrides: { ...(priceList.overrides || {}) }
        }));

    const escapeHTML = window.AppUtils.escapeHTML;
    const productMap = new Map(products.map(product => [Number(product.id), product]));
    const variantProductIds = new Set(variants.map(variant => Number(variant.product_id)));

    const items = variants
        .map(variant => {
            const product = productMap.get(Number(variant.product_id));
            if (!product) return null;

            return {
                name: variant.variant_name,
                parentName: product.name,
                sku: variant.sku,
                brand: product.brand,
                category: product.category,
                basePrice: Number(variant.price) || 0,
                productStatus: product.status
            };
        })
        .filter(Boolean)
        .concat(
            products
                .filter(product => !variantProductIds.has(Number(product.id)))
                .map(product => ({
                    name: product.name,
                    parentName: '',
                    sku: product.sku,
                    brand: product.brand,
                    category: product.category,
                    basePrice: Number(product.price) || 0,
                    productStatus: product.status
                }))
        );

    const listSearch = document.getElementById('priceListSearch');
    const listCollection = document.getElementById('priceListCollection');
    const detailContent = document.getElementById('priceListDetailContent');
    const noListSelected = document.getElementById('noPriceListSelected');
    const tableBody = document.getElementById('priceItemsTableBody');
    const priceListModal = document.getElementById('priceListModal');
    const itemPriceModal = document.getElementById('itemPriceModal');
    const priceListForm = document.getElementById('priceListForm');
    const itemPriceForm = document.getElementById('itemPriceForm');
    const priceListFormError = document.getElementById('priceListFormError');
    const itemPriceFormError = document.getElementById('itemPriceFormError');

    let selectedPriceListId = priceLists.find(priceList => priceList.is_default)?.id ||
        (priceLists[0] ? priceLists[0].id : null);
    let priceListModalReturnFocus = null;
    let itemPriceModalReturnFocus = null;
    let editingSku = null;
    let priceListIdSequence = 3;

    function getSelectedPriceList() {
        return priceLists.find(priceList => priceList.id === selectedPriceListId) || null;
    }

    function getListPrice(priceList, sku) {
        if (Object.prototype.hasOwnProperty.call(priceList.overrides, sku)) {
            return Number(priceList.overrides[sku]) || 0;
        }
        const item = items.find(entry => entry.sku === sku);
        return item ? item.basePrice : 0;
    }

    function hasCustomPrice(priceList, sku) {
        return Object.prototype.hasOwnProperty.call(priceList.overrides, sku);
    }

    function getOverrideCount(priceList) {
        return Object.keys(priceList.overrides).length;
    }

    function getFilteredLists() {
        const searchValue = listSearch.value.trim().toLowerCase();
        return priceLists.filter(priceList =>
            [priceList.name, priceList.scope, priceList.status]
                .join(' ')
                .toLowerCase()
                .includes(searchValue)
        );
    }

    function renderPriceListCollection() {
        const filteredLists = getFilteredLists();

        listCollection.innerHTML = filteredLists.map(priceList => {
            const selected = priceList.id === selectedPriceListId;
            const activeClass = priceList.status === 'Active' ? '' : ' inactive';
            const defaultLabel = priceList.is_default
                ? '<span class="price-list-card-default">Default</span>'
                : '';

            return '<button type="button" class="price-list-card ' +
                (selected ? 'selected' : '') + '" data-action="select-list" data-id="' +
                escapeHTML(priceList.id) + '" aria-current="' +
                (selected ? 'true' : 'false') + '">' +
                '<span class="price-list-card-top"><span>' +
                    '<span class="price-list-card-name">' +
                        escapeHTML(priceList.name) + '</span>' +
                    '<span class="price-list-card-meta"><i class="price-list-card-status' +
                        activeClass + '"></i>' + escapeHTML(priceList.scope) +
                        ' · ' + escapeHTML(priceList.status) + '</span>' +
                '</span>' + defaultLabel + '</span>' +
                '<span class="price-list-card-count">' +
                    getOverrideCount(priceList) + ' custom prices</span>' +
            '</button>';
        }).join('');

        document.getElementById('priceListCount').textContent =
            priceLists.length + (priceLists.length === 1 ? ' list' : ' lists');

        if (filteredLists.length === 0) {
            listCollection.innerHTML =
                '<p class="price-list-no-results">No price lists match this search.</p>';
        }
    }

    function getFilteredItems(priceList) {
        const searchValue = document.getElementById('priceItemSearch').value
            .trim()
            .toLowerCase();
        const selectedCategory = document.getElementById('priceCategoryFilter').value;
        const selectedType = document.getElementById('priceTypeFilter').value;
        const sortValue = document.getElementById('priceSort').value;

        const filtered = items.filter(item => {
            const searchText = [
                item.name,
                item.parentName,
                item.sku,
                item.brand,
                item.category
            ].join(' ').toLowerCase();

            const customPrice = hasCustomPrice(priceList, item.sku);
            return searchText.includes(searchValue) &&
                (!selectedCategory || item.category === selectedCategory) &&
                (selectedType === 'all' ||
                    (selectedType === 'custom' && customPrice) ||
                    (selectedType === 'base' && !customPrice));
        });

        if (sortValue === 'price-asc') {
            filtered.sort((a, b) =>
                getListPrice(priceList, a.sku) - getListPrice(priceList, b.sku) ||
                a.name.localeCompare(b.name)
            );
        } else if (sortValue === 'price-desc') {
            filtered.sort((a, b) =>
                getListPrice(priceList, b.sku) - getListPrice(priceList, a.sku) ||
                a.name.localeCompare(b.name)
            );
        } else {
            filtered.sort((a, b) => a.name.localeCompare(b.name));
        }

        return filtered;
    }

    function getPriceDifference(item, priceList) {
        if (!hasCustomPrice(priceList, item.sku)) return null;
        return getListPrice(priceList, item.sku) - item.basePrice;
    }

    function renderPriceItems() {
        const priceList = getSelectedPriceList();
        if (!priceList) return;

        const filteredItems = getFilteredItems(priceList);
        tableBody.innerHTML = filteredItems.map(item => {
            const customPrice = hasCustomPrice(priceList, item.sku);
            const listPrice = getListPrice(priceList, item.sku);
            const difference = getPriceDifference(item, priceList);
            const differenceClass = difference === null || difference === 0
                ? ''
                : difference > 0 ? 'increase' : 'decrease';
            const differenceText = difference === null
                ? '—'
                : (difference > 0 ? '+' : difference < 0 ? '−' : '') +
                    window.AppUtils.formatWholeRsd(Math.abs(difference));
            const subtitle = item.parentName
                ? '<span class="price-item-subtitle">Variant of ' +
                    escapeHTML(item.parentName) + '</span>'
                : item.productStatus === 'Inactive'
                    ? '<span class="price-item-subtitle">Inactive product</span>'
                    : '';

            return '<tr>' +
                '<td><span class="price-item-name">' + escapeHTML(item.name) +
                    subtitle + '</span></td>' +
                '<td><span class="price-item-sku">' + escapeHTML(item.sku) + '</span></td>' +
                '<td><span class="price-value">' + window.AppUtils.formatWholeRsd(item.basePrice) + '</span></td>' +
                '<td><span class="price-value current">' + window.AppUtils.formatWholeRsd(listPrice) + '</span></td>' +
                '<td><span class="price-difference ' + differenceClass + '">' +
                    differenceText + '</span></td>' +
                '<td><span class="price-type-badge ' +
                    (customPrice ? 'custom' : '') + '">' +
                    (customPrice ? 'Custom price' : 'Base price') + '</span></td>' +
                '<td class="price-item-actions">' +
                    '<button type="button" data-action="edit-price" data-sku="' +
                        escapeHTML(item.sku) + '">Edit</button>' +
                    (customPrice
                        ? '<button type="button" class="reset-price-action" data-action="reset-price" data-sku="' +
                            escapeHTML(item.sku) + '">Use base</button>'
                        : '') +
                '</td>' +
            '</tr>';
        }).join('');

        const resultCount = filteredItems.length;
        document.getElementById('priceItemResultCount').textContent =
            resultCount + (resultCount === 1 ? ' item' : ' items');
        document.getElementById('priceItemsEmpty').hidden = resultCount > 0;
        document.getElementById('priceItemsTable').hidden = resultCount === 0;

        document.getElementById('priceListSkuCount').textContent = items.length;
        document.getElementById('priceListOverrideCount').textContent =
            getOverrideCount(priceList);
    }

    function renderPriceListDetails() {
        const priceList = getSelectedPriceList();
        const hasSelection = Boolean(priceList);

        noListSelected.hidden = hasSelection;
        detailContent.hidden = !hasSelection;

        if (!priceList) return;

        document.getElementById('priceListTitle').textContent = priceList.name;
        document.getElementById('priceListSubtitle').textContent =
            priceList.scope + ' · Prices in RSD';
        document.getElementById('defaultListBadge').hidden = !priceList.is_default;

        const statusElement = document.getElementById('priceListStatus');
        statusElement.textContent = priceList.status;
        statusElement.classList.toggle('inactive', priceList.status !== 'Active');

        document.getElementById('togglePriceListStatusButton').textContent =
            priceList.status === 'Active' ? 'Deactivate' : 'Activate';
        document.getElementById('setDefaultPriceListButton').hidden =
            priceList.is_default;
        document.getElementById('setDefaultPriceListButton').disabled =
            priceList.status !== 'Active';

        renderPriceItems();
    }

    function renderPage() {
        renderPriceListCollection();
        renderPriceListDetails();
    }

    function openPriceListModal(priceListId = null) {
        priceListForm.reset();
        priceListFormError.hidden = true;
        priceListFormError.textContent = '';

        const editId = document.getElementById('priceListEditId');
        const nameInput = document.getElementById('priceListName');
        const scopeInput = document.getElementById('priceListScope');
        const statusInput = document.getElementById('priceListFormStatus');
        const defaultInput = document.getElementById('priceListFormDefault');
        const title = document.getElementById('priceListModalTitle');
        const saveButton = document.getElementById('savePriceListButton');
        const existing = priceListId
            ? priceLists.find(priceList => priceList.id === priceListId)
            : null;

        editId.value = existing ? existing.id : '';
        title.textContent = existing ? 'Edit price list' : 'Create price list';
        saveButton.textContent = existing ? 'Save changes' : 'Create price list';

        if (existing) {
            nameInput.value = existing.name;
            scopeInput.value = existing.scope;
            statusInput.value = existing.status;
            defaultInput.checked = existing.is_default;
        } else {
            statusInput.value = 'Active';
            defaultInput.checked = false;
        }

        openModal(priceListModal, '#priceListName');
    }

    function savePriceList(event) {
        event.preventDefault();
        priceListFormError.hidden = true;
        priceListFormError.textContent = '';

        const editId = document.getElementById('priceListEditId').value;
        const name = document.getElementById('priceListName').value.trim();
        const scope = document.getElementById('priceListScope').value;
        const status = document.getElementById('priceListFormStatus').value;
        const isDefault = document.getElementById('priceListFormDefault').checked;
        const existing = editId
            ? priceLists.find(priceList => priceList.id === editId)
            : null;

        const duplicateName = priceLists.some(priceList =>
            priceList.name.toLowerCase() === name.toLowerCase() &&
            priceList.id !== editId
        );

        if (!name || duplicateName) {
            priceListFormError.textContent = duplicateName
                ? 'A price list with this name already exists.'
                : 'Enter a name for this price list.';
            priceListFormError.hidden = false;
            return;
        }

        if (isDefault && status !== 'Active') {
            priceListFormError.textContent =
                'The default price list must be active.';
            priceListFormError.hidden = false;
            return;
        }

        if (existing && existing.is_default && !isDefault) {
            priceListFormError.textContent =
                'Set another price list as default before removing this default setting.';
            priceListFormError.hidden = false;
            return;
        }

        if (isDefault) {
            priceLists.forEach(priceList => {
                priceList.is_default = false;
            });
        }

        if (existing) {
            existing.name = name;
            existing.scope = scope;
            existing.status = status;
            existing.is_default = isDefault;
        } else {
            const priceList = {
                id: 'PL-' + String(priceListIdSequence++).padStart(3, '0'),
                name,
                scope,
                status,
                is_default: isDefault,
                overrides: {}
            };
            priceLists.push(priceList);
            selectedPriceListId = priceList.id;
            listSearch.value = '';
        }

        closeModal(priceListModal, false);
        renderPage();
        const focusTarget = document.getElementById('editPriceListButton') ||
            document.getElementById('createPriceListButton');
        focusTarget.focus();
    }

    function getUniqueCopyName(name) {
        const baseName = 'Copy of ' + name;
        let candidate = baseName;
        let suffix = 2;

        while (priceLists.some(priceList =>
            priceList.name.toLowerCase() === candidate.toLowerCase()
        )) {
            candidate = baseName + ' (' + suffix + ')';
            suffix += 1;
        }

        return candidate;
    }

    function duplicateSelectedPriceList() {
        const selected = getSelectedPriceList();
        if (!selected) return;

        const copy = {
            ...selected,
            id: 'PL-' + String(priceListIdSequence++).padStart(3, '0'),
            name: getUniqueCopyName(selected.name),
            status: 'Active',
            is_default: false,
            overrides: { ...selected.overrides }
        };

        priceLists.push(copy);
        selectedPriceListId = copy.id;
        listSearch.value = '';
        renderPage();
    }

    function setDefaultPriceList() {
        const selected = getSelectedPriceList();
        if (!selected || selected.is_default || selected.status !== 'Active') return;

        const currentDefault = priceLists.find(priceList => priceList.is_default);
        const message = currentDefault
            ? 'Set "' + selected.name + '" as the default price list? ' +
                currentDefault.name + ' will no longer be the default.'
            : 'Set "' + selected.name + '" as the default price list.';

        if (!window.confirm(message)) return;

        priceLists.forEach(priceList => {
            priceList.is_default = priceList.id === selected.id;
        });
        renderPage();
        document.getElementById('editPriceListButton').focus();
    }

    function toggleSelectedPriceListStatus() {
        const selected = getSelectedPriceList();
        if (!selected) return;

        if (selected.is_default && selected.status === 'Active') {
            window.alert('Set another price list as default before deactivating this one.');
            return;
        }

        selected.status = selected.status === 'Active' ? 'Inactive' : 'Active';
        renderPage();
        document.getElementById('togglePriceListStatusButton').focus();
    }

    function populateItemPriceOptions() {
        const select = document.getElementById('itemPriceSku');
        select.innerHTML = items
            .slice()
            .sort((a, b) => a.name.localeCompare(b.name))
            .map(item => '<option value="' + escapeHTML(item.sku) + '">' +
                escapeHTML(item.name) + ' · ' + escapeHTML(item.sku) +
                '</option>')
            .join('');
    }

    function updateBasePriceReference() {
        const sku = document.getElementById('itemPriceSku').value;
        const item = items.find(entry => entry.sku === sku);
        const selectedList = getSelectedPriceList();
        if (!item || !selectedList) return;

        document.getElementById('itemBasePrice').textContent =
            window.AppUtils.formatWholeRsd(item.basePrice);

        const currentPrice = getListPrice(selectedList, item.sku);
        document.getElementById('itemPriceValue').value = currentPrice;
        document.getElementById('itemPriceModalSubtitle').textContent =
            item.parentName
                ? item.name + ' · ' + item.parentName
                : item.name;
    }

    function openItemPriceModal(sku) {
        const priceList = getSelectedPriceList();
        if (!priceList) return;

        editingSku = sku || null;
        itemPriceForm.reset();
        itemPriceFormError.hidden = true;
        itemPriceFormError.textContent = '';
        populateItemPriceOptions();

        const select = document.getElementById('itemPriceSku');
        document.getElementById('itemPriceModalTitle').textContent =
            editingSku ? 'Edit item price' : 'Set item price';
        if (editingSku) select.value = editingSku;

        updateBasePriceReference();
        openModal(itemPriceModal, '#itemPriceSku');

        if (editingSku) {
            document.getElementById('itemPriceValue').value =
                getListPrice(priceList, editingSku);
        }
    }

    function saveItemPrice(event) {
        event.preventDefault();
        itemPriceFormError.hidden = true;
        itemPriceFormError.textContent = '';

        const priceList = getSelectedPriceList();
        const sku = document.getElementById('itemPriceSku').value;
        const item = items.find(entry => entry.sku === sku);
        const value = Number(document.getElementById('itemPriceValue').value);

        if (!priceList || !item || !Number.isInteger(value) || value < 0) {
            itemPriceFormError.textContent =
                'Choose an item and enter a whole price of zero or more.';
            itemPriceFormError.hidden = false;
            return;
        }

        if (value === item.basePrice) {
            delete priceList.overrides[sku];
        } else {
            priceList.overrides[sku] = value;
        }

        editingSku = sku;
        closeModal(itemPriceModal, false);
        renderPage();

        const actionButton = Array.from(
            document.querySelectorAll('#priceItemsTableBody [data-action="edit-price"]')
        ).find(button => button.dataset.sku === editingSku);
        (actionButton || document.getElementById('createPriceListButton')).focus();
    }

    function openModal(modal, focusSelector) {
        if (modal === priceListModal) {
            priceListModalReturnFocus = document.activeElement;
        } else {
            itemPriceModalReturnFocus = document.activeElement;
        }

        modal.hidden = false;
        document.body.classList.add('price-modal-open');

        const focusTarget = modal.querySelector(focusSelector);
        if (focusTarget) focusTarget.focus();
    }

    function closeModal(modal, restoreFocus = true) {
        modal.hidden = true;
        if (priceListModal.hidden && itemPriceModal.hidden) {
            document.body.classList.remove('price-modal-open');
        }

        const returnTarget = modal === priceListModal
            ? priceListModalReturnFocus
            : itemPriceModalReturnFocus;

        if (restoreFocus && returnTarget && returnTarget.isConnected) {
            returnTarget.focus();
        }
    }

    function trapModalFocus(event) {
        const activeModal = !priceListModal.hidden
            ? priceListModal
            : !itemPriceModal.hidden
                ? itemPriceModal
                : null;

        if (!activeModal || event.key !== 'Tab') return;

        const focusable = Array.from(activeModal.querySelectorAll(
            'button:not([disabled]), input:not([disabled]), select:not([disabled])'
        )).filter(element => !element.hidden);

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

    listCollection.addEventListener('click', event => {
        const button = event.target.closest('[data-action="select-list"]');
        if (!button) return;

        selectedPriceListId = button.dataset.id;
        renderPage();
        const selectedButton = Array.from(
            listCollection.querySelectorAll('[data-action="select-list"]')
        ).find(entry => entry.dataset.id === selectedPriceListId);
        if (selectedButton) selectedButton.focus();
    });

    tableBody.addEventListener('click', event => {
        const button = event.target.closest('[data-action]');
        if (!button) return;

        const sku = button.dataset.sku;
        const priceList = getSelectedPriceList();
        if (!priceList) return;

        if (button.dataset.action === 'edit-price') {
            openItemPriceModal(sku);
        } else if (button.dataset.action === 'reset-price') {
            delete priceList.overrides[sku];
            renderPage();
            const editButton = Array.from(
                document.querySelectorAll('#priceItemsTableBody [data-action="edit-price"]')
            ).find(entry => entry.dataset.sku === sku);
            (editButton || document.getElementById('editPriceListButton')).focus();
        }
    });

    listSearch.addEventListener('input', renderPriceListCollection);
    document.getElementById('priceItemSearch').addEventListener('input', renderPriceItems);
    document.getElementById('priceCategoryFilter').addEventListener('change', renderPriceItems);
    document.getElementById('priceTypeFilter').addEventListener('change', renderPriceItems);
    document.getElementById('priceSort').addEventListener('change', renderPriceItems);

    document.getElementById('createPriceListButton')
        .addEventListener('click', () => openPriceListModal());
    document.getElementById('emptyCreatePriceList')
        .addEventListener('click', () => openPriceListModal());
    document.getElementById('editPriceListButton')
        .addEventListener('click', () => {
            const selected = getSelectedPriceList();
            if (selected) openPriceListModal(selected.id);
        });
    document.getElementById('duplicatePriceListButton')
        .addEventListener('click', duplicateSelectedPriceList);
    document.getElementById('setDefaultPriceListButton')
        .addEventListener('click', setDefaultPriceList);
    document.getElementById('togglePriceListStatusButton')
        .addEventListener('click', toggleSelectedPriceListStatus);

    document.getElementById('itemPriceSku')
        .addEventListener('change', updateBasePriceReference);

    document.getElementById('resetPriceItemFilters')
        .addEventListener('click', () => {
            document.getElementById('priceItemSearch').value = '';
            document.getElementById('priceCategoryFilter').value = '';
            document.getElementById('priceTypeFilter').value = 'all';
            document.getElementById('priceSort').value = 'name-asc';
            renderPriceItems();
        });

    priceListForm.addEventListener('submit', savePriceList);
    itemPriceForm.addEventListener('submit', saveItemPrice);

    document.querySelectorAll('[data-close-modal]').forEach(button => {
        button.addEventListener('click', () => {
            const modal = document.getElementById(button.dataset.closeModal);
            if (modal) closeModal(modal);
        });
    });

    [priceListModal, itemPriceModal].forEach(modal => {
        modal.addEventListener('click', event => {
            if (event.target === modal) closeModal(modal);
        });
    });

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            if (!priceListModal.hidden) closeModal(priceListModal);
            else if (!itemPriceModal.hidden) closeModal(itemPriceModal);
        }
        trapModalFocus(event);
    });

    renderPage();
});
