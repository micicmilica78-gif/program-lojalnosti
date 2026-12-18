document.addEventListener('DOMContentLoaded', () => {
    const discounts = (Array.isArray(window.INITIAL_DISCOUNTS)
        ? window.INITIAL_DISCOUNTS
        : []).map(discount => ({
            ...discount,
            targets: [...(discount.targets || [])],
            channels: [...(discount.channels || [])]
        }));
    const categories = Array.isArray(window.DISCOUNT_CATEGORIES)
        ? window.DISCOUNT_CATEGORIES
        : [];
    const products = Array.isArray(window.DISCOUNT_PRODUCTS)
        ? window.DISCOUNT_PRODUCTS
        : [];
    const escapeHTML = window.AppUtils.escapeHTML;
    const categoryMap = new Map(categories.map(category => [String(category.id), category.name]));
    const productMap = new Map(products.map(product => [String(product.id), product.name]));

    const tableBody = document.getElementById('discountsTableBody');
    const table = document.getElementById('discountsTable');
    const emptyState = document.getElementById('discountsEmptyState');
    const modalOverlay = document.getElementById('discountModalOverlay');
    const form = document.getElementById('discountForm');
    const formError = document.getElementById('discountFormError');
    const discountName = document.getElementById('discountName');
    const discountType = document.getElementById('discountType');
    const discountValue = document.getElementById('discountValue');
    const discountScope = document.getElementById('discountScope');
    const categoryTargets = document.getElementById('discountCategoryTargets');
    const productTargets = document.getElementById('discountProductTargets');
    const startDate = document.getElementById('discountStartDate');
    const endDate = document.getElementById('discountEndDate');
    const statusSelect = document.getElementById('discountStatus');
    const valueUnit = document.getElementById('discountValueUnit');
    const valueHint = document.getElementById('discountValueHint');
    const modalTitle = document.getElementById('discountModalTitle');
    const searchInput = document.getElementById('discountSearch');
    const statusFilter = document.getElementById('discountStatusFilter');
    const typeFilter = document.getElementById('discountTypeFilter');
    const channelFilter = document.getElementById('discountChannelFilter');

    let modalReturnFocus = null;
    let idSequence = discounts.length + 1;

    function localDate(value) {
        return value ? new Date(`${value}T00:00:00`) : null;
    }

    function todayAtMidnight() {
        const today = localDate(window.DEMO_DAY);
        today.setHours(0, 0, 0, 0);
        return today;
    }

    function getDisplayStatus(discount) {
        if (discount.status === 'Draft') return 'Draft';

        const today = todayAtMidnight();
        const start = localDate(discount.start_date);
        const end = localDate(discount.end_date);

        if (start && start > today) return 'Scheduled';
        if (end && end < today) return 'Ended';
        return 'Active';
    }

    function formatDiscountValue(discount) {
        if (discount.type === 'Percentage') {
            return `${new Intl.NumberFormat('en', { maximumFractionDigits: 2 }).format(Number(discount.value) || 0)}%`;
        }
        return window.AppUtils.formatWholeRsd(discount.value);
    }

    function formatDate(value) {
        const date = localDate(value);
        if (!date || Number.isNaN(date.getTime())) return '';
        return new Intl.DateTimeFormat('en-GB', {
            day: 'numeric',
            month: 'short',
            year: 'numeric'
        }).format(date);
    }

    function getSchedule(discount) {
        const start = formatDate(discount.start_date);
        const end = formatDate(discount.end_date);
        if (start && end) return `${start} – ${end}`;
        if (start) return `From ${start}`;
        if (end) return `Until ${end}`;
        return 'No dates set';
    }

    function getTargetLabel(discount) {
        if (discount.scope === 'all') return 'All products';

        const sourceMap = discount.scope === 'categories' ? categoryMap : productMap;
        const names = (discount.targets || [])
            .map(target => sourceMap.get(String(target)))
            .filter(Boolean);

        if (names.length === 0) return 'No selection';
        if (names.length === 1) return names[0];
        return `${names[0]} + ${names.length - 1} more`;
    }

    function renderStatistics() {
        const statuses = discounts.map(getDisplayStatus);
        document.getElementById('totalDiscounts').textContent = discounts.length;
        document.getElementById('activeDiscounts').textContent = statuses.filter(status => status === 'Active').length;
        document.getElementById('scheduledDiscounts').textContent = statuses.filter(status => status === 'Scheduled').length;
        document.getElementById('draftDiscounts').textContent = statuses.filter(status => status === 'Draft').length;
    }

    function getFilteredDiscounts() {
        const query = searchInput.value.trim().toLowerCase();
        const selectedStatus = statusFilter.value;
        const selectedType = typeFilter.value;
        const selectedChannel = channelFilter.value;

        return discounts.filter(discount => {
            const targetLabel = getTargetLabel(discount);
            const searchable = [
                discount.name,
                discount.id,
                discount.type,
                discount.status,
                targetLabel,
                ...(discount.channels || [])
            ].join(' ').toLowerCase();

            return searchable.includes(query) &&
                (selectedStatus === 'all' || getDisplayStatus(discount) === selectedStatus) &&
                (selectedType === 'all' || discount.type === selectedType) &&
                (selectedChannel === 'all' || (discount.channels || []).includes(selectedChannel));
        });
    }

    function renderDiscounts() {
        const filteredDiscounts = getFilteredDiscounts();

        tableBody.innerHTML = filteredDiscounts.map(discount => {
            const displayStatus = getDisplayStatus(discount);
            const statusClass = displayStatus.toLowerCase();
            const channels = (discount.channels || []).map(channel =>
                `<span class="discount-channel-tag">${escapeHTML(channel)}</span>`
            ).join('');

            return `<tr>
                <td>
                    <span class="discount-name">${escapeHTML(discount.name)}</span>
                    <span class="discount-id">${escapeHTML(discount.id)}</span>
                </td>
                <td>${escapeHTML(discount.type)}</td>
                <td><span class="discount-value">${escapeHTML(formatDiscountValue(discount))}</span></td>
                <td>${escapeHTML(getTargetLabel(discount))}</td>
                <td><span class="discount-channel-list">${channels}</span></td>
                <td><span class="discount-schedule">${escapeHTML(getSchedule(discount))}</span></td>
                <td><span class="discount-status ${statusClass}">${escapeHTML(displayStatus)}</span></td>
                <td>
                    <div class="discount-row-actions">
                        <button type="button" data-action="edit" data-id="${escapeHTML(discount.id)}" aria-label="Edit ${escapeHTML(discount.name)}">Edit</button>
                        <button type="button" class="delete-discount-button" data-action="delete" data-id="${escapeHTML(discount.id)}" aria-label="Delete ${escapeHTML(discount.name)}">Delete</button>
                    </div>
                </td>
            </tr>`;
        }).join('');

        const count = filteredDiscounts.length;
        document.getElementById('discountResultCount').textContent =
            `${count} ${count === 1 ? 'discount' : 'discounts'}`;
        table.hidden = count === 0;
        emptyState.hidden = count > 0;
        renderStatistics();
    }

    function setSelectedOptions(select, values) {
        const selected = new Set((values || []).map(String));
        Array.from(select.options).forEach(option => {
            option.selected = selected.has(option.value);
        });
    }

    function selectedValues(select) {
        return Array.from(select.selectedOptions).map(option => option.value);
    }

    function syncTargetFields() {
        document.getElementById('categoryTargetField').hidden = discountScope.value !== 'categories';
        document.getElementById('productTargetField').hidden = discountScope.value !== 'products';
    }

    function syncValueUnit() {
        const percentage = discountType.value === 'Percentage';
        valueUnit.textContent = percentage ? '%' : 'RSD';
        discountValue.step = percentage ? '0.01' : '1';
        discountValue.min = percentage ? '0.01' : '1';
        discountValue.max = percentage ? '100' : '';
        valueHint.textContent = percentage
            ? 'Enter a value from 0.01 to 100.'
            : 'Enter a positive amount in RSD.';
    }

    function clearFormError() {
        formError.hidden = true;
        formError.textContent = '';
    }

    function openModal(discount = null, trigger = document.getElementById('createDiscountButton')) {
        modalReturnFocus = trigger;
        form.reset();
        document.getElementById('discountId').value = discount ? discount.id : '';
        discountScope.value = discount ? discount.scope : 'all';
        statusSelect.value = 'Draft';
        discountType.value = discount ? discount.type : 'Percentage';
        discountValue.value = discount ? discount.value : '';
        discountName.value = discount ? discount.name : '';
        startDate.value = discount ? discount.start_date : '';
        endDate.value = discount ? discount.end_date : '';

        document.querySelectorAll('input[name="discountChannels"]').forEach(input => {
            input.checked = discount
                ? (discount.channels || []).includes(input.value)
                : input.value === 'Retail Store';
        });

        setSelectedOptions(categoryTargets, discount && discount.scope === 'categories' ? discount.targets : []);
        setSelectedOptions(productTargets, discount && discount.scope === 'products' ? discount.targets : []);
        modalTitle.textContent = discount ? 'Edit discount' : 'Create discount';
        clearFormError();
        syncTargetFields();
        syncValueUnit();
        modalOverlay.hidden = false;
        document.body.classList.add('discount-modal-open');
        discountName.focus({ preventScroll: true });
    }

    function closeModal() {
        modalOverlay.hidden = true;
        document.body.classList.remove('discount-modal-open');
        clearFormError();
        if (modalReturnFocus && typeof modalReturnFocus.focus === 'function') {
            modalReturnFocus.focus({ preventScroll: true });
        }
    }

    function validateForm() {
        const name = discountName.value.trim();
        const value = Number(discountValue.value);
        const channels = Array.from(document.querySelectorAll('input[name="discountChannels"]:checked'))
            .map(input => input.value);
        const targets = discountScope.value === 'categories'
            ? selectedValues(categoryTargets)
            : discountScope.value === 'products'
                ? selectedValues(productTargets)
                : [];

        if (!name) return 'Enter a discount name.';
        if (!Number.isFinite(value) || value <= 0) return 'Enter a discount value greater than zero.';
        if (discountType.value === 'Percentage' && value > 100) return 'Percentage discounts cannot exceed 100.';
        if (discountType.value === 'Fixed amount' && !Number.isInteger(value)) return 'Enter a whole RSD amount.';
        if (discountScope.value !== 'all' && targets.length === 0) return 'Select at least one category or product.';
        if (channels.length === 0) return 'Select at least one sales channel.';
        if (startDate.value && endDate.value && endDate.value < startDate.value) {
            return 'The end date must be the same as or later than the start date.';
        }
        return '';
    }

    function saveDiscount(event) {
        event.preventDefault();
        const validationMessage = validateForm();
        if (validationMessage) {
            formError.textContent = validationMessage;
            formError.hidden = false;
            return;
        }

        const id = document.getElementById('discountId').value;
        const targets = discountScope.value === 'categories'
            ? selectedValues(categoryTargets)
            : discountScope.value === 'products'
                ? selectedValues(productTargets)
                : [];
        submitPrice({ref:id, reason:discountName.value.trim(), type:discountType.value,
            value:discountValue.value, scope:discountScope.value, start:startDate.value,
            end:endDate.value, targets});
    }

    function submitPrice(values) {
        for (const [name, field] of Object.entries(values)) {
            for (const value of Array.isArray(field) ? field : [field]) {
                const input = document.createElement('input');
                Object.assign(input, {type:'hidden', name, value});
                form.append(input);
            }
        }
        form.submit();
    }

    document.getElementById('createDiscountButton').addEventListener('click', event => {
        openModal(null, event.currentTarget);
    });

    document.querySelectorAll('[data-close-discount-modal]').forEach(button => {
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
            'button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )).filter(element => !element.closest('[hidden]'));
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

    form.addEventListener('submit', saveDiscount);
    discountScope.addEventListener('change', syncTargetFields);
    discountType.addEventListener('change', syncValueUnit);
    [searchInput, statusFilter, typeFilter, channelFilter].forEach(control => {
        control.addEventListener(control === searchInput ? 'input' : 'change', renderDiscounts);
    });

    document.getElementById('clearDiscountFilters').addEventListener('click', () => {
        searchInput.value = '';
        statusFilter.value = 'all';
        typeFilter.value = 'all';
        channelFilter.value = 'all';
        renderDiscounts();
    });

    tableBody.addEventListener('click', event => {
        const button = event.target.closest('[data-action]');
        if (!button) return;

        const discount = discounts.find(entry => entry.id === button.dataset.id);
        if (!discount) return;

        if (button.dataset.action === 'edit') {
            openModal(discount, button);
        } else if (button.dataset.action === 'delete' &&
            window.confirm(`Delete "${discount.name}"?`)) {
            submitPrice({ref:discount.id, archive:'1'});
        }
    });

    syncValueUnit();
    renderDiscounts();
});
