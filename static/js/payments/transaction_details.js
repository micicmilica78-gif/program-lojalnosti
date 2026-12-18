document.addEventListener('DOMContentLoaded', () => {
    const transaction = window.SELECTED_TRANSACTION;
    const container = document.getElementById('transactionDetailsContent');
    const {
        escapeHTML,
        formatCurrency,
        formatDate,
        formatCount,
        statusClass
    } = window.PaymentsUtils;
    const pointValueRsd = Math.max(0, Number(window.LOYALTY_POINT_VALUE_RSD) || 0);

    if (!transaction) {
        container.innerHTML = '<p class="transaction-detail-empty">No transaction is available in this demo.</p>';
        return;
    }

    const itemRows = (Array.isArray(transaction.items) ? transaction.items : []).map(item => {
        const quantity = Math.max(0, Number(item.quantity) || 0);
        const unitPrice = Math.max(0, Number(item.unit_price_rsd) || 0);

        return `
            <tr>
                <td>
                    <span class="transaction-detail-item-name">${escapeHTML(item.name)} · ${escapeHTML(item.state)} · ${escapeHTML(item.receipt || "No receipt")}</span>
                    <span class="transaction-detail-item-sku">SKU ${escapeHTML(item.sku)}</span>
                </td>
                <td>${formatCount(quantity)}</td>
                <td>${escapeHTML(formatCurrency(unitPrice))}</td>
                <td class="transaction-detail-line-total">${escapeHTML(formatCurrency(unitPrice * quantity))}</td>
            </tr>
        `;
    }).join('');

    const promotionRow = Number(transaction.promotion_discount_rsd) > 0
        ? `
            <div class="transaction-amount-row">
                <span>${escapeHTML(transaction.promotion_name || 'Promotional discount')}</span>
                <strong>−${escapeHTML(formatCurrency(transaction.promotion_discount_rsd))}</strong>
            </div>
        `
        : '';

    const loyaltyRow = Number(transaction.loyalty_points_used) > 0
        ? `
            <div class="transaction-amount-row loyalty-credit-row">
                <span>Loyalty credit · ${formatCount(transaction.loyalty_points_used)} points × ${escapeHTML(formatCurrency(transaction.point_value_rsd ?? pointValueRsd))} per point</span>
                <strong>−${escapeHTML(formatCurrency(transaction.loyalty_credit_rsd))}</strong>
            </div>
        `
        : '';

    const refundRow = Number(transaction.refunded_rsd) > 0
        ? `
            <div class="transaction-amount-row refund-amount-row">
                <span>Refund recorded</span>
                <strong>${escapeHTML(formatCurrency(transaction.refunded_rsd))}</strong>
            </div>
        `
        : '';

    const statusNotes = {
        Completed: 'Completed is an illustrative demo status. No live payment was processed.',
        Pending: 'Pending is an illustrative demo status. No payment processor is connected.',
        Refunded: 'This demo transaction has a recorded refund. See the order and points ledger for unit adjustments.',
        Voided: 'Voided is an illustrative demo status. No payment authorization or loyalty balance was changed.'
    };

    container.innerHTML = `
        <div class="transaction-detail-primary-column">
            <article class="transaction-detail-card">
                <header class="transaction-detail-card-header">
                    <div>
                        <span class="transaction-dialog-eyebrow">Payment record</span>
                        <h2>${escapeHTML(transaction.id)}</h2>
                        <p><a href="/module/payments/orders/all?order=${encodeURIComponent(transaction.reference)}">Order ${escapeHTML(transaction.reference)}</a></p>
                    </div>
                    <span class="transaction-status ${escapeHTML(statusClass(transaction.status))}">${escapeHTML(transaction.status)}</span>
                </header>
                <dl class="transaction-detail-meta">
                    <div class="transaction-detail-field"><dt>Date &amp; time</dt><dd>${escapeHTML(formatDate(transaction.date))}</dd></div>
                    <div class="transaction-detail-field"><dt>Customer</dt><dd>${escapeHTML(transaction.customer)}</dd></div>
                    <div class="transaction-detail-field"><dt>Payment method</dt><dd>${escapeHTML(transaction.payment_method)}</dd></div>
                    <div class="transaction-detail-field"><dt>Sales channel</dt><dd>${escapeHTML(transaction.channel)}</dd></div>
                </dl>
            </article>

            <section class="transaction-detail-items-card" aria-labelledby="transactionItemsHeading">
                <header class="transaction-detail-section-heading">
                    <div>
                        <h2 id="transactionItemsHeading">Items</h2>
                        <p>${formatCount(transaction.items.length)} ${transaction.items.length === 1 ? 'item' : 'items'} in this transaction</p>
                    </div>
                </header>
                <div class="transaction-detail-items-table-wrapper">
                    <table class="transaction-detail-items-table">
                        <caption class="visually-hidden">Items in transaction ${escapeHTML(transaction.id)}</caption>
                        <thead>
                            <tr><th scope="col">Item</th><th scope="col">Qty</th><th scope="col">Unit price</th><th scope="col">Line total</th></tr>
                        </thead>
                        <tbody>${itemRows}</tbody>
                    </table>
                </div>
            </section>
        </div>

        <aside class="transaction-detail-sidebar">
            <section class="transaction-amount-card" aria-labelledby="paymentSummaryHeading">
                <h2 id="paymentSummaryHeading">Payment summary</h2>
                <div class="transaction-amount-rows">
                    <div class="transaction-amount-row">
                        <span>Items subtotal</span>
                        <strong>${escapeHTML(formatCurrency(transaction.subtotal_rsd))}</strong>
                    </div>
                    ${promotionRow}
                    ${loyaltyRow}
                    <div class="transaction-amount-row"><span>Gift card</span><strong>−${escapeHTML(formatCurrency(transaction.gift_rsd))}</strong></div>
                    <div class="transaction-amount-row"><span>Delivery</span><strong>${escapeHTML(formatCurrency(transaction.delivery_rsd))}</strong></div>
                    <div class="transaction-amount-row"><span>Catalog points</span><strong>${formatCount(transaction.reward_points)}</strong></div>
                    ${refundRow}
                    <div class="transaction-amount-row transaction-grand-total">
                        <span>Transaction amount</span>
                        <strong>${escapeHTML(formatCurrency(transaction.amount_rsd))}</strong>
                    </div>
                </div>
            </section>
            <aside class="transaction-status-note" role="note">
                <span class="transaction-note-icon" aria-hidden="true">i</span>
                <p>${escapeHTML(statusNotes[transaction.status] || 'This is a read-only demo transaction record.')}</p>
            </aside>
        </aside>
    `;
});
