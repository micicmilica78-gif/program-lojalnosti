document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('[data-report-page]');
    if (!page) return;

    const reportData = window.SALES_REPORT_DATA || {};
    const transactions = Array.isArray(reportData.transactions) ? reportData.transactions : [];
    const products = Array.isArray(reportData.products) ? reportData.products : [];
    const { escapeHTML, formatCurrency, formatCount } = window.PaymentsUtils;
    const dateFilter = document.getElementById('reportDateFilter');
    const channelFilter = document.getElementById('reportChannelFilter');
    const itemMetricFilter = document.getElementById('itemSalesMetricFilter');

    function formatReportDate(value, options = { day: 'numeric', month: 'short', year: 'numeric' }) {
        const date = new Date(`${value}T12:00:00`);
        if (Number.isNaN(date.getTime())) return 'Date unavailable';
        return new Intl.DateTimeFormat('en-GB', options).format(date);
    }

    const availableDates = [...new Set(transactions.map(transaction =>
        String(transaction.date || '').slice(0, 10)
    ).filter(Boolean))].sort().reverse();
    if (dateFilter) {
        availableDates.forEach(date => {
            const option = document.createElement('option');
            option.value = date;
            option.textContent = formatReportDate(date);
            dateFilter.append(option);
        });
    }

    function filteredTransactions() {
        const selectedDate = dateFilter?.value || 'all';
        const selectedChannel = channelFilter?.value || 'all';
        return transactions.filter(transaction =>
            (selectedDate === 'all' || String(transaction.date || '').slice(0, 10) === selectedDate) &&
            (selectedChannel === 'all' || transaction.channel === selectedChannel)
        );
    }

    function updateFilterListeners(render) {
        [dateFilter, channelFilter, itemMetricFilter].filter(Boolean).forEach(control =>
            control.addEventListener('change', render)
        );
    }

    function updateCaption(elementId, recordCount) {
        const caption = document.getElementById(elementId);
        if (!caption) return;
        const channel = channelFilter?.value || 'all';
        caption.textContent = `${formatCount(recordCount)} completed ${recordCount === 1 ? 'order' : 'orders'} · ${channel === 'all' ? 'all channels' : channel}`;
    }

    function sum(records, field) {
        return records.reduce((total, record) => total + (Number(record[field]) || 0), 0);
    }

    function completedTransactions(records) {
        return records.filter(transaction => transaction.status === 'Completed');
    }

    function orderCount(records) {
        return new Set(records.map(transaction => transaction.reference || transaction.id)).size;
    }

    function setMetric(id, value, currency = false) {
        const element = document.getElementById(id);
        if (!element) return;
        element.classList.toggle('sales-metric-placeholder', value === 'Not available' || value === '—');
        element.textContent = currency ? formatCurrency(value) : value;
    }

    function groupCompletedByDay(records) {
        const completed = completedTransactions(records);
        const dates = [...new Set(records.map(transaction => String(transaction.date || '').slice(0, 10)).filter(Boolean))].sort();
        return dates.map(date => {
            const dateRecords = completed.filter(transaction => String(transaction.date || '').slice(0, 10) === date);
            return {
                date,
                count: orderCount(dateRecords),
                revenue: sum(dateRecords, 'amount_rsd')
            };
        });
    }

    function renderDateLineChart(container, days, label) {
        if (!container) return;
        if (!days.length) {
            container.innerHTML = '<p class="sales-chart-no-data">No recorded dates in this view.</p>';
            container.setAttribute('aria-label', 'No recorded dates in this view');
            return;
        }

        const width = 720;
        const height = 246;
        const left = 78;
        const right = 18;
        const top = 20;
        const bottom = 44;
        const plotWidth = width - left - right;
        const plotHeight = height - top - bottom;
        const maximum = Math.max(1, ...days.map(day => day.revenue));
        const points = days.map((day, index) => ({
            ...day,
            x: days.length < 2 ? left + plotWidth / 2 : left + (index / (days.length - 1)) * plotWidth,
            y: top + plotHeight - (day.revenue / maximum) * plotHeight
        }));
        const grid = [0, 1, 2, 3].map(index => {
            const y = top + (plotHeight / 3) * index;
            const value = maximum - (maximum / 3) * index;
            return '<line x1="' + left + '" y1="' + y + '" x2="' + (width - right) + '" y2="' + y + '" class="sales-line-grid" />' +
                '<text x="' + (left - 9) + '" y="' + (y + 4) + '" class="sales-line-axis" text-anchor="end">' + escapeHTML(formatCurrency(value)) + '</text>';
        }).join('');
        const polyline = points.map(point => `${point.x},${point.y}`).join(' ');
        const markers = points.map(point =>
            '<circle cx="' + point.x + '" cy="' + point.y + '" r="5" class="sales-line-point" />' +
            '<text x="' + point.x + '" y="' + (height - 18) + '" class="sales-line-date" text-anchor="middle">' +
            escapeHTML(formatReportDate(point.date, { day: 'numeric', month: 'short' })) + '</text>'
        ).join('');

        container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="' + escapeHTML(label) + '">' +
            '<title>' + escapeHTML(label) + '</title>' + grid +
            '<polyline points="' + polyline + '" class="sales-trend-line" />' + markers + '</svg>';
        container.setAttribute('aria-label', points.map(point =>
            `${formatReportDate(point.date)}: ${formatCurrency(point.revenue)}`
        ).join('; '));
    }

    function renderVerticalButtonChart(container, items, valueFormatter) {
        if (!container) return;
        const maxValue = Math.max(0, ...items.map(item => item.value));
        container.innerHTML = items.length ? items.map(item => {
            const height = maxValue > 0 ? Math.max(3, (item.value / maxValue) * 100) : 3;
            return '<div class="sales-chart-column">' +
                '<span class="sales-chart-value">' + escapeHTML(valueFormatter(item.value)) + '</span>' +
                '<div class="sales-chart-track"><div class="sales-chart-bar" style="height:' + height + '%" aria-hidden="true"></div></div>' +
                '<span class="sales-chart-date">' + escapeHTML(item.label) + '</span>' +
                '<span class="sales-chart-count">' + escapeHTML(item.caption || '') + '</span>' +
                '</div>';
        }).join('') : '<p class="sales-chart-no-data">No recorded data in this view.</p>';
        container.setAttribute('aria-label', items.length
            ? items.map(item => `${item.label}: ${valueFormatter(item.value)}`).join('; ')
            : 'No recorded data in this view');
    }

    function renderHorizontalButtonChart(container, items, valueFormatter) {
        if (!container) return;
        const maxValue = Math.max(0, ...items.map(item => item.value));
        container.innerHTML = items.length ? items.map(item => {
            const width = maxValue > 0 ? Math.max(1, (item.value / maxValue) * 100) : 1;
            return '<div class="sales-rank-row">' +
                '<div class="sales-rank-heading"><span class="sales-rank-label">' + escapeHTML(item.label) +
                '</span><span class="sales-rank-value">' + escapeHTML(valueFormatter(item.value)) + '</span></div>' +
                '<div class="sales-rank-track"><div class="sales-rank-button" style="width:' + width + '%" aria-hidden="true"></div></div>' +
                (item.caption ? '<span class="sales-rank-caption">' + escapeHTML(item.caption) + '</span>' : '') +
                '</div>';
        }).join('') : '<p class="sales-chart-no-data">No recorded data in this view.</p>';
        container.setAttribute('aria-label', items.length
            ? items.map(item => `${item.label}: ${valueFormatter(item.value)}`).join('; ')
            : 'No recorded data in this view');
    }

    function renderSalesSummary() {
        const records = completedTransactions(filteredTransactions());
        const revenue = sum(records, 'amount_rsd');
        const orders = orderCount(records);
        const members = records.filter(record => record.member_id);
        const memberOrders = orderCount(members);
        const sales = sum(members, 'amount_rsd');
        const buyers = new Set(members.map(row => row.member_id)).size;
        setMetric('memberRevenue', sales, true);
        setMetric('memberRevenueShare', revenue ? (sales * 100 / revenue).toFixed(1) + '% of total sales' : 'Share unavailable');
        setMetric('memberAov', memberOrders ? sales / memberOrders : '—', Boolean(memberOrders));
        setMetric('memberFrequency', buyers ? (memberOrders / buyers).toFixed(2) : '—');
        setMetric('salesRevenueTotal', revenue, true);
        setMetric('salesOrderCount', formatCount(orders));
        if (orders) setMetric('salesAverageOrderValue', revenue / orders, true);
        else setMetric('salesAverageOrderValue', 'Not available');
        updateCaption('salesSummaryCaption', orders);

        const days = groupCompletedByDay(filteredTransactions());
        renderDateLineChart(document.getElementById('salesSummaryLineChart'), days, 'Revenue over time');

        const body = document.getElementById('salesSummaryTableBody');
        const foot = document.getElementById('salesSummaryTableFoot');
        const table = document.getElementById('salesSummaryTable');
        const empty = document.getElementById('salesSummaryEmpty');
        const rows = days.filter(day => day.count > 0);
        body.innerHTML = rows.map(day =>
            '<tr><td>' + escapeHTML(formatReportDate(day.date)) + '</td>' +
            '<td>' + formatCount(day.count) + '</td>' +
            '<td><strong>' + escapeHTML(formatCurrency(day.revenue)) + '</strong></td>' +
            '<td>' + escapeHTML(formatCurrency(day.count ? day.revenue / day.count : 0)) + '</td></tr>'
        ).join('');
        foot.innerHTML = rows.length
            ? '<tr><th scope="row">Total</th><td>' + formatCount(orders) + '</td>' +
                '<td><strong>' + escapeHTML(formatCurrency(revenue)) + '</strong></td>' +
                '<td>' + escapeHTML(formatCurrency(orders ? revenue / orders : 0)) + '</td></tr>'
            : '';
        table.hidden = rows.length === 0;
        empty.hidden = rows.length > 0;
    }

    function monthKey(value) {
        const dateValue = String(value || '').slice(0, 7);
        return /^\d{4}-\d{2}$/.test(dateValue) ? dateValue : '';
    }

    function shiftMonth(month, offset) {
        const [year, monthNumber] = month.split('-').map(Number);
        const shifted = new Date(year, monthNumber - 1 + offset, 1);
        return `${shifted.getFullYear()}-${String(shifted.getMonth() + 1).padStart(2, '0')}`;
    }

    function monthLabel(month) {
        const [year, monthNumber] = month.split('-').map(Number);
        return new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' }).format(new Date(year, monthNumber - 1, 1));
    }

    function monthDays(records) {
        const byDay = new Map();
        records.forEach(transaction => {
            const day = Number(String(transaction.date || '').slice(8, 10));
            if (!day) return;
            const current = byDay.get(day) || { day, revenue: 0, orders: 0 };
            if (transaction.status === 'Completed') {
                current.revenue += Number(transaction.amount_rsd) || 0;
                current.orders += 1;
            }
            byDay.set(day, current);
        });
        return byDay;
    }

    function renderPeriodComparisonChart(container, currentMonth, previousMonth, currentDays, previousDays) {
        if (!container) return;
        const width = 720;
        const height = 246;
        const left = 76;
        const right = 18;
        const top = 20;
        const bottom = 38;
        const plotWidth = width - left - right;
        const plotHeight = height - top - bottom;
        const maxDay = Math.max(...[...currentDays.keys(), ...previousDays.keys()], 1);
        const maximum = Math.max(1, ...[...currentDays.values(), ...previousDays.values()].map(point => point.revenue));
        const grid = [0, 1, 2, 3].map(index => {
            const y = top + (plotHeight / 3) * index;
            const value = maximum - (maximum / 3) * index;
            return '<line x1="' + left + '" y1="' + y + '" x2="' + (width - right) + '" y2="' + y + '" class="sales-line-grid" />' +
                '<text x="' + (left - 9) + '" y="' + (y + 4) + '" class="sales-line-axis" text-anchor="end">' + escapeHTML(formatCurrency(value)) + '</text>';
        }).join('');
        const xForDay = day => left + ((day - 1) / Math.max(1, maxDay - 1)) * plotWidth;
        const yForRevenue = revenue => top + plotHeight - (revenue / maximum) * plotHeight;
        const seriesMarkup = (days, className) => {
            const points = [...days.values()].sort((a, b) => a.day - b.day);
            if (!points.length) return '';
            const line = points.map(point => `${xForDay(point.day)},${yForRevenue(point.revenue)}`).join(' ');
            return '<polyline points="' + line + '" class="sales-trend-line ' + className + '" />' +
                points.map(point => '<circle cx="' + xForDay(point.day) + '" cy="' + yForRevenue(point.revenue) + '" r="4.5" class="sales-line-point ' + className + '" />').join('');
        };
        const dayLabels = [...new Set([...currentDays.keys(), ...previousDays.keys()])].sort((a, b) => a - b);
        const labels = dayLabels.map(day => '<text x="' + xForDay(day) + '" y="' + (height - 12) + '" class="sales-line-date" text-anchor="middle">' + day + '</text>').join('');
        const currentLine = seriesMarkup(currentDays, 'current');
        const previousLine = seriesMarkup(previousDays, 'previous');

        container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="Daily revenue comparison between ' + escapeHTML(monthLabel(currentMonth)) + ' and ' + escapeHTML(monthLabel(previousMonth)) + '">' +
            '<title>Daily revenue by calendar month</title>' + grid + currentLine + previousLine + labels + '</svg>';
        container.setAttribute('aria-label', `${monthLabel(currentMonth)}: ${formatCurrency([...currentDays.values()].reduce((total, day) => total + day.revenue, 0))}; ${monthLabel(previousMonth)}: ${previousDays.size ? formatCurrency([...previousDays.values()].reduce((total, day) => total + day.revenue, 0)) : 'Not available'}`);
    }

    function renderSalesTrends() {
        const records = transactions.filter(transaction =>
            !channelFilter || channelFilter.value === 'all' || transaction.channel === channelFilter.value
        );
        const transactionDates = transactions.map(transaction => String(transaction.date || '').slice(0, 10)).filter(Boolean).sort();
        const currentMonth = monthKey(transactionDates[transactionDates.length - 1]) || monthKey(new Date().toISOString());
        const previousMonth = shiftMonth(currentMonth, -1);
        const currentRecords = records.filter(transaction => monthKey(transaction.date) === currentMonth);
        const previousRecords = records.filter(transaction => monthKey(transaction.date) === previousMonth);
        const currentCompleted = completedTransactions(currentRecords);
        const previousCompleted = completedTransactions(previousRecords);
        const currentRevenue = currentRecords.length ? sum(currentCompleted, 'amount_rsd') : null;
        const previousRevenue = previousRecords.length ? sum(previousCompleted, 'amount_rsd') : null;
        const currentDays = monthDays(currentRecords);
        const previousDays = monthDays(previousRecords);
        const growth = currentRevenue !== null && previousRevenue > 0
            ? ((currentRevenue - previousRevenue) / previousRevenue) * 100
            : null;

        if (currentRevenue === null) setMetric('trendCurrentRevenue', 'Not available');
        else setMetric('trendCurrentRevenue', currentRevenue, true);
        if (previousRevenue === null) setMetric('trendPreviousRevenue', 'Not available');
        else setMetric('trendPreviousRevenue', formatCurrency(previousRevenue));
        setMetric('trendGrowthRate', growth === null ? 'Not available' : `${growth > 0 ? '+' : ''}${growth.toFixed(1)}%`);
        setMetric('trendCurrentOrders', formatCount(orderCount(currentCompleted)));
        setMetric('trendCurrentMonthCaption', monthLabel(currentMonth));
        setMetric('trendPreviousMonthCaption', previousRecords.length ? monthLabel(previousMonth) : 'No previous-month demo records');
        setMetric('trendGrowthCaption', growth === null ? 'Requires previous-month revenue above zero' : `Compared with ${monthLabel(previousMonth)}`);
        updateCaption('salesTrendsCaption', orderCount(currentCompleted));

        const legend = document.getElementById('salesTrendsLegend');
        if (legend) {
            legend.innerHTML = '<span><i class="sales-legend-swatch current"></i>' + escapeHTML(monthLabel(currentMonth)) +
                (currentDays.size ? '' : ' · No data') + '</span>' +
                '<span><i class="sales-legend-swatch previous"></i>' + escapeHTML(monthLabel(previousMonth)) +
                (previousDays.size ? '' : ' · No data') + '</span>';
        }
        renderPeriodComparisonChart(document.getElementById('salesTrendsLineChart'), currentMonth, previousMonth, currentDays, previousDays);

        const table = document.getElementById('salesTrendsTable');
        const body = document.getElementById('salesTrendsTableBody');
        const empty = document.getElementById('salesTrendsEmpty');
        const days = [...new Set([...currentDays.keys(), ...previousDays.keys()])].sort((a, b) => a - b);
        body.innerHTML = days.map(day => {
            const current = currentDays.get(day);
            const previous = previousDays.get(day);
            return '<tr><td>' + day + '</td>' +
                '<td>' + escapeHTML(current ? formatCurrency(current.revenue) : '—') + '</td>' +
                '<td>' + escapeHTML(previous ? formatCurrency(previous.revenue) : previousRecords.length ? '—' : 'Not available') + '</td></tr>';
        }).join('');
        table.hidden = days.length === 0;
        empty.hidden = days.length > 0;
    }

    function findProduct(item) {
        const sku = String(item.sku || '').toLowerCase();
        const name = String(item.name || '').toLowerCase();
        return products.find(product => String(product.sku || '').toLowerCase() === sku) ||
            products.find(product => String(product.name || '').toLowerCase() === name) || null;
    }

    function transactionItems(records) {
        const items = new Map();
        completedTransactions(records).forEach(transaction => {
            (transaction.items || []).forEach(item => {
                const key = String(item.sku || item.name || 'Unidentified item');
                const quantity = Number(item.quantity) || 0;
                const unitPrice = Number(item.unit_price_rsd) || 0;
                const current = items.get(key) || {
                    key,
                    name: item.name || 'Unidentified item',
                    sku: item.sku || 'Not recorded',
                    quantity: 0,
                    revenue: 0,
                    transactionIds: new Set()
                };
                current.quantity += quantity;
                current.revenue += quantity * unitPrice;
                current.transactionIds.add(transaction.reference || transaction.id);
                items.set(key, current);
            });
        });
        return [...items.values()].map(item => ({
            ...item,
            transactionCount: item.transactionIds.size
        }));
    }

    function renderItemSales() {
        const records = filteredTransactions();
        const completed = completedTransactions(records);
        const items = transactionItems(records);
        const units = items.reduce((total, item) => total + item.quantity, 0);
        const revenue = items.reduce((total, item) => total + item.revenue, 0);
        const metric = itemMetricFilter?.value || 'revenue';
        const rankedItems = [...items].sort((left, right) =>
            (metric === 'quantity' ? right.quantity - left.quantity : right.revenue - left.revenue)
        ).slice(0, 10);

        setMetric('itemUnitsSold', formatCount(units));
        setMetric('itemCountSold', formatCount(items.length));
        setMetric('itemLineSales', revenue, true);
        setMetric('itemTransactionCount', formatCount(orderCount(completed)));
        updateCaption('itemSalesCaption', orderCount(completed));
        renderHorizontalButtonChart(document.getElementById('itemSalesChart'), rankedItems.map(item => ({
            label: item.name,
            value: metric === 'quantity' ? item.quantity : item.revenue,
            caption: metric === 'quantity'
                ? `${formatCurrency(item.revenue)} revenue`
                : `${formatCount(item.quantity)} ${item.quantity === 1 ? 'unit' : 'units'}`
        })), metric === 'quantity' ? value => `${formatCount(value)} units` : formatCurrency);

        const body = document.getElementById('itemSalesTableBody');
        const table = document.getElementById('itemSalesTable');
        const empty = document.getElementById('itemSalesEmpty');
        body.innerHTML = [...items].sort((left, right) => right.revenue - left.revenue).map(item =>
            '<tr><td><span class="sales-table-primary">' + escapeHTML(item.name) +
                '</span><span class="sales-table-secondary">' + escapeHTML(item.sku) + '</span></td>' +
                '<td>' + formatCount(item.quantity) + '</td>' +
                '<td>' + escapeHTML(formatCurrency(item.revenue)) + '</td>' +
                '<td>Not available</td></tr>'
        ).join('');
        table.hidden = items.length === 0;
        empty.hidden = items.length > 0;
    }

    function renderCategorySales() {
        const records = filteredTransactions();
        const categoryMap = new Map();
        completedTransactions(records).forEach(transaction => {
            (transaction.items || []).forEach(item => {
                const product = findProduct(item);
                const categoryName = product?.category || 'Uncategorized';
                const quantity = Number(item.quantity) || 0;
                const unitPrice = Number(item.unit_price_rsd) || 0;
                const current = categoryMap.get(categoryName) || {
                    name: categoryName,
                    quantity: 0,
                    revenue: 0,
                    products: new Set(),
                    transactionIds: new Set()
                };
                current.quantity += quantity;
                current.revenue += quantity * unitPrice;
                current.products.add(item.name || 'Unidentified item');
                current.transactionIds.add(transaction.reference || transaction.id);
                categoryMap.set(categoryName, current);
            });
        });

        const rows = [...categoryMap.values()].sort((left, right) => right.revenue - left.revenue);
        const totalRevenue = rows.reduce((total, category) => total + category.revenue, 0);
        setMetric('categoryCountSold', formatCount(rows.length));
        setMetric('categoryLineSales', totalRevenue, true);
        setMetric('categoryTopProfit', 'Not available');
        setMetric('categoryProfitCaption', 'Product cost data not configured');
        updateCaption('categorySalesCaption', orderCount(completedTransactions(records)));

        const palette = ['#285f9b', '#3978b9', '#568fca', '#78a7d8', '#9fc2e4', '#bfd5eb', '#426f9e', '#6b8eaf'];
        const donut = document.getElementById('categorySalesDonut');
        const legend = document.getElementById('categorySalesLegend');
        if (donut) {
            let offset = 0;
            const stops = rows.map((category, index) => {
                const share = totalRevenue ? (category.revenue / totalRevenue) * 100 : 0;
                const start = offset;
                offset += share;
                return `${palette[index % palette.length]} ${start}% ${offset}%`;
            });
            donut.style.background = totalRevenue ? `conic-gradient(${stops.join(', ')})` : 'conic-gradient(#e9edf2 0% 100%)';
            donut.setAttribute('aria-label', rows.length
                ? rows.map(category => `${category.name}: ${totalRevenue ? ((category.revenue / totalRevenue) * 100).toFixed(1) : '0'}%`).join('; ')
                : 'No category sales in this view');
        }
        setMetric('categoryDonutTotal', totalRevenue, true);
        if (legend) legend.innerHTML = rows.map((category, index) => {
            const share = totalRevenue ? (category.revenue / totalRevenue) * 100 : 0;
            const color = palette[index % palette.length];
            return '<li><span class="sales-donut-legend-label"><i style="background-color:' + color + '" aria-hidden="true"></i>' +
                escapeHTML(category.name) + '</span><span>' + share.toFixed(1) + '% · ' + escapeHTML(formatCurrency(category.revenue)) + '</span></li>';
        }).join('');

        const body = document.getElementById('categorySalesTableBody');
        const table = document.getElementById('categorySalesTable');
        const empty = document.getElementById('categorySalesEmpty');
        body.innerHTML = rows.map(category => {
            const share = totalRevenue ? (category.revenue / totalRevenue) * 100 : 0;
            return '<tr><td>' + escapeHTML(category.name) + '</td>' +
                '<td>' + share.toFixed(1) + '%</td>' +
                '<td>' + escapeHTML(formatCurrency(category.revenue)) + '</td>' +
                '<td>Not available</td></tr>';
        }).join('');
        table.hidden = rows.length === 0;
        empty.hidden = rows.length > 0;
    }

    function renderGroupedRevenueChart(container, rows) {
        if (!container) return;
        const maxValue = Math.max(0, ...rows.flatMap(row => [row.withPromotion, row.withoutPromotion]));
        container.innerHTML = rows.length ? rows.map(row => {
            const withHeight = maxValue ? Math.max(2, (row.withPromotion / maxValue) * 100) : 2;
            const withoutHeight = maxValue ? Math.max(2, (row.withoutPromotion / maxValue) * 100) : 2;
            return '<div class="sales-grouped-channel">' +
                '<div class="sales-grouped-columns">' +
                    '<div class="sales-grouped-column"><span>' + escapeHTML(formatCurrency(row.withPromotion)) + '</span><div class="sales-grouped-track"><i class="with-promotion" style="height:' + withHeight + '%"></i></div></div>' +
                    '<div class="sales-grouped-column"><span>' + escapeHTML(formatCurrency(row.withoutPromotion)) + '</span><div class="sales-grouped-track"><i class="without-promotion" style="height:' + withoutHeight + '%"></i></div></div>' +
                '</div><strong>' + escapeHTML(row.channel) + '</strong>' +
                '</div>';
        }).join('') : '<p class="sales-chart-no-data">No completed orders in this view.</p>';
        container.setAttribute('aria-label', rows.length
            ? rows.map(row => `${row.channel}: with promotion ${formatCurrency(row.withPromotion)}, without promotion ${formatCurrency(row.withoutPromotion)}`).join('; ')
            : 'No completed orders in this view');
    }

    function renderDiscountPerformance() {
        const records = completedTransactions(filteredTransactions());
        const channels = [...new Set(records.map(transaction => transaction.channel).filter(Boolean))].sort();
        const rows = channels.map(channel => {
            const channelRecords = records.filter(transaction => transaction.channel === channel);
            const withPromotion = channelRecords.filter(transaction => Number(transaction.promotion_discount_rsd) > 0);
            const withoutPromotion = channelRecords.filter(transaction => Number(transaction.promotion_discount_rsd) <= 0);
            return {
                channel,
                withPromotion: sum(withPromotion, 'amount_rsd'),
                withoutPromotion: sum(withoutPromotion, 'amount_rsd'),
                discountAmount: sum(withPromotion, 'promotion_discount_rsd'),
                discountedOrders: orderCount(withPromotion)
            };
        });
        const discountAmount = rows.reduce((total, row) => total + row.discountAmount, 0);
        const revenueWithPromotion = rows.reduce((total, row) => total + row.withPromotion, 0);
        const discountedOrders = rows.reduce((total, row) => total + row.discountedOrders, 0);

        setMetric('discountAppliedTotal', discountAmount, true);
        setMetric('discountConversionRate', 'Not available');
        setMetric('discountTransactionCount', formatCount(discountedOrders));
        setMetric('discountPromotedSales', revenueWithPromotion, true);
        updateCaption('discountPerformanceCaption', orderCount(records));

        const legend = document.getElementById('discountPerformanceLegend');
        if (legend) legend.innerHTML = '<span><i class="sales-legend-swatch with-promotion"></i>With promotion</span>' +
            '<span><i class="sales-legend-swatch without-promotion"></i>Without promotion</span>';
        renderGroupedRevenueChart(document.getElementById('discountPerformanceChart'), rows);

        const table = document.getElementById('discountPerformanceTable');
        const body = document.getElementById('discountPerformanceTableBody');
        const empty = document.getElementById('discountPerformanceEmpty');
        body.innerHTML = rows.map(row =>
            '<tr><td>' + escapeHTML(row.channel) + '</td>' +
            '<td>' + escapeHTML(formatCurrency(row.withPromotion)) + '</td>' +
            '<td>' + escapeHTML(formatCurrency(row.withoutPromotion)) + '</td>' +
            '<td>' + escapeHTML(formatCurrency(row.discountAmount)) + '</td></tr>'
        ).join('');
        table.hidden = rows.length === 0;
        empty.hidden = rows.length > 0;
    }

    const pageRenderers = {
        sales_summary: renderSalesSummary,
        sales_trends: renderSalesTrends,
        item_sales: renderItemSales,
        category_sales: renderCategorySales,
        discount_performance: renderDiscountPerformance
    };
    const render = pageRenderers[page.dataset.reportPage];
    if (!render) return;
    updateFilterListeners(render);
    render();
});
