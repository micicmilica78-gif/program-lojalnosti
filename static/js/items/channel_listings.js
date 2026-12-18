document.addEventListener('DOMContentLoaded', () => {
    const channelListings = (Array.isArray(window.INITIAL_CHANNEL_LISTINGS)
        ? window.INITIAL_CHANNEL_LISTINGS
        : []).map(listing => ({ ...listing }));
    const products = Array.isArray(window.CHANNEL_PRODUCTS) ? window.CHANNEL_PRODUCTS : [];
    const variants = Array.isArray(window.CHANNEL_VARIANTS) ? window.CHANNEL_VARIANTS : [];
    const priceLists = (Array.isArray(window.CHANNEL_PRICE_LISTS)
        ? window.CHANNEL_PRICE_LISTS
        : []).map(priceList => ({
            ...priceList,
            overrides: { ...(priceList.overrides || {}) }
        }));
    const escapeHTML = window.AppUtils.escapeHTML;
    const productMap = new Map(products.map(product => [Number(product.id), product]));
    const priceListsUrl = window.PRICE_LISTS_URL || '#';

    const table = document.getElementById('channelListingsTable');
    const tableBody = document.getElementById('channelListingsTableBody');
    const emptyState = document.getElementById('channelListingsEmptyState');
    const modalOverlay = document.getElementById('channelListingModalOverlay');
    const form = document.getElementById('channelListingForm');
    const formError = document.getElementById('channelListingFormError');
    const productSelect = document.getElementById('channelListingProduct');
    const channelSelect = document.getElementById('channelListingChannel');
    const statusSelect = document.getElementById('channelListingStatus');
    const searchInput = document.getElementById('channelListingSearch');
    const channelFilter = document.getElementById('channelListingChannelFilter');
    const statusFilter = document.getElementById('channelListingStatusFilter');
    const categoryFilter = document.getElementById('channelListingCategoryFilter');
    const modalTitle = document.getElementById('channelListingModalTitle');

    let modalReturnFocus = null;
    let idSequence = channelListings.length + 1;

    function getPriceList(channel) {
        if (channel === 'Online Store') {
            return priceLists.find(priceList =>
                priceList.name === 'Online Store' || priceList.scope === 'E-commerce'
            ) || null;
        }
        return priceLists.find(priceList => priceList.is_default) ||
            priceLists.find(priceList => priceList.scope === 'Retail stores') || null;
    }

    function getChannelPrice(product, channel) {
        if (!product) return { listName: 'No linked price list', value: '—', context: '' };

        const priceList = getPriceList(channel);
        const productVariants = variants.filter(variant =>
            Number(variant.product_id) === Number(product.id)
        );
        const priceEntries = productVariants.length > 0 ? productVariants : [product];
        const effectivePrices = priceEntries.map(entry => {
            const sku = entry.sku;
            const hasOverride = priceList && sku &&
                Object.prototype.hasOwnProperty.call(priceList.overrides, sku);
            return hasOverride
                ? Number(priceList.overrides[sku]) || 0
                : Number(entry.price) || 0;
        });
        const lowestPrice = Math.min(...effectivePrices);
        const highestPrice = Math.max(...effectivePrices);
        const varies = effectivePrices.length > 1 && lowestPrice !== highestPrice;

        return {
            listName: priceList ? priceList.name : 'No linked price list',
            value: varies ? `From ${window.AppUtils.formatWholeRsd(lowestPrice)}` : window.AppUtils.formatWholeRsd(lowestPrice),
            context: varies ? `Lowest of ${effectivePrices.length} variant prices` : ''
        };
    }

    function getAvailability(product) {
        if (!product || product.status === 'Inactive') {
            return { label: 'Inactive item', className: 'inactive' };
        }
        if (Number(product.stock) <= 0) {
            return { label: 'Out of stock', className: 'out-of-stock' };
        }
        return { label: 'In stock', className: 'in-stock' };
    }

    function renderStatistics() {
        document.getElementById('totalChannelListings').textContent = channelListings.length;
        document.getElementById('retailChannelListings').textContent =
            channelListings.filter(listing => listing.channel === 'Retail Store').length;
        document.getElementById('onlineChannelListings').textContent =
            channelListings.filter(listing => listing.channel === 'Online Store').length;
        document.getElementById('channelListingsNeedsReview').textContent =
            channelListings.filter(listing => listing.status === 'Draft').length;
    }

    function getFilteredListings() {
        const query = searchInput.value.trim().toLowerCase();

        return channelListings.filter(listing => {
            const product = productMap.get(Number(listing.product_id));
            if (!product) return false;

            const searchable = [
                product.name,
                product.sku,
                product.brand,
                product.category,
                listing.channel,
                listing.status
            ].join(' ').toLowerCase();

            return searchable.includes(query) &&
                (channelFilter.value === 'all' || listing.channel === channelFilter.value) &&
                (statusFilter.value === 'all' || listing.status === statusFilter.value) &&
                (categoryFilter.value === 'all' || product.category === categoryFilter.value);
        });
    }

    function renderListings() {
        const filteredListings = getFilteredListings();

        tableBody.innerHTML = filteredListings.map(listing => {
            const product = productMap.get(Number(listing.product_id));
            const priceInfo = getChannelPrice(product, listing.channel);
            const availability = getAvailability(product);
            const statusClass = listing.status.toLowerCase();

            return `<tr>
                <td>
                    <span class="channel-product-name">${escapeHTML(product.name)}</span>
                    <span class="channel-product-meta">${escapeHTML(product.sku)} · ${escapeHTML(product.brand)}</span>
                </td>
                <td><span class="channel-name-tag">${escapeHTML(listing.channel)}</span></td>
                <td><span class="channel-listing-status ${statusClass}">${escapeHTML(listing.status)}</span></td>
                <td><a class="channel-price-list-link" href="${escapeHTML(priceListsUrl)}">${escapeHTML(priceInfo.listName)}</a></td>
                <td>
                    <span class="channel-price-value">${escapeHTML(priceInfo.value)}</span>
                    ${priceInfo.context ? `<span class="channel-price-context">${escapeHTML(priceInfo.context)}</span>` : ''}
                </td>
                <td><span class="channel-availability-status ${availability.className}">${escapeHTML(availability.label)}</span></td>
                <td>
                    <div class="channel-listing-actions">
                        <button type="button" data-action="edit" data-id="${escapeHTML(listing.id)}" aria-label="Edit ${escapeHTML(product.name)} in ${escapeHTML(listing.channel)}">Edit</button>
                        <button type="button" class="remove-listing-button" data-action="remove" data-id="${escapeHTML(listing.id)}" aria-label="Remove ${escapeHTML(product.name)} from ${escapeHTML(listing.channel)}">Remove</button>
                    </div>
                </td>
            </tr>`;
        }).join('');

        const count = filteredListings.length;
        document.getElementById('channelListingsResultCount').textContent =
            `${count} ${count === 1 ? 'listing' : 'listings'}`;
        table.hidden = count === 0;
        emptyState.hidden = count > 0;
        renderStatistics();
    }

    function clearFormError() {
        formError.hidden = true;
        formError.textContent = '';
    }

    function updateProductOptions() {
        const editingId = document.getElementById('channelListingId').value;
        const channel = channelSelect.value;
        let availableOption = null;

        Array.from(productSelect.options).forEach(option => {
            if (!option.value) return;
            const duplicate = channelListings.some(listing =>
                listing.id !== editingId &&
                String(listing.product_id) === option.value &&
                listing.channel === channel
            );
            option.disabled = !editingId && duplicate;
            if (!option.disabled && !availableOption) availableOption = option;
        });

        const selectedOption = productSelect.selectedOptions[0];
        if (!selectedOption || !selectedOption.value || selectedOption.disabled) {
            productSelect.value = availableOption ? availableOption.value : '';
        }

        updatePriceSummary();
    }

    function updatePriceSummary() {
        const product = productMap.get(Number(productSelect.value));
        const priceInfo = getChannelPrice(product, channelSelect.value);
        document.getElementById('channelListingPriceListName').textContent = priceInfo.listName;
        document.getElementById('channelListingPriceValue').textContent = priceInfo.value;
    }

    function openModal(listing = null, trigger = document.getElementById('addChannelListingButton')) {
        modalReturnFocus = trigger;
        form.reset();
        document.getElementById('channelListingId').value = listing ? listing.id : '';
        productSelect.disabled = Boolean(listing);
        channelSelect.disabled = Boolean(listing);
        channelSelect.value = listing ? listing.channel : 'Retail Store';
        statusSelect.value = listing ? listing.status : 'Draft';
        modalTitle.textContent = listing ? 'Edit listing' : 'Add listing';
        clearFormError();

        if (listing) {
            productSelect.value = String(listing.product_id);
        } else {
            productSelect.value = '';
            updateProductOptions();
        }

        updatePriceSummary();
        modalOverlay.hidden = false;
        document.body.classList.add('channel-listing-modal-open');
        (listing ? statusSelect : productSelect).focus();
    }

    function closeModal() {
        modalOverlay.hidden = true;
        document.body.classList.remove('channel-listing-modal-open');
        productSelect.disabled = false;
        channelSelect.disabled = false;
        clearFormError();
        if (modalReturnFocus && typeof modalReturnFocus.focus === 'function') {
            modalReturnFocus.focus();
        }
    }

    function validateForm() {
        const productId = productSelect.value;
        const channel = channelSelect.value;
        const editingId = document.getElementById('channelListingId').value;

        if (!productId) return 'Select a product.';
        if (!channel) return 'Select a sales channel.';
        const alreadyListed = channelListings.some(listing =>
            listing.id !== editingId &&
            String(listing.product_id) === productId &&
            listing.channel === channel
        );
        if (alreadyListed) return 'This product already has a listing in that channel.';
        return '';
    }

    function saveListing(event) {
        event.preventDefault();
        const validationMessage = validateForm();
        if (validationMessage) {
            formError.textContent = validationMessage;
            formError.hidden = false;
            return;
        }

        const id = document.getElementById('channelListingId').value;
        const record = {
            id: id || `CL-${String(idSequence++).padStart(3, '0')}`,
            product_id: Number(productSelect.value),
            channel: channelSelect.value,
            status: statusSelect.value
        };
        const index = channelListings.findIndex(listing => listing.id === id);

        if (index >= 0) {
            channelListings[index] = record;
        } else {
            channelListings.unshift(record);
        }

        closeModal();
        renderListings();
    }

    document.getElementById('addChannelListingButton').addEventListener('click', event => {
        openModal(null, event.currentTarget);
    });

    document.querySelectorAll('[data-close-channel-modal]').forEach(button => {
        button.addEventListener('click', closeModal);
    });

    modalOverlay.addEventListener('click', event => {
        if (event.target === modalOverlay) closeModal();
    });

    modalOverlay.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            event.preventDefault();
            closeModal();
            return;
        }

        if (event.key !== 'Tab') return;
        const focusable = Array.from(modalOverlay.querySelectorAll(
            'button:not([disabled]), input:not([disabled]), select:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])'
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
    });

    productSelect.addEventListener('change', updatePriceSummary);
    channelSelect.addEventListener('change', updateProductOptions);
    form.addEventListener('submit', saveListing);
    [searchInput, channelFilter, statusFilter, categoryFilter].forEach(control => {
        control.addEventListener(control === searchInput ? 'input' : 'change', renderListings);
    });

    document.getElementById('clearChannelListingFilters').addEventListener('click', () => {
        searchInput.value = '';
        channelFilter.value = 'all';
        statusFilter.value = 'all';
        categoryFilter.value = 'all';
        renderListings();
    });

    tableBody.addEventListener('click', event => {
        const button = event.target.closest('[data-action]');
        if (!button) return;

        const listing = channelListings.find(entry => entry.id === button.dataset.id);
        if (!listing) return;

        if (button.dataset.action === 'edit') {
            openModal(listing, button);
        } else if (button.dataset.action === 'remove') {
            const product = productMap.get(Number(listing.product_id));
            const productName = product ? product.name : 'this product';
            if (!window.confirm(`Remove "${productName}" from ${listing.channel}?`)) return;
            const index = channelListings.findIndex(entry => entry.id === listing.id);
            channelListings.splice(index, 1);
            renderListings();
        }
    });

    renderListings();
});
