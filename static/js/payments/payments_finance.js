document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('.payment-finance-page');
    if (!page) return;

    const pageKey = page.dataset.financePage;
    const transactions = Array.isArray(window.PAYMENT_METHOD_RECORDS)
        ? window.PAYMENT_METHOD_RECORDS
        : [];
    const invoices = Array.isArray(window.INVOICE_RECORDS) ? window.INVOICE_RECORDS : [];
    const disputes = Array.isArray(window.DISPUTE_RECORDS) ? window.DISPUTE_RECORDS : [];
    const detailsBase = page.dataset.transactionDetailsUrl;
    const { escapeHTML, formatCurrency, formatDate, formatCount, statusClass } = window.PaymentsUtils;

    function renderInvoices() {
        const today = new Date();
        const overdue = invoices.filter(invoice =>
            invoice.due_date &&
            new Date(invoice.due_date) < today &&
            !['Paid', 'Voided', 'Cancelled'].includes(invoice.status)
        );
        const hasDueDateData = invoices.some(invoice => invoice.due_date);

        document.getElementById('invoiceCount').textContent = formatCount(invoices.length);
        document.getElementById('invoiceDraftCount').textContent =
            formatCount(invoices.filter(invoice => invoice.status === 'Draft').length);
        document.getElementById('invoiceOverdueCount').textContent =
            hasDueDateData ? formatCount(overdue.length) : '—';
        document.getElementById('invoiceTotalValue').textContent = invoices.length
            ? formatCurrency(invoices.reduce((sum, invoice) => sum + (Number(invoice.total_rsd) || 0), 0))
            : 'RSD —';

        document.getElementById('invoiceEmptyState').hidden = invoices.length > 0;
    }

    function renderPaymentMethods() {
        const methods = [...new Set(transactions.map(transaction => transaction.payment_method).filter(Boolean))]
            .sort((left, right) => left.localeCompare(right));
        const completedTransactions = transactions.filter(transaction => transaction.status === 'Completed');
        const completedValue = completedTransactions.reduce(
            (sum, transaction) => sum + (Number(transaction.amount_rsd) || 0),
            0
        );
        const pendingCount = transactions.filter(transaction => transaction.status === 'Pending').length;

        document.getElementById('observedMethodCount').textContent = formatCount(methods.length);
        document.getElementById('completedPaymentCount').textContent = formatCount(completedTransactions.length);
        document.getElementById('completedPaymentValue').textContent = formatCurrency(completedValue);
        document.getElementById('pendingPaymentCount').textContent = formatCount(pendingCount);

        const methodCards = document.getElementById('paymentMethodCards');
        methodCards.innerHTML = methods.map(method => {
            const methodRecords = transactions.filter(transaction => transaction.payment_method === method);
            const methodCompleted = methodRecords.filter(transaction => transaction.status === 'Completed');
            const methodCompletedValue = methodCompleted.reduce(
                (sum, transaction) => sum + (Number(transaction.amount_rsd) || 0),
                0
            );
            const statusSummary = ['Completed', 'Pending', 'Refunded', 'Voided']
                .map(status => {
                    const count = methodRecords.filter(transaction => transaction.status === status).length;
                    return count
                        ? '<span class="method-status-count"><span class="transaction-status ' +
                            escapeHTML(statusClass(status)) + '">' + escapeHTML(status) +
                            '</span><strong>' + formatCount(count) + '</strong></span>'
                        : '';
                }).join('');

            return '<article class="payment-method-card">' +
                '<header class="payment-method-card-header"><div class="payment-method-icon" aria-hidden="true">' +
                (method === 'Cash'
                    ? '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="12" cy="12" r="3"/><path d="M7 9h.01M17 15h.01"/></svg>'
                    : '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18M7 15h3"/></svg>') +
                '</div><div><h3>' + escapeHTML(method) + '</h3><p>Observed in demo records</p></div>' +
                '<span class="finance-status-badge">Not connected</span></header>' +
                '<div class="payment-method-metrics">' +
                '<div><span>Records</span><strong>' + formatCount(methodRecords.length) + '</strong></div>' +
                '<div><span>Completed</span><strong>' + formatCount(methodCompleted.length) + '</strong></div>' +
                '<div><span>Completed value</span><strong>' + escapeHTML(formatCurrency(methodCompletedValue)) + '</strong></div>' +
                '</div>' +
                '<div class="payment-method-status-summary"><span class="method-status-label">Record status</span>' +
                (statusSummary || '<span class="method-status-empty">No status counts</span>') + '</div>' +
                '</article>';
        }).join('');

        document.getElementById('paymentMethodsEmptyState').hidden = methods.length > 0;

        const recentTransactions = transactions.slice().sort(
            (left, right) => new Date(right.date) - new Date(left.date)
        ).slice(0, 5);
        document.getElementById('paymentActivityTableBody').innerHTML = recentTransactions.map(transaction => {
            const detailsUrl = new URL(detailsBase, window.location.origin);
            detailsUrl.searchParams.set('transaction_id', transaction.id);
            return '<tr><td><span class="finance-transaction-id">' + escapeHTML(transaction.id) +
                '</span><span class="finance-transaction-order">' + escapeHTML(transaction.reference) + '</span></td>' +
                '<td>' + escapeHTML(formatDate(transaction.date)) + '</td>' +
                '<td>' + escapeHTML(transaction.payment_method) + '</td>' +
                '<td><span class="transaction-status ' + escapeHTML(statusClass(transaction.status)) + '">' +
                escapeHTML(transaction.status) + '</span></td>' +
                '<td><span class="finance-transaction-amount">' + escapeHTML(formatCurrency(transaction.amount_rsd)) + '</span></td>' +
                '<td><a class="finance-view-link" href="' + escapeHTML(detailsUrl.toString()) +
                '">View</a></td></tr>';
        }).join('');

        document.getElementById('paymentActivityTable').hidden = recentTransactions.length === 0;
        document.getElementById('paymentActivityEmptyState').hidden = recentTransactions.length > 0;
    }

    function renderDisputes() {
        const openDisputes = disputes.filter(dispute =>
            ['Open', 'Under review'].includes(dispute.status)
        );
        const resolvedDisputes = disputes.filter(dispute =>
            ['Resolved', 'Won', 'Lost', 'Closed'].includes(dispute.status)
        );
        const disputedValue = disputes.reduce(
            (sum, dispute) => sum + (Number(dispute.amount_rsd) || 0),
            0
        );

        document.getElementById('disputeCount').textContent = formatCount(disputes.length);
        document.getElementById('openDisputeCount').textContent = formatCount(openDisputes.length);
        document.getElementById('resolvedDisputeCount').textContent = formatCount(resolvedDisputes.length);
        document.getElementById('disputedValue').textContent = formatCurrency(disputedValue);
        document.getElementById('disputesEmptyState').hidden = disputes.length > 0;
    }

    if (pageKey === 'invoices') renderInvoices();
    if (pageKey === 'payment-methods') renderPaymentMethods();
    if (pageKey === 'disputes') renderDisputes();
});
