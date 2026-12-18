document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('[data-loyalty-report]');
    if (!page) return;

    const data = window.LOYALTY_REPORT_DATA || {};
    const members = Array.isArray(data.members) ? data.members : [];
    const events = Array.isArray(data.pointEvents) ? data.pointEvents : [];
    const rewards = Array.isArray(data.rewardCatalog) ? data.rewardCatalog : [];
    const pointValue = Math.max(0, Number(data.pointValueRsd) || 0);
    const { escapeHTML, formatCurrency, formatCount } = window.PaymentsUtils;

    function pointChange(event) {
        return Number(event.points_change ?? event.points) || 0;
    }

    function formatMonth(value) {
        const [year, month] = String(value || '').slice(0, 7).split('-').map(Number);
        if (!year || !month) return 'Date unavailable';
        return new Intl.DateTimeFormat('en-GB', { month: 'short', year: 'numeric' }).format(new Date(year, month - 1, 1));
    }

    function setMetric(id, value, currency = false) {
        const element = document.getElementById(id);
        if (!element) return;
        element.classList.toggle('loyalty-placeholder', value === 'Not available' || value === '—');
        element.textContent = currency ? formatCurrency(value) : value;
    }

    function setCaption(id, text) {
        const element = document.getElementById(id);
        if (element) element.textContent = text;
    }

    function eventsByMonth(source) {
        const months = [...new Set(source.map(event => String(event.date || '').slice(0, 7)).filter(value => /^\d{4}-\d{2}$/.test(value)))].sort();
        return months.map(month => {
            const monthEvents = source.filter(event => String(event.date || '').slice(0, 7) === month);
            const issuedEvents = monthEvents.filter(event => event.type === 'Issued');
            const redeemedEvents = monthEvents.filter(event => ['Reward', 'Discount'].includes(event.type));
            return {
                month,
                issued: issuedEvents.length ? issuedEvents.reduce((total, event) => total + pointChange(event), 0) : null,
                redeemed: redeemedEvents.length ? redeemedEvents.reduce((total, event) => total + Math.abs(pointChange(event)), 0) : null,
                issuedEvents: issuedEvents.length,
                redeemedEvents: redeemedEvents.length,
                credit: redeemedEvents.reduce((total, event) => total + (Number(event.amount_rsd) || 0), 0)
            };
        });
    }

    function renderOverviewComboChart(container, rows) {
        if (!container) return;
        if (!rows.length) {
            container.innerHTML = '<p class="loyalty-chart-empty-message">No point events recorded.</p>';
            container.setAttribute('aria-label', 'No point events recorded');
            return;
        }

        const width = Math.max(560, rows.length * 142);
        const height = 248;
        const left = 62;
        const right = 18;
        const top = 18;
        const bottom = 45;
        const plotHeight = height - top - bottom;
        const maxValue = Math.max(1, ...rows.flatMap(row => [row.issued, row.redeemed]).filter(value => value !== null));
        const grid = [0, 1, 2, 3].map(index => {
            const y = top + (plotHeight / 3) * index;
            const value = maxValue - (maxValue / 3) * index;
            return '<line x1="' + left + '" y1="' + y + '" x2="' + (width - right) + '" y2="' + y + '" class="loyalty-grid-line" />' +
                '<text x="' + (left - 9) + '" y="' + (y + 4) + '" class="loyalty-axis-label" text-anchor="end">' + formatCount(value) + '</text>';
        }).join('');
        const plotWidth = width - left - right;
        const xForIndex = index => left + ((index + .5) / rows.length) * plotWidth;
        const yForValue = value => top + plotHeight - (value / maxValue) * plotHeight;
        const bars = rows.map((row, index) => {
            if (row.issued === null) return '';
            const barHeight = Math.max(3, (row.issued / maxValue) * plotHeight);
            return '<rect x="' + (xForIndex(index) - 19) + '" y="' + (top + plotHeight - barHeight) + '" width="28" height="' + barHeight + '" rx="13" class="loyalty-issued-column" />';
        }).join('');
        const redeemedPoints = rows.map((row, index) => row.redeemed === null ? null : ({
            x: xForIndex(index) + 15,
            y: yForValue(row.redeemed),
            row
        })).filter(Boolean);
        const redeemedLine = redeemedPoints.length > 1
            ? '<polyline points="' + redeemedPoints.map(point => `${point.x},${point.y}`).join(' ') + '" class="loyalty-redeemed-line" />'
            : '';
        const redeemedMarkers = redeemedPoints.map(point =>
            '<circle cx="' + point.x + '" cy="' + point.y + '" r="5" class="loyalty-redeemed-point" />'
        ).join('');
        const labels = rows.map((row, index) =>
            '<text x="' + xForIndex(index) + '" y="' + (height - 18) + '" class="loyalty-axis-month" text-anchor="middle">' + escapeHTML(formatMonth(row.month)) + '</text>'
        ).join('');
        container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="Monthly points issued and redeemed">' +
            '<title>Monthly points issued and redeemed</title>' + grid + bars + redeemedLine + redeemedMarkers + labels + '</svg>';
        container.setAttribute('aria-label', rows.map(row =>
            `${formatMonth(row.month)}: issued ${row.issued === null ? 'Not available' : formatCount(row.issued)}, redeemed ${row.redeemed === null ? 'Not available' : formatCount(row.redeemed)}`
        ).join('; '));
    }

    function renderMonthlyPointBars(container, rows) {
        if (!container) return;
        if (!rows.length) {
            container.innerHTML = '<p class="loyalty-chart-empty-message">No redemptions recorded.</p>';
            container.setAttribute('aria-label', 'No redemptions recorded');
            return;
        }
        const maximum = Math.max(1, ...rows.map(row => row.redeemed));
        container.innerHTML = rows.map(row => {
            const height = Math.max(3, (row.redeemed / maximum) * 100);
            return '<div class="loyalty-month-column"><span class="loyalty-month-value">' + formatCount(row.redeemed) + ' points</span>' +
                '<div class="loyalty-month-track"><div class="loyalty-month-bar" style="height:' + height + '%" aria-hidden="true"></div></div>' +
                '<span class="loyalty-axis-month">' + escapeHTML(formatMonth(row.month)) + '</span>' +
                '<span class="loyalty-month-caption">' + formatCount(row.redeemedEvents) + (row.redeemedEvents === 1 ? ' event' : ' events') + '</span></div>';
        }).join('');
        container.setAttribute('aria-label', rows.map(row => `${formatMonth(row.month)}: ${formatCount(row.redeemed)} points redeemed`).join('; '));
    }

    function renderIssuedAreaChart(container, issuedEvents) {
        if (!container) return;
        if (!issuedEvents.length) {
            container.hidden = true;
            return;
        }
        const byDate = new Map();
        issuedEvents.forEach(event => {
            const date = String(event.date || '').slice(0, 10);
            if (!date) return;
            byDate.set(date, (byDate.get(date) || 0) + pointChange(event));
        });
        const rows = [...byDate.entries()].sort((left, right) => left[0].localeCompare(right[0]));
        const width = 720;
        const height = 236;
        const left = 56;
        const right = 20;
        const top = 16;
        const bottom = 38;
        const plotHeight = height - top - bottom;
        const plotWidth = width - left - right;
        const maximum = Math.max(1, ...rows.map(row => row[1]));
        const points = rows.map((row, index) => ({
            date: row[0],
            value: row[1],
            x: rows.length === 1 ? left + plotWidth / 2 : left + (index / (rows.length - 1)) * plotWidth,
            y: top + plotHeight - (row[1] / maximum) * plotHeight
        }));
        const line = points.map(point => `${point.x},${point.y}`).join(' ');
        const area = `${left},${top + plotHeight} ${line} ${left + plotWidth},${top + plotHeight}`;
        const marks = points.map(point => '<circle cx="' + point.x + '" cy="' + point.y + '" r="5" class="loyalty-redeemed-point" />').join('');
        container.hidden = false;
        container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="Points issued over time">' +
            '<polygon points="' + area + '" class="loyalty-area-fill" /><polyline points="' + line + '" class="loyalty-issued-line" />' + marks +
            points.map(point => '<text x="' + point.x + '" y="' + (height - 13) + '" class="loyalty-axis-month" text-anchor="middle">' + escapeHTML(point.date) + '</text>').join('') + '</svg>';
        container.setAttribute('aria-label', points.map(point => `${point.date}: ${formatCount(point.value)} points`).join('; '));
    }

    function renderOverview() {
        const issuedEvents = events.filter(event => event.type === 'Issued');
        const redeemedEvents = events.filter(event => ['Reward', 'Discount'].includes(event.type));
        const rows = eventsByMonth(events);
        const issuedTotal = issuedEvents.reduce((total, event) => total + pointChange(event), 0);
        const redeemedTotal = redeemedEvents.reduce((total, event) => total + Math.abs(pointChange(event)), 0);
        const grants = new Set(issuedEvents.map(e => e.grant_id));
        const history = window.REPORTS_TIMEFRAME_DATA.records;
        const restored = new Set(history.filter(e => e.type === 'Restored').map(e => e.purchase_id));
        const used = history
            .filter(e => ['Reward', 'Discount'].includes(e.type) && !restored.has(e.purchase_id))
            .flatMap(e => e.allocations || []).filter(a => grants.has(a.grant))
            .reduce((sum, a) => sum + a.qty, 0);
        const redemptionRate = issuedTotal > 0 ? `${((used / issuedTotal) * 100).toFixed(1)}%` : 'Not available';

        setMetric('loyaltyActiveMembers', formatCount(members.filter(m => m.status === 'Active').length));
        setMetric('loyaltyRedemptionRate', redemptionRate);
        setMetric('loyaltyIdentifiedMembers', formatCount(members.length));
        setMetric('loyaltyOverviewRedeemed', formatCount(redeemedTotal));
        setCaption('loyaltyOverviewCaption', `${formatCount(rows.length)} ${rows.length === 1 ? 'month' : 'months'} with point ledger activity`);

        const legend = document.getElementById('loyaltyOverviewLegend');
        if (legend) {
            legend.innerHTML = '<span><i class="loyalty-legend-swatch issued"></i>Points issued' + (issuedEvents.length ? '' : ' · Not recorded') + '</span>' +
                '<span><i class="loyalty-legend-swatch redeemed"></i>Points redeemed</span>';
        }
        renderOverviewComboChart(document.getElementById('loyaltyOverviewChart'), rows);

        const table = document.getElementById('loyaltyOverviewTable');
        const body = document.getElementById('loyaltyOverviewTableBody');
        const empty = document.getElementById('loyaltyOverviewEmpty');
        body.innerHTML = rows.map(row =>
            '<tr><td>' + escapeHTML(formatMonth(row.month)) + '</td>' +
            '<td>' + (row.issued === null ? 'Not available' : formatCount(row.issued)) + '</td>' +
            '<td>' + (row.redeemed === null ? 'Not available' : formatCount(row.redeemed)) + '</td></tr>'
        ).join('');
        table.hidden = rows.length === 0;
        empty.hidden = rows.length > 0;
    }

    function renderPointsIssued() {
        const issuedEvents = events.filter(event => event.type === 'Issued');
        const issuedTotal = issuedEvents.reduce((total, event) => total + pointChange(event), 0);
        const purchases = issuedEvents.filter(e => e.reason === 'Purchase');
        const purchaseIds = new Set(purchases.map(e => e.purchase_id.replace(/-\d+$/, '')));
        const average = purchaseIds.size ? purchases.reduce((sum, e) => sum + pointChange(e), 0) / purchaseIds.size : null;
        setMetric('issuedPointsTotal', issuedEvents.length ? formatCount(issuedTotal) : 'Not available');
        setMetric('issuedPointsAverage', average === null ? 'Not available' : `${average.toFixed(1)} points`);
        setMetric('issuedEventCount', formatCount(issuedEvents.length));
        setMetric('issuedPointValue', pointValue, true);
        const empty = document.getElementById('pointsIssuedEmpty');
        if (empty) empty.hidden = issuedEvents.length > 0;
        renderIssuedAreaChart(document.getElementById('pointsIssuedChart'), issuedEvents);
    }

    function renderPointsRedeemed() {
        const redeemedEvents = events.filter(event => ['Reward', 'Discount'].includes(event.type));
        const rows = eventsByMonth(redeemedEvents).map(row => ({
            ...row,
            redeemed: row.redeemed || 0,
            redeemedEvents: row.redeemedEvents || 0
        }));
        const redeemedTotal = redeemedEvents.reduce((total, event) => total + Math.abs(pointChange(event)), 0);
        const creditTotal = redeemedEvents.reduce((total, event) => total + (Number(event.amount_rsd) || 0), 0);
        const memberIds = new Set(redeemedEvents.map(event => event.member_id).filter(Boolean));
        const memberRate = members.length ? (memberIds.size / members.length) * 100 : null;

        setMetric('redeemedPointsTotal', formatCount(redeemedTotal));
        setMetric('redeemedEventCount', formatCount(redeemedEvents.length));
        setMetric('redeemedMemberRate', memberRate === null ? 'Not available' : `${memberRate.toFixed(1)}%`);
        setCaption('redeemedMemberRateCaption', memberRate === null
            ? 'No identified demo member records'
            : `${formatCount(memberIds.size)} of ${formatCount(members.length)} identified demo members`);
        setMetric('redeemedCreditTotal', creditTotal, true);
        setCaption('pointsRedeemedCaption', `${formatCount(redeemedEvents.length)} recorded ${redeemedEvents.length === 1 ? 'event' : 'events'}`);
        renderMonthlyPointBars(document.getElementById('pointsRedeemedChart'), rows);

        const table = document.getElementById('pointsRedeemedTable');
        const body = document.getElementById('pointsRedeemedTableBody');
        const empty = document.getElementById('pointsRedeemedEmpty');
        body.innerHTML = rows.map(row =>
            '<tr><td>' + escapeHTML(formatMonth(row.month)) + '</td>' +
            '<td>' + formatCount(row.redeemedEvents) + '</td>' +
            '<td>' + formatCount(row.redeemed) + '</td>' +
            '<td>' + escapeHTML(formatCurrency(row.credit)) + '</td></tr>'
        ).join('');
        table.hidden = rows.length === 0;
        empty.hidden = rows.length > 0;
    }

    function renderOutstandingPoints() {
        const balances = members.map(member => member.total);
        const recordedBalanceCount = balances.filter(value => value !== null && value !== undefined && Number.isFinite(Number(value))).length;
        const balancesComplete = balances.length > 0 && balances.every(value => value !== null && value !== undefined && Number.isFinite(Number(value)));
        const total = balancesComplete ? balances.reduce((sum, value) => sum + Number(value), 0) : null;
        setMetric('outstandingPointsTotal', total === null ? 'Not available' : formatCount(total));
        setMetric('outstandingPointsLiability', total === null ? 'Not available' : total * pointValue, total !== null);
        setMetric('outstandingPointValue', pointValue, true);
        setMetric('outstandingRecordedBalances', formatCount(recordedBalanceCount));
    }

    function renderRewardRedemption() {
        const catalogEvents = events.filter(event => event.type === 'Reward' && data.realized.includes(event.purchase_id));
        const byReward = new Map();
        catalogEvents.forEach(event => {
            const reward = rewards.find(item => String(item.id) === String(event.reward_id));
            const id = String(event.reward_id);
            const row = byReward.get(id) || {
                id,
                name: reward?.name || event.reward_name || `Reward ${id}`,
                redemptions: 0,
                points: 0
            };
            row.redemptions += 1;
            row.points += Math.abs(pointChange(event));
            byReward.set(id, row);
        });
        const rows = [...byReward.values()].sort((left, right) => right.redemptions - left.redemptions);
        const topReward = rows[0]?.name || 'Not available';
        const totalPoints = rows.reduce((total, row) => total + row.points, 0);
        setMetric('topRedeemedReward', topReward);
        setMetric('rewardCatalogTotal', formatCount(rewards.length));
        setMetric('catalogRedemptionCount', formatCount(catalogEvents.length));
        setMetric('rewardPointsSpent', formatCount(totalPoints));

        const chart = document.getElementById('rewardRedemptionChart');
        const maxCount = Math.max(1, ...rows.map(row => row.redemptions));
        if (chart) {
            chart.innerHTML = rows.length ? rows.map(row => {
                const width = Math.max(2, (row.redemptions / maxCount) * 100);
                return '<div class="loyalty-rank-row"><div class="loyalty-rank-heading"><span>' + escapeHTML(row.name) +
                    '</span><strong>' + formatCount(row.redemptions) + '</strong></div><div class="loyalty-rank-track"><i style="width:' + width + '%" aria-hidden="true"></i></div></div>';
            }).join('') : '<p class="loyalty-chart-empty-message">No catalog reward redemptions recorded.</p>';
            chart.setAttribute('aria-label', rows.length
                ? rows.map(row => `${row.name}: ${formatCount(row.redemptions)} redemptions`).join('; ')
                : 'No catalog reward redemptions recorded');
        }

        const table = document.getElementById('rewardRedemptionTable');
        const body = document.getElementById('rewardRedemptionTableBody');
        const empty = document.getElementById('rewardRedemptionEmpty');
        body.innerHTML = rows.map(row =>
            '<tr><td>' + escapeHTML(row.name) + '</td><td>' + formatCount(row.redemptions) + '</td><td>' + formatCount(row.points) + '</td></tr>'
        ).join('');
        table.hidden = rows.length === 0;
        empty.hidden = rows.length > 0;
    }

    const renderers = {
        loyalty_overview: renderOverview,
        points_issued: renderPointsIssued,
        points_redeemed: renderPointsRedeemed,
        outstanding_points: renderOutstandingPoints,
        reward_redemption: renderRewardRedemption
    };
    const render = renderers[page.dataset.loyaltyReport];
    if (render) render();
});
