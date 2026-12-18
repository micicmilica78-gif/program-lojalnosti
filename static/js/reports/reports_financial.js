document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('[data-financial-report="financial_transactions"]');
    if (!page) return;

    const reportData = window.FINANCIAL_REPORT_DATA || {};
    const transactions = Array.isArray(reportData.transactions) ? reportData.transactions : [];
    const {
        escapeHTML,
        formatCurrency,
        formatCount,
    } = window.PaymentsUtils;

    const searchInput = document.getElementById('financialTransactionSearch');
    const dateFilter = document.getElementById('financialDateFilter');
    const statusFilter = document.getElementById('financialStatusFilter');
    const methodFilter = document.getElementById('financialMethodFilter');
    const channelFilter = document.getElementById('financialChannelFilter');
    const openRecords = document.getElementById('openFilteredTransactions');
    const resetButton = document.getElementById('resetFinancialTransactionFilters');
    const chartPalette = ['#326ba9', '#7396bc', '#a9bfd7', '#d2dfec'];
    const statusPalette = {
        Completed: '#326ba9',
        Pending: '#7396bc',
        Refunded: '#a9bfd7',
        Voided: '#d2dfec'
    };

    function getDateKey(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return '';
        const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
            year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Europe/Belgrade'
        }).formatToParts(date).map(part => [part.type, part.value]));
        return `${parts.year}-${parts.month}-${parts.day}`;
    }

    function displayDateKey(value) {
        const date = new Date(`${value}T12:00:00Z`);
        return Number.isNaN(date.getTime())
            ? 'Date unavailable'
            : new Intl.DateTimeFormat('en-GB', {
                day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'
            }).format(date);
    }

    function populateFilter(select, values, formatter = value => value) {
        values.forEach(value => {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = formatter(value);
            select.append(option);
        });
    }

    populateFilter(dateFilter, [...new Set(transactions.map(item => getDateKey(item.date)).filter(Boolean))]
        .sort((left, right) => right.localeCompare(left)), displayDateKey);
    populateFilter(statusFilter, [...new Set(transactions.map(item => item.status).filter(Boolean))]
        .sort((left, right) => left.localeCompare(right)));
    populateFilter(methodFilter, [...new Set(transactions.map(item => item.payment_method).filter(Boolean))]
        .sort((left, right) => left.localeCompare(right)));
    populateFilter(channelFilter, [...new Set(transactions.map(item => item.channel).filter(Boolean))]
        .sort((left, right) => left.localeCompare(right)));

    function getFilteredTransactions() {
        const searchTerm = searchInput.value.trim().toLowerCase();
        return transactions.filter(transaction => {
            const searchableText = [
                transaction.id,
                transaction.reference,
                transaction.customer,
                transaction.payment_method,
                transaction.channel
            ].join(' ').toLowerCase();
            return searchableText.includes(searchTerm) &&
                (dateFilter.value === 'all' || getDateKey(transaction.date) === dateFilter.value) &&
                (statusFilter.value === 'all' || transaction.status === statusFilter.value) &&
                (methodFilter.value === 'all' || transaction.payment_method === methodFilter.value) &&
                (channelFilter.value === 'all' || transaction.channel === channelFilter.value);
        }).sort((left, right) => new Date(right.date) - new Date(left.date));
    }

    function updateMetrics(records) {
        const completed = records.filter(transaction => transaction.status === 'Completed');
        const turnover = completed.reduce((total, transaction) =>
            total + (transaction.amount_rsd - transaction.refunded_rsd), 0);
        const average = completed.length ? turnover / completed.length : null;

        document.getElementById('financialTransactionTurnover').textContent = formatCurrency(turnover);
        const averageElement = document.getElementById('financialAverageTransaction');
        averageElement.textContent = average === null ? 'Not available' : formatCurrency(average);
        averageElement.classList.toggle('sales-metric-placeholder', average === null);
        document.getElementById('financialCompletedCount').textContent = formatCount(completed.length);
        document.getElementById('financialFilteredCount').textContent = formatCount(records.length);
        document.getElementById('financialTransactionResultCount').textContent =
            `${formatCount(records.length)} ${records.length === 1 ? 'transaction' : 'transactions'}`;
    }

    function renderTransactions(records) {
        const link = new URL(openRecords.href);
        link.search = '';
        for (const [key, value] of Object.entries({
            q: searchInput.value.trim(), date: dateFilter.value, status: statusFilter.value,
            method: methodFilter.value, channel: channelFilter.value,
            comparison: new URLSearchParams(location.search).get('comparison')
        })) {
            if (value && value !== 'all') link.searchParams.set(key, value);
        }
        openRecords.href = link.href;
        updateMetrics(records);
        renderChannelChart(records);
        renderStatusChart(records);
    }

    function renderChannelChart(records) {
        const chart = document.getElementById('financialChannelChart');
        const legend = document.getElementById('financialChannelLegend');
        const methods = [...new Set(transactions.map(item => item.payment_method).filter(Boolean))]
            .sort((left, right) => left.localeCompare(right));
        const channels = [...new Set(transactions.map(item => item.channel).filter(Boolean))]
            .sort((left, right) => left.localeCompare(right));
        if (!chart || !legend) return;

        legend.innerHTML = methods.map((method, index) =>
            `<span><i class="financial-legend-swatch" style="--series-color:${chartPalette[index % chartPalette.length]}" aria-hidden="true"></i>${escapeHTML(method)}</span>`
        ).join('');

        const completed = records.filter(transaction => transaction.status === 'Completed');
        if (!completed.length) {
            chart.innerHTML = '<p class="financial-chart-empty">No completed transaction amounts in this view.</p>';
            chart.setAttribute('aria-label', 'No completed transaction amounts in this view');
            return;
        }

        const values = channels.flatMap(channel => methods.map(method => ({
            channel,
            method,
            amount: completed.filter(transaction => transaction.channel === channel && transaction.payment_method === method)
                .reduce((sum, transaction) => sum + (transaction.amount_rsd - transaction.refunded_rsd), 0),
            count: completed.filter(transaction => transaction.channel === channel && transaction.payment_method === method).length
        })));
        const maximum = Math.max(0, ...values.map(value => value.amount));
        chart.innerHTML = channels.map(channel => {
            const series = methods.map((method, index) => {
                const item = values.find(value => value.channel === channel && value.method === method);
                const amount = item?.amount || 0;
                const count = item?.count || 0;
                const width = maximum ? (amount / maximum) * 100 : 0;
                return `<div class="financial-channel-series-row" aria-label="${escapeHTML(channel)}, ${escapeHTML(method)}: ${escapeHTML(formatCurrency(amount))}, ${formatCount(count)} completed ${count === 1 ? 'transaction' : 'transactions'}">
                    <span class="financial-channel-method">${escapeHTML(method)}</span>
                    <span class="financial-channel-track"><span class="financial-channel-bar" style="--bar-width:${width}%;--series-color:${chartPalette[index % chartPalette.length]}" aria-hidden="true"></span></span>
                    <span class="financial-channel-value">${escapeHTML(formatCurrency(amount))}</span>
                </div>`;
            }).join('');
            return `<div class="financial-channel-row"><strong class="financial-channel-name">${escapeHTML(channel)}</strong><div class="financial-channel-series">${series}</div></div>`;
        }).join('');
        chart.setAttribute('aria-label', values.map(value =>
            `${value.channel}, ${value.method}: ${formatCurrency(value.amount)}`
        ).join('; '));
    }

    function renderStatusChart(records) {
        const donut = document.getElementById('financialStatusDonut');
        const legend = document.getElementById('financialStatusLegend');
        const totalElement = document.getElementById('financialStatusDonutTotal');
        const statusOrder = ['Completed', 'Pending', 'Refunded', 'Voided'];
        const otherStatuses = [...new Set(records.map(transaction => transaction.status).filter(Boolean))]
            .filter(status => !statusOrder.includes(status)).sort((left, right) => left.localeCompare(right));
        const statuses = [...statusOrder, ...otherStatuses];
        const counts = new Map(statuses.map(status => [status, records.filter(transaction => transaction.status === status).length]));
        const total = records.length;
        if (!donut || !legend || !totalElement) return;

        totalElement.textContent = formatCount(total);
        const palette = [...chartPalette, '#e4e9ee'];
        const activeStatuses = statuses.filter(status => (counts.get(status) || 0) > 0);
        let cursor = 0;
        const segments = activeStatuses.map((status, index) => {
            const start = cursor;
            cursor += total ? ((counts.get(status) || 0) / total) * 100 : 0;
            const end = index === activeStatuses.length - 1 ? 100 : cursor;
            return `${statusPalette[status] || palette[index % palette.length]} ${start}% ${end}%`;
        });
        donut.classList.toggle('financial-status-donut--empty', total === 0);
        donut.style.background = total
            ? `conic-gradient(${segments.join(', ')})`
            : '';
        donut.setAttribute('aria-label', total
            ? activeStatuses.map(status => `${status}: ${counts.get(status)}`).join('; ')
            : 'No transactions in this view');
        legend.innerHTML = statuses.map((status, index) => {
            const count = counts.get(status) || 0;
            const share = total ? `${Math.round((count / total) * 100)}%` : '—';
            return `<li><i class="financial-status-swatch" style="--status-color:${statusPalette[status] || palette[index % palette.length]}" aria-hidden="true"></i><span>${escapeHTML(status)}</span><strong>${formatCount(count)}</strong><span class="financial-status-share">${share}</span></li>`;
        }).join('');
    }

    function render() {
        renderTransactions(getFilteredTransactions());
    }

    [searchInput, dateFilter, statusFilter, methodFilter, channelFilter].forEach(control => {
        control.addEventListener(control === searchInput ? 'input' : 'change', render);
    });

    function resetFilters() {
        searchInput.value = '';
        dateFilter.value = 'all';
        statusFilter.value = 'all';
        methodFilter.value = 'all';
        channelFilter.value = 'all';
        render();
    }

    resetButton.addEventListener('click', resetFilters);
    render();
});
