document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('[data-customer-report]');
    if (!page) return;

    const reportData = window.CUSTOMER_ANALYTICS_DATA || {};
    const members = Array.isArray(reportData.members) ? reportData.members : [];
    const transactions = Array.isArray(reportData.transactions) ? reportData.transactions : [];
    const membershipLevels = Array.isArray(reportData.membershipLevels) ? reportData.membershipLevels : [];
    const { escapeHTML, formatCount } = window.PaymentsUtils;
    const { setText } = window.AppUtils;
    const monthFormatter = new Intl.DateTimeFormat('en-GB', {
        month: 'short', year: 'numeric', timeZone: 'UTC'
    });
    const activityFormatter = new Intl.DateTimeFormat('en-GB', {
        weekday: 'short', hour: '2-digit', hourCycle: 'h23', timeZone: 'Europe/Belgrade'
    });

    function countText(value) {
        return formatCount(value);
    }

    function completedOrders() {
        return transactions.filter(transaction => transaction.status === 'Completed');
    }

    function memberId(transaction) {
        if (transaction.member_id) return transaction.member_id;
        const customer = String(transaction.customer || '');
        const match = customer.match(/^Member\s*#\s*(.+)$/i);
        return match ? match[1].trim() : null;
    }

    function uniqueOrders(records) {
        return new Set(records.map(transaction => transaction.reference || transaction.id).filter(Boolean)).size;
    }

    function dateParts(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return null;
        const parts = new Intl.DateTimeFormat('en-CA', {
            year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Europe/Belgrade'
        }).formatToParts(date);
        const result = Object.fromEntries(parts.map(part => [part.type, part.value]));
        return { year: result.year, month: result.month, day: result.day };
    }

    function monthKey(value) {
        const parts = dateParts(value);
        return parts ? `${parts.year}-${parts.month}` : null;
    }

    function monthLabel(key) {
        const date = new Date(`${key}-01T00:00:00Z`);
        return Number.isNaN(date.getTime()) ? 'Date unavailable' : monthFormatter.format(date);
    }

    function previousMonthKey(key, offset) {
        const date = new Date(`${key}-01T00:00:00Z`);
        date.setUTCMonth(date.getUTCMonth() + offset);
        return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}`;
    }

    function renderActivityHeatmap() {
        const grid = Array.from({ length: 7 }, () => Array(24).fill(0));
        const weekdayIndex = new Map([
            ['Mon', 0], ['Tue', 1], ['Wed', 2], ['Thu', 3], ['Fri', 4], ['Sat', 5], ['Sun', 6]
        ]);
        let maximum = 0;

        completedOrders().forEach(transaction => {
            const date = new Date(transaction.date);
            if (Number.isNaN(date.getTime())) return;
            const parts = Object.fromEntries(activityFormatter.formatToParts(date).map(part => [part.type, part.value]));
            const row = weekdayIndex.get(parts.weekday);
            const hour = Number(parts.hour);
            if (row === undefined || !Number.isInteger(hour) || hour < 0 || hour > 23) return;
            grid[row][hour] += 1;
            maximum = Math.max(maximum, grid[row][hour]);
        });

        const head = document.getElementById('customerActivityHeatmapHead');
        const body = document.getElementById('customerActivityHeatmapBody');
        if (!head || !body) return;

        head.innerHTML = '<tr><th scope="col">Weekday</th>' + Array.from({ length: 24 }, (_, hour) =>
            `<th scope="col" aria-label="${String(hour).padStart(2, '0')}:00">${String(hour).padStart(2, '0')}</th>`
        ).join('') + '</tr>';

        const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
        body.innerHTML = weekdays.map((weekday, row) => '<tr><th scope="row">' + weekday + '</th>' +
            grid[row].map((count, hour) => {
                const intensity = maximum ? (count / maximum).toFixed(3) : '0';
                const label = `${weekday}, ${String(hour).padStart(2, '0')}:00 — ${count} completed ${count === 1 ? 'order' : 'orders'}`;
                return `<td data-count="${count}" style="--activity-intensity:${intensity}" aria-label="${escapeHTML(label)}" title="${escapeHTML(label)}">${count || ''}</td>`;
            }).join('') + '</tr>').join('');

        const orderCount = uniqueOrders(completedOrders());
        setText('customerActivityHeatmapCaption', `${countText(orderCount)} completed orders · local time in Belgrade`);
    }

    function renderRetentionCohorts() {
        const grouped = new Map();
        const allCompleted = completedOrders();
        allCompleted.forEach(transaction => {
            const id = memberId(transaction);
            const key = monthKey(transaction.date);
            if (!id || !key) return;
            const current = grouped.get(id);
            if (!current || key < current) grouped.set(id, key);
        });

        const cohorts = new Map();
        grouped.forEach((key, id) => {
            if (!cohorts.has(key)) cohorts.set(key, new Set());
            cohorts.get(key).add(id);
        });
        const representedMonths = new Set(allCompleted.map(transaction => monthKey(transaction.date)).filter(Boolean));
        const body = document.getElementById('retentionCohortTableBody');
        if (body) {
            const rows = [...cohorts.entries()].sort(([left], [right]) => left.localeCompare(right));
            body.innerHTML = rows.length ? rows.map(([cohortMonth, cohortMembers]) => {
                const cells = [0, 1, 2, 3].map(offset => {
                    const targetMonth = previousMonthKey(cohortMonth, offset);
                    if (offset === 0) return '<td><strong>100%</strong></td>';
                    if (!representedMonths.has(targetMonth)) return '<td class="customer-analytics-placeholder">Not available</td>';
                    const active = new Set(allCompleted.filter(transaction => monthKey(transaction.date) === targetMonth)
                        .map(memberId).filter(Boolean));
                    const retained = [...cohortMembers].filter(id => active.has(id)).length;
                    return `<td><strong>${Math.round((retained / cohortMembers.size) * 100)}%</strong></td>`;
                }).join('');
                return `<tr><td><strong>${escapeHTML(monthLabel(cohortMonth))}</strong></td><td>${countText(cohortMembers.size)}</td>${cells}</tr>`;
            }).join('') : '<tr><td colspan="6" class="customer-analytics-table-empty">No identified completed purchases available for cohort analysis</td></tr>';
        }

        setText('retentionCohortCount', countText(cohorts.size));
        setText('retentionIdentifiedMembers', countText(grouped.size));
        setText('retentionFollowupPeriods', countText(Math.max(0, representedMonths.size - 1)));
        setText('retentionChurnRate', 'Not available');
    }

    function renderRepeatPurchase() {
        const memberTransactions = completedOrders().filter(transaction => memberId(transaction));
        const ordersByMember = new Map();
        const ordersByMonth = new Map();
        memberTransactions.forEach(transaction => {
            const id = memberId(transaction);
            const key = monthKey(transaction.date);
            if (!key) return;
            if (!ordersByMember.has(id)) ordersByMember.set(id, new Set());
            ordersByMember.get(id).add(transaction.reference || transaction.id);
            if (!ordersByMonth.has(key)) ordersByMonth.set(key, new Map());
            if (!ordersByMonth.get(key).has(id)) ordersByMonth.get(key).set(id, new Set());
            ordersByMonth.get(key).get(id).add(transaction.reference || transaction.id);
        });

        const totalMembers = ordersByMember.size;
        const repeatBuyers = [...ordersByMember.values()].filter(orderIds => orderIds.size > 1).length;
        const oneOrderMembers = totalMembers - repeatBuyers;
        const rate = totalMembers ? Math.round((repeatBuyers / totalMembers) * 100) : null;
        setText('repeatPurchaseRate', rate === null ? 'Not available' : `${rate}%`);
        document.getElementById('repeatPurchaseRate')?.classList.toggle('customer-analytics-placeholder', rate === null);
        setText('repeatPurchaseRateCaption', totalMembers ? 'Of identified purchasers in demo history' : 'Requires identified completed purchases');
        setText('repeatPurchaseBuyers', countText(repeatBuyers));
        setText('repeatPurchaseMembers', countText(totalMembers));
        setText('repeatPurchaseOrders', countText(uniqueOrders(memberTransactions)));

        const months = [...ordersByMonth.keys()].sort();
        const monthlyRates = months.map(key => {
            const monthMembers = ordersByMonth.get(key);
            const monthRepeats = [...monthMembers.values()].filter(orderIds => orderIds.size > 1).length;
            return { key, rate: (monthRepeats / monthMembers.size) * 100 };
        });
        renderRepeatLineChart(monthlyRates);
        renderRepeatDonut(oneOrderMembers, repeatBuyers);
    }

    function renderRepeatLineChart(points) {
        const container = document.getElementById('repeatPurchaseLineChart');
        if (!container) return;
        if (!points.length) {
            container.innerHTML = '<p class="sales-chart-no-data">No identified completed purchases available.</p>';
            container.setAttribute('aria-label', 'No identified completed purchases available');
            return;
        }

        const width = 720;
        const height = 250;
        const left = 58;
        const right = 22;
        const top = 20;
        const bottom = 48;
        const plotWidth = width - left - right;
        const plotHeight = height - top - bottom;
        const coords = points.map((point, index) => ({
            ...point,
            x: points.length === 1 ? left + plotWidth / 2 : left + (index / (points.length - 1)) * plotWidth,
            y: top + plotHeight - (point.rate / 100) * plotHeight
        }));
        const grid = [0, 25, 50, 75, 100].map(value => {
            const y = top + plotHeight - (value / 100) * plotHeight;
            return `<line x1="${left}" y1="${y}" x2="${width - right}" y2="${y}" class="customer-line-grid"/><text x="${left - 9}" y="${y + 4}" class="customer-line-axis" text-anchor="end">${value}%</text>`;
        }).join('');
        const linePoints = coords.map(point => `${point.x},${point.y}`).join(' ');
        const first = coords[0];
        const last = coords[coords.length - 1];
        const area = `${first.x},${top + plotHeight} ${linePoints} ${last.x},${top + plotHeight}`;
        const markers = coords.map(point => `<circle cx="${point.x}" cy="${point.y}" r="5" class="customer-line-point"/><text x="${point.x}" y="${height - 18}" class="customer-line-month" text-anchor="middle">${escapeHTML(monthLabel(point.key))}</text>`).join('');
        const summary = points.map(point => `${monthLabel(point.key)}: ${Math.round(point.rate)}%`).join('; ');
        container.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHTML(summary)}"><title>Monthly repeat purchase rate</title>${grid}<polygon points="${area}" class="customer-line-area"/><polyline points="${linePoints}" class="customer-line-path"/>${markers}</svg>`;
        container.setAttribute('aria-label', summary);
    }

    function renderRepeatDonut(oneOrder, repeat) {
        const total = oneOrder + repeat;
        const container = document.getElementById('repeatPurchaseDonut');
        const legend = document.getElementById('repeatPurchaseDonutLegend');
        setText('repeatPurchaseDonutTotal', countText(total));
        if (container) {
            const oneOrderPercent = total ? (oneOrder / total) * 100 : 0;
            const repeatPercent = total ? 100 : 0;
            container.style.background = total
                ? `conic-gradient(#326ba9 0 ${oneOrderPercent}%, #9bb6d4 ${oneOrderPercent}% ${repeatPercent}%)`
                : 'conic-gradient(#e8edf2 0% 100%)';
            container.setAttribute('aria-label', `One completed order: ${oneOrder}; multiple completed orders: ${repeat}`);
        }
        if (legend) {
            legend.innerHTML = `<li><span class="customer-donut-swatch" aria-hidden="true"></span><span>New · one demo order</span><strong>${countText(oneOrder)}</strong></li><li><span class="customer-donut-swatch customer-donut-swatch--secondary" aria-hidden="true"></span><span>Returning · 2+ demo orders</span><strong>${countText(repeat)}</strong></li>`;
        }
    }

    function normalizedLevel(value) {
        const normalized = String(value || '').trim().toLowerCase();
        if (!normalized) return null;
        const match = normalized.match(/(?:level[-\s]?|tier[-\s]?)([123])/);
        return match ? `level-${match[1]}` : normalized.replace(/\s+/g, '-');
    }

    function renderMembershipDistribution() {
        const knownLevels = membershipLevels.length ? membershipLevels : [
            { id: 'level-1', name: 'Tier 1' },
            { id: 'level-2', name: 'Tier 2' },
            { id: 'level-3', name: 'Special Tier' }
        ];
        const memberRecords = members.filter(m => m.status === 'Active');
        const levelCounts = new Map(knownLevels.map(level => [String(level.id), 0]));
        const levelNames = new Map(knownLevels.map(level => [String(level.id), level.name]));
        let assigned = 0;
        let unassigned = 0;

        memberRecords.forEach(member => {
            const level = normalizedLevel(member.membership_level);
            if (!level) {
                unassigned += 1;
                return;
            }
            const knownId = knownLevels.find(item => String(item.id) === level || normalizedLevel(item.name) === level)?.id;
            if (knownId !== undefined) {
                levelCounts.set(String(knownId), (levelCounts.get(String(knownId)) || 0) + 1);
                assigned += 1;
            } else {
                unassigned += 1;
            }
        });

        setText('membershipDistributionMembers', countText(memberRecords.length));
        setText('membershipDistributionLevels', countText(knownLevels.length));
        setText('membershipAssignedMembers', countText(assigned));
        setText('membershipUnassignedMembers', countText(unassigned));
        setText('membershipUnassignedDonutTotal', countText(assigned));

        const rows = knownLevels.map(level => {
            const count = levelCounts.get(String(level.id)) || 0;
            const status = count ? 'Recorded' : 'No assignment recorded';
            const countLabel = count ? countText(count) : 'Not recorded';
            const share = assigned && count ? `${Math.round((count / assigned) * 100)}%` : 'Not available';
            return `<tr><td><strong>${escapeHTML(level.name || String(level.id))}</strong></td><td>${countLabel}</td><td>${share}</td><td>${status}</td></tr>`;
        }).join('');
        const body = document.getElementById('membershipDistributionTableBody');
        if (body) body.innerHTML = rows || '<tr><td colspan="4" class="customer-analytics-table-empty">No membership levels configured</td></tr>';

        const colors = ['#113e73','#236ab2','#76a9db'];
        const legend = document.getElementById('membershipDistributionLegend');
        if (legend) {
            legend.innerHTML = knownLevels.map((level, index) => {
                const count = levelCounts.get(String(level.id)) || 0;
                const swatchClass = count ? (index % 2 ? 'customer-donut-swatch--secondary' : '') : 'customer-donut-swatch--muted';
                return `<li><span class="customer-donut-swatch ${swatchClass}" style="background:${colors[index]}" aria-hidden="true"></span><span>${escapeHTML(level.name || String(level.id))}</span><strong>${count ? countText(count) : 'Not recorded'}</strong></li>`;
            }).join('') + `<li><span class="customer-donut-swatch customer-donut-swatch--muted" aria-hidden="true"></span><span>No level recorded</span><strong>${countText(unassigned)}</strong></li>`;
        }
        const donut = document.getElementById('membershipDistributionDonut');
        if (donut && assigned) {
            let cursor = 0;
            const segments = knownLevels.map((level, i) => {
                const start = cursor;
                cursor += 100 * levelCounts.get(level.id) / assigned;
                return colors[i] + ' ' + start + '% ' + cursor + '%';
            });
            donut.classList.remove('customer-analytics-donut--unavailable');
            donut.style.background = 'conic-gradient(' + segments.join(',') + ')';
            donut.setAttribute('aria-label', legend.textContent);
        }
    }

    function render() {
        const completed = completedOrders();
        const identifiedMembers = new Set(completed.map(memberId).filter(Boolean));

        const active = prefix => new Set(completed.filter(t => t.date.startsWith(prefix)).map(memberId).filter(Boolean)).size;
        setText('activityDau', countText(active(reportData.today)));
        setText('activityMau', countText(active(reportData.today.slice(0,7))));
        setText('activityKnownMembers', countText(identifiedMembers.size));
        setText('activityCompletedOrders', countText(uniqueOrders(completed)));


        renderActivityHeatmap();
        renderRetentionCohorts();
        renderRepeatPurchase();
        renderMembershipDistribution();
    }

    render();
});
