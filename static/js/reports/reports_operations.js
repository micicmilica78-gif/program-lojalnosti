document.addEventListener('DOMContentLoaded', () => {
    const page = document.querySelector('[data-operations-report]');
    if (!page) return;

    const pageType = page.dataset.operationsReport;
    const data = window.OPERATIONS_REPORT_DATA || {};
    const transactions = Array.isArray(data.transactions) ? data.transactions : [];
    const pointEvents = Array.isArray(data.pointEvents) ? data.pointEvents.filter(e => ['Discount', 'Reward'].includes(e.type)) : [];
    const { escapeHTML, formatCurrency, formatCount } = window.PaymentsUtils;

    function dateKey(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return 'Date unavailable';
        const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
            year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Europe/Belgrade'
        }).formatToParts(date).map(part => [part.type, part.value]));
        return `${parts.year}-${parts.month}-${parts.day}`;
    }

    function metricValue(source, metric, records) {
        if (source === 'transactions') {
            const completed = records.filter(record => record.status === 'Completed');
            const turnover = completed.reduce((sum, record) => sum + (record.amount_rsd - record.refunded_rsd), 0);
            if (metric === 'turnover') return turnover;
            if (metric === 'average') return completed.length ? turnover / completed.length : null;
            return records.length;
        }
        if (source === 'refunds') {
            const amount = records.reduce((sum, record) => sum + (Number(record.refunded_rsd) || 0), 0);
            return metric === 'refund_amount' ? amount : records.filter(record => Number(record.refunded_rsd) > 0).length;
        }
        if (source === 'loyalty') {
            return metric === 'points'
                ? records.reduce((sum, record) => sum + Math.abs(Number(record.points_change) || 0), 0)
                : records.length;
        }
        return 0;
    }

    function groupLabel(source, groupBy, record) {
        if (groupBy === 'date') return dateKey(record.date || record.original_date);
        if (groupBy === 'channel') return record.channel || 'Not recorded';
        if (groupBy === 'payment_method') return record.payment_method || 'Not recorded';
        if (groupBy === 'status') return record.status || 'Not recorded';
        if (groupBy === 'member') return record.member_id || 'Not recorded';
        return record.type || 'Not recorded';
    }

    function describeGroup(source, key) {
        if (key === 'Not recorded' || key === 'Date unavailable') return key;
        if (/^\d{4}-\d{2}-\d{2}$/.test(key)) {
            const date = new Date(`${key}T12:00:00Z`);
            return new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }).format(date);
        }
        return key;
    }

    function sourceConfig(source) {
        if (source === 'refunds') return {
            records: transactions.filter(record => Number(record.refunded_rsd) > 0),
            metrics: [['refund_amount', 'Refund amount'], ['refund_count', 'Refund count']],
            groups: [['date', 'Original transaction date'], ['channel', 'Channel'], ['payment_method', 'Payment method']]
        };
        if (source === 'loyalty') return {
            records: pointEvents,
            metrics: [['points', 'Points redeemed'], ['event_count', 'Redemption events']],
            groups: [['date', 'Event date'], ['member', 'Member'], ['type', 'Event type']]
        };
        return {
            records: transactions,
            metrics: [['turnover', 'Completed turnover'], ['count', 'Transaction count'], ['average', 'Average completed transaction value']],
            groups: [['date', 'Date'], ['channel', 'Sales channel'], ['payment_method', 'Payment method'], ['status', 'Status']]
        };
    }

    function renderCustomReport() {
        const sourceSelect = document.getElementById('customReportSource');
        const metricSelect = document.getElementById('customReportMetric');
        const groupSelect = document.getElementById('customReportGroup');
        const generateButton = document.getElementById('generateCustomReport');
        const output = document.getElementById('customReportOutput');
        const caption = document.getElementById('customReportPreviewCaption');
        const count = document.getElementById('customReportPreviewCount');
        if (!sourceSelect || !metricSelect || !groupSelect || !output) return;

        let config = sourceConfig(sourceSelect.value);
        function refillOptions(select, values) {
            select.innerHTML = values.map(([value, label]) => `<option value="${escapeHTML(value)}">${escapeHTML(label)}</option>`).join('');
        }
        function updateSelections() {
            config = sourceConfig(sourceSelect.value);
            refillOptions(metricSelect, config.metrics);
            refillOptions(groupSelect, config.groups);
            renderPreview();
        }

        function makeGroups() {
            const metric = metricSelect.value;
            const groupBy = groupSelect.value;
            const selectedSource = sourceSelect.value;
            const records = config.records;
            const groupMap = new Map();
            const keys = [...new Set(records.map(record => groupLabel(selectedSource, groupBy, record)))].sort((left, right) => left.localeCompare(right));
            keys.forEach(key => {
                const rows = records.filter(record => groupLabel(selectedSource, groupBy, record) === key);
                groupMap.set(key, { key, value: metricValue(selectedSource, metric, rows), rows: rows.length });
            });
            return [...groupMap.values()];
        }

        function formattedValue(value) {
            if (value === null || value === undefined) return 'Not available';
            const metric = metricSelect.value;
            return ['turnover', 'average', 'refund_amount'].includes(metric)
                ? formatCurrency(value)
                : formatCount(value);
        }

        function renderLine(groups) {
            if (!groups.length) return '<p class="custom-report-empty">No matching data is available for this report.</p>';
            const width = 720;
            const height = 230;
            const left = 54;
            const right = 20;
            const top = 18;
            const bottom = 43;
            const plotWidth = width - left - right;
            const plotHeight = height - top - bottom;
            const availableGroups = groups.filter(group => group.value !== null && group.value !== undefined);
            if (!availableGroups.length) return '<p class="custom-report-empty">No completed transaction amounts are available for this metric and grouping.</p>';
            const maxValue = Math.max(1, ...availableGroups.map(group => Number(group.value) || 0));
            const points = availableGroups.map((group, index) => ({
                ...group,
                x: groups.length === 1 ? left + plotWidth / 2 : left + (index / (groups.length - 1)) * plotWidth,
                y: top + plotHeight - (group.value / maxValue) * plotHeight
            }));
            const grid = [0, 1, 2, 3].map(index => {
                const y = top + (plotHeight / 3) * index;
                return `<line x1="${left}" y1="${y}" x2="${width - right}" y2="${y}" class="custom-report-line-grid"/>`;
            }).join('');
            const polyline = points.map(point => `${point.x},${point.y}`).join(' ');
            const markers = points.map(point => `<circle cx="${point.x}" cy="${point.y}" r="5" class="custom-report-line-point"/><text x="${point.x}" y="${height - 14}" class="custom-report-line-label" text-anchor="middle">${escapeHTML(describeGroup(sourceSelect.value, point.key))}</text>`).join('');
            const aria = points.map(point => `${describeGroup(sourceSelect.value, point.key)}: ${formattedValue(point.value)}`).join('; ');
            return `<div class="custom-report-line" role="img" aria-label="${escapeHTML(aria)}"><svg viewBox="0 0 ${width} ${height}"><title>Custom report line chart</title>${grid}<polyline points="${polyline}" class="custom-report-line-path"/>${markers}</svg></div>`;
        }

        function renderBars(groups) {
            if (!groups.length) return '<p class="custom-report-empty">No matching data is available for this report.</p>';
            const maxValue = Math.max(0, ...groups.map(group => Number(group.value) || 0));
            return `<div class="custom-report-bars">${groups.map(group => {
                const width = maxValue && group.value !== null ? (group.value / maxValue) * 100 : 0;
                return `<div class="custom-report-bar-row"><span class="custom-report-bar-label">${escapeHTML(describeGroup(sourceSelect.value, group.key))}</span><span class="custom-report-bar-track"><span class="custom-report-bar-fill" style="--bar-width:${width}%" aria-hidden="true"></span></span><span class="custom-report-bar-value">${escapeHTML(formattedValue(group.value))}</span></div>`;
            }).join('')}</div>`;
        }

        function renderTable(groups) {
            if (!groups.length) return '<p class="custom-report-empty">No matching data is available for this report.</p>';
            const metricLabel = metricSelect.options[metricSelect.selectedIndex]?.textContent || 'Value';
            const groupLabelText = groupSelect.options[groupSelect.selectedIndex]?.textContent || 'Group';
            return `<div class="custom-report-table-wrap"><table class="custom-report-table"><caption class="visually-hidden">Generated custom report preview</caption><thead><tr><th scope="col">${escapeHTML(groupLabelText)}</th><th scope="col">${escapeHTML(metricLabel)}</th><th scope="col">Source records</th></tr></thead><tbody>${groups.map(group => `<tr><td>${escapeHTML(describeGroup(sourceSelect.value, group.key))}</td><td>${escapeHTML(formattedValue(group.value))}</td><td>${formatCount(group.rows)}</td></tr>`).join('')}</tbody></table></div>`;
        }

        function renderPreview() {
            const groups = makeGroups();
            const metricLabel = metricSelect.options[metricSelect.selectedIndex]?.textContent || 'Selected metric';
            const groupLabelText = groupSelect.options[groupSelect.selectedIndex]?.textContent || 'selected group';
            const timeframeLabel = window.REPORTS_TIMEFRAME?.enabled
                ? ` · ${window.REPORTS_TIMEFRAME.label}; comparison values unavailable in demo data`
                : '';
            if (caption) caption.textContent = `${metricLabel} grouped by ${groupLabelText.toLowerCase()}${timeframeLabel}`;
            if (count) count.textContent = `${formatCount(groups.length)} ${groups.length === 1 ? 'group' : 'groups'}`;
            const chartType = document.querySelector('input[name="customChartType"]:checked')?.value || 'line';
            output.innerHTML = chartType === 'table' ? renderTable(groups) : chartType === 'bar' ? renderBars(groups) : renderLine(groups);
        }

        sourceSelect.addEventListener('change', updateSelections);
        metricSelect.addEventListener('change', renderPreview);
        groupSelect.addEventListener('change', renderPreview);
        document.querySelectorAll('input[name="customChartType"]').forEach(input => input.addEventListener('change', renderPreview));
        generateButton?.addEventListener('click', renderPreview);
        updateSelections();
    }

    if (pageType === 'custom_reports') renderCustomReport();
});
