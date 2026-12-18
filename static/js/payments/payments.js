document.addEventListener('DOMContentLoaded', () => {
    const transactions = (Array.isArray(window.INITIAL_TRANSACTIONS)
        ? window.INITIAL_TRANSACTIONS
        : []).map(transaction => ({
            ...transaction,
            items: Array.isArray(transaction.items)
                ? transaction.items.map(item => ({ ...item }))
                : []
        }));

    const { escapeHTML, formatCurrency, formatDate, formatCount, matchesDateRange, statusClass } = window.PaymentsUtils;
    const searchInput = document.getElementById('transactionSearch');
    const dateFilter = document.getElementById('transactionDateFilter');
    const statusFilter = document.getElementById('transactionStatusFilter');
    const methodFilter = document.getElementById('transactionMethodFilter');
    const channelFilter = document.getElementById('transactionChannelFilter');
    const tableBody = document.getElementById('transactionsTableBody');
    const emptyState = document.getElementById('transactionsEmptyState');
    const dialog = document.getElementById('transactionDialog');
    const dialogContent = document.getElementById('transactionDialogContent');
    const closeDialogButton = document.getElementById('closeTransactionDialog');
    const doneButton = document.getElementById('transactionDialogDone');
    const fullDetailsLink = document.getElementById('transactionFullDetailsLink');
    let periodMatch = () => true;
    let lastFocusedElement = null;

    function getFilteredTransactions() {
        const searchTerm = searchInput.value.trim().toLowerCase();
        const selectedDateRange = dateFilter.value;
        const selectedStatus = statusFilter.value;
        const selectedMethod = methodFilter.value;
        const selectedChannel = channelFilter.value;

        return transactions
            .filter(transaction => {
                const searchableText = [
                    transaction.id,
                    transaction.reference,
                    transaction.customer,
                    transaction.payment_method,
                    transaction.channel
                ].join(' ').toLowerCase();

                return periodMatch(transaction) && searchableText.includes(searchTerm) &&
                    matchesDateRange(transaction, selectedDateRange) &&
                    (selectedStatus === 'all' || transaction.status === selectedStatus) &&
                    (selectedMethod === 'all' || transaction.payment_method === selectedMethod) &&
                    (selectedChannel === 'all' || transaction.channel === selectedChannel);
            })
            .sort((left, right) => new Date(right.date) - new Date(left.date));
    }

    function updateSummary(filteredTransactions) {
        const completedTransactions = filteredTransactions.filter(
            transaction => transaction.status === 'Completed'
        );
        const refundedTransactions = filteredTransactions.filter(
            transaction => transaction.status === 'Refunded' || transaction.refunded_rsd > 0
        );
        const collectedAmount = completedTransactions.reduce(
            (sum, transaction) => sum + transaction.amount_rsd - transaction.refunded_rsd,
            0
        );

        document.getElementById('transactionTotalCount').textContent = formatCount(filteredTransactions.length);
        document.getElementById('transactionCompletedCount').textContent = formatCount(completedTransactions.length);
        document.getElementById('transactionRefundedCount').textContent = formatCount(refundedTransactions.length);
        document.getElementById('transactionCollectedAmount').textContent = formatCurrency(collectedAmount);
        document.getElementById('transactionResultCount').textContent =
            formatCount(filteredTransactions.length) +
            (filteredTransactions.length === 1 ? ' transaction' : ' transactions');
    }

    function renderTransactions() {
        const filteredTransactions = getFilteredTransactions();

        tableBody.innerHTML = filteredTransactions.map(transaction => {
            const transactionStatusClass = statusClass(transaction.status);

            return `
                <tr>
                    <td>
                        <span class="transaction-id">${escapeHTML(transaction.id)}</span>
                        <span class="transaction-reference">${escapeHTML(transaction.reference)}</span>
                    </td>
                    <td>${escapeHTML(formatDate(transaction.date))}</td>
                    <td>${escapeHTML(transaction.customer)}</td>
                    <td>${escapeHTML(transaction.payment_method)}</td>
                    <td>${escapeHTML(transaction.channel)}</td>
                    <td><span class="transaction-amount">${escapeHTML(formatCurrency(transaction.amount_rsd))}</span></td>
                    <td><span class="transaction-status ${escapeHTML(transactionStatusClass)}">${escapeHTML(transaction.status)}</span></td>
                    <td>
                        <button type="button" class="transaction-view-button"
                                data-transaction-id="${escapeHTML(transaction.id)}"
                                aria-label="View transaction ${escapeHTML(transaction.id)}">
                            View
                        </button>
                    </td>
                </tr>
            `;
        }).join('');

        emptyState.hidden = filteredTransactions.length > 0;
        tableBody.closest('table').hidden = filteredTransactions.length === 0;
        updateSummary(filteredTransactions);
    }

    function renderDetailRows(transaction) {
        const itemsMarkup = transaction.items.map(item => {
            const quantity = Math.max(0, Number(item.quantity) || 0);
            const unitPrice = Math.max(0, Number(item.unit_price_rsd) || 0);

            return `
                <div class="transaction-detail-item">
                    <div class="transaction-detail-item-copy">
                        <strong>${escapeHTML(item.name)}</strong>
                        <span>SKU ${escapeHTML(item.sku)} · Qty ${formatCount(quantity)} × ${escapeHTML(formatCurrency(unitPrice))}</span>
                    </div>
                    <span class="transaction-detail-item-price">${escapeHTML(formatCurrency(unitPrice * quantity))}</span>
                </div>
            `;
        }).join('');

        const totalRows = [];
        totalRows.push(`
            <div class="transaction-detail-total-row">
                <span>Items subtotal</span>
                <strong>${escapeHTML(formatCurrency(transaction.subtotal_rsd))}</strong>
            </div>
        `);

        if (Number(transaction.promotion_discount_rsd) > 0) {
            const promotionLabel = transaction.promotion_name
                ? 'Promotional discount · ' + transaction.promotion_name
                : 'Promotional discount';
            totalRows.push(`
                <div class="transaction-detail-total-row">
                    <span>${escapeHTML(promotionLabel)}</span>
                    <strong>−${escapeHTML(formatCurrency(transaction.promotion_discount_rsd))}</strong>
                </div>
            `);
        }

        if (Number(transaction.loyalty_points_used) > 0) {
            totalRows.push(`
                <div class="transaction-detail-total-row">
                    <span>Loyalty credit · ${formatCount(transaction.loyalty_points_used)} points</span>
                    <strong>−${escapeHTML(formatCurrency(transaction.loyalty_credit_rsd))}</strong>
                </div>
            `);
        }

        for (const [label, amount] of [['Gift card', -transaction.gift_rsd], ['Delivery',transaction.delivery_rsd]]) {
            if (amount) totalRows.push('<div class="transaction-detail-total-row"><span>'+label+'</span><strong>'+escapeHTML(formatCurrency(amount))+'</strong></div>');
        }
        if (transaction.reward_points) totalRows.push('<div class="transaction-detail-total-row"><span>Catalog</span><strong>'+formatCount(transaction.reward_points)+' pts</strong></div>');
        const refundedRow = Number(transaction.refunded_rsd) > 0
            ? `
                <div class="transaction-detail-total-row">
                    <span>Refund recorded</span>
                    <strong>${escapeHTML(formatCurrency(transaction.refunded_rsd))}</strong>
                </div>
            `
            : '';

        return `
            <div class="transaction-detail-meta">
                <div class="transaction-detail-field"><span>Transaction ID</span><strong>${escapeHTML(transaction.id)}</strong></div>
                <div class="transaction-detail-field"><span>Order reference</span><strong>${escapeHTML(transaction.reference)}</strong></div>
                <div class="transaction-detail-field"><span>Date &amp; time</span><strong>${escapeHTML(formatDate(transaction.date))}</strong></div>
                <div class="transaction-detail-field"><span>Customer</span><strong>${escapeHTML(transaction.customer)}</strong></div>
                <div class="transaction-detail-field"><span>Payment method</span><strong>${escapeHTML(transaction.payment_method)}</strong></div>
                <div class="transaction-detail-field"><span>Channel</span><strong>${escapeHTML(transaction.channel)}</strong></div>
                <div class="transaction-detail-field"><span>Status</span><strong>${escapeHTML(transaction.status)}</strong></div>
            </div>
            <h3 class="transaction-detail-items-heading">Items</h3>
            <div class="transaction-detail-items">${itemsMarkup}</div>
            <div class="transaction-detail-totals">
                ${totalRows.join('')}
                ${refundedRow}
                <div class="transaction-detail-total-row total">
                    <span>Transaction amount</span>
                    <strong>${escapeHTML(formatCurrency(transaction.amount_rsd))}</strong>
                </div>
            </div>
            ${transaction.status === 'Refunded'
                ? '<p class="transaction-refund-note">This demo record is marked as refunded. See Orders for unit refunds and the 30-day points correction window.</p>'
                : ''}
        `;
    }

    function openTransactionDetails(transactionId, trigger) {
        const transaction = transactions.find(item => item.id === transactionId);
        if (!transaction) return;

        lastFocusedElement = trigger;
        const detailsUrl = new URL(fullDetailsLink.dataset.detailsUrl, window.location.origin);
        detailsUrl.searchParams.set('transaction_id', transaction.id);
        fullDetailsLink.href = detailsUrl.toString();
        dialogContent.innerHTML = renderDetailRows(transaction);
        dialog.showModal();
        closeDialogButton.focus();
    }

    function closeTransactionDetails() {
        if (dialog.open) dialog.close();
    }

    [searchInput, dateFilter, statusFilter, methodFilter, channelFilter].forEach(control => {
        control.addEventListener(control === searchInput ? 'input' : 'change', renderTransactions);
    });

    tableBody.addEventListener('click', event => {
        const button = event.target.closest('[data-transaction-id]');
        if (!button) return;
        openTransactionDetails(button.dataset.transactionId, button);
    });

    document.getElementById('resetTransactionFilters').addEventListener('click', () => {
        searchInput.value = '';
        dateFilter.value = 'all';
        statusFilter.value = 'all';
        methodFilter.value = 'all';
        channelFilter.value = 'all';
        renderTransactions();
        searchInput.focus();
    });

    closeDialogButton.addEventListener('click', closeTransactionDetails);
    doneButton.addEventListener('click', closeTransactionDetails);
    dialog.addEventListener('click', event => {
        if (event.target === dialog) closeTransactionDetails();
    });
    dialog.addEventListener('close', () => {
        if (lastFocusedElement && document.contains(lastFocusedElement)) {
            lastFocusedElement.focus();
        }
        lastFocusedElement = null;
    });

    const query = new URLSearchParams(window.location.search);
    searchInput.value = query.get('q') || '';
    for (const [name, control] of Object.entries({status: statusFilter, method: methodFilter, channel: channelFilter})) {
        const value = query.get(name);
        if (Array.from(control.options).some(option => option.value === value)) control.value = value;
    }
    const exact = query.get('date');
    if (/^\d{4}-\d{2}-\d{2}$/.test(exact || '')) dateFilter.add(new Option(exact, exact, true, true));
    const period = query.get('comparison');
    if (['mom','qoq','yoy'].includes(period)) {
        const day = window.DEMO_DAY;
        const datePart = value => new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Belgrade'}).format(new Date(value));
        const inPeriod = date => date.slice(0,4) === day.slice(0,4) &&
            (period === 'yoy' || (period === 'mom' ? date.slice(5,7) === day.slice(5,7) :
            Math.ceil(Number(date.slice(5,7))/3) === Math.ceil(Number(day.slice(5,7))/3)));
        const control = document.createElement('select');
        control.setAttribute('aria-label','Reporting period');
        control.add(new Option('All periods','all'));
        control.add(new Option('Report period · '+period.toUpperCase(),period,true,true));
        dateFilter.before(control);
        periodMatch = t => control.value === 'all' || inPeriod(datePart(t.refunded_rsd > 0 ? t.refunded_at || t.date : t.date));
        control.addEventListener('change',renderTransactions);
        document.getElementById('resetTransactionFilters').addEventListener('click', () => {
            control.value='all';
            renderTransactions();
        });
    }
    renderTransactions();
});
