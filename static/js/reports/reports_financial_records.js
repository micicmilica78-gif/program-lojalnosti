document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('[data-financial-report]');
    if (!page) return;

    const report = page.dataset.financialReport;
    const data = window.FINANCIAL_REPORT_DATA || {};
    const transactions = Array.isArray(data.transactions) ? data.transactions : [];
    const { escapeHTML, formatCurrency, formatDate, formatCount } = window.PaymentsUtils;
    const { setText } = window.AppUtils;

    if (report === 'financial_refunds') {
        const periods = window.REPORTS_TIMEFRAME;
        const refunds = periods.filterCurrent(data.returns).map(row => ({
            id: row.id, reference: row.order,
            date: row.original || row.date, refunded_at: row.date,
            refunded_rsd: row.cash, refund_reason: row.reason
        }));
        const refundedValue = refunds.reduce((sum, transaction) => sum + (Number(transaction.refunded_rsd) || 0), 0);
        const eligibleSales = periods.filterCurrent(data.realized).reduce((sum, unit) => sum + unit.paid, 0);
        const refundRate = eligibleSales ? `${((refundedValue / eligibleSales) * 100).toFixed(1)}%` : 'Not available';
        const reasonCounts = new Map();
        refunds.forEach(transaction => {
            const reason = String(transaction.refund_reason || transaction.reason || '').trim();
            if (reason) reasonCounts.set(reason, (reasonCounts.get(reason) || 0) + 1);
        });
        const mostCommonReason = [...reasonCounts.entries()].sort((left, right) =>
            right[1] - left[1] || left[0].localeCompare(right[0])
        )[0]?.[0] || 'Not available';

        setText('financialRefundedAmount', formatCurrency(refundedValue));
        setText('financialRefundRate', refundRate);
        setText('financialRefundCount', formatCount(refunds.length));
        setText('financialRefundReason', mostCommonReason);

        const refundDate = transaction => transaction.refunded_at || transaction.refund_date || null;
        const datedRefunds = refunds.filter(transaction => refundDate(transaction) && !Number.isNaN(new Date(refundDate(transaction)).getTime()));
        const timeline = document.getElementById('financialRefundTimeline');
        if (timeline && datedRefunds.length) {
            const byMonth = new Map();
            datedRefunds.forEach(transaction => {
                const date = new Date(refundDate(transaction));
                const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
                    year: 'numeric', month: '2-digit', timeZone: 'Europe/Belgrade'
                }).formatToParts(date).map(part => [part.type, part.value]));
                const key = `${parts.year}-${parts.month}`;
                byMonth.set(key, (byMonth.get(key) || 0) + (Number(transaction.refunded_rsd) || 0));
            });
            const values = [...byMonth.entries()].sort(([left], [right]) => left.localeCompare(right))
                .map(([key, amount]) => ({ key, amount }));
            const width = 720;
            const height = 220;
            const left = 76;
            const right = 20;
            const top = 22;
            const bottom = 50;
            const maxAmount = Math.max(1, ...values.map(item => item.amount));
            const plotWidth = width - left - right;
            const plotHeight = height - top - bottom;
            const points = values.map((item, index) => ({
                ...item,
                x: values.length === 1 ? left + plotWidth / 2 : left + (index / (values.length - 1)) * plotWidth,
                y: top + plotHeight - (item.amount / maxAmount) * plotHeight
            }));
            const grid = [0, 1, 2, 3].map(index => {
                const y = top + (plotHeight / 3) * index;
                const label = formatCurrency(maxAmount - (maxAmount / 3) * index);
                return `<line x1="${left}" y1="${y}" x2="${width - right}" y2="${y}" class="financial-timeline-grid"/><text x="${left - 8}" y="${y + 4}" class="financial-timeline-axis" text-anchor="end">${escapeHTML(label)}</text>`;
            }).join('');
            const linePoints = points.map(point => `${point.x},${point.y}`).join(' ');
            const markers = points.map(point => {
                const date = new Date(`${point.key}-01T00:00:00Z`);
                const label = new Intl.DateTimeFormat('en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' }).format(date);
                return `<circle cx="${point.x}" cy="${point.y}" r="5" class="financial-timeline-point"/><text x="${point.x}" y="${height - 16}" class="financial-timeline-axis" text-anchor="middle">${escapeHTML(label)}</text>`;
            }).join('');
            const aria = points.map(point => `${point.key}: ${formatCurrency(point.amount)}`).join('; ');
            timeline.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHTML(aria)}">${grid}<polyline points="${linePoints}" class="financial-timeline-line"/>${markers}</svg><strong>Refund amount by month</strong><span>Grouped by recorded refund event date.</span>`;
            timeline.setAttribute('aria-label', aria);
        }

        const tableBody = document.getElementById('financialRefundTableBody');
        const table = tableBody?.closest('table');
        const emptyState = document.getElementById('financialRefundEmptyState');
        if (tableBody) {
            tableBody.innerHTML = refunds.map(transaction => `<tr>
                <td><span class="transaction-id">${escapeHTML(transaction.id)}</span><span class="transaction-reference">${escapeHTML(transaction.reference)}</span></td>
                <td>${escapeHTML(formatDate(transaction.date))}</td>
                <td class="${refundDate(transaction) ? '' : 'financial-report-placeholder'}">${escapeHTML(refundDate(transaction) ? formatDate(refundDate(transaction)) : 'Not recorded')}</td>
                <td><span class="transaction-amount">${escapeHTML(formatCurrency(transaction.refunded_rsd))}</span></td>
                <td class="${transaction.refund_reason || transaction.reason ? '' : 'financial-report-placeholder'}">${escapeHTML(transaction.refund_reason || transaction.reason || 'Not recorded')}</td>
            </tr>`).join('');
        }
        if (table) table.hidden = refunds.length === 0;
        if (emptyState) emptyState.hidden = refunds.length > 0;
    }

    if (report === 'financial_reconciliation') {
        ['reconciliationDiscrepancyCount', 'reconciliationDiscrepancyValue', 'reconciliationExpectedTotal', 'reconciliationActualTotal']
            .forEach(id => setText(id, 'Not available'));
        const tableBody = document.getElementById('reconciliationTableBody');
        const table = tableBody?.closest('table');
        if (table) table.hidden = true;
    }
});
