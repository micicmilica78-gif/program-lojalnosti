(() => {
    const comparisonLabels = {
        none: 'No comparison',
        mom: 'Month over month (MoM)',
        qoq: 'Quarter over quarter (QoQ)',
        yoy: 'Year over year (YoY)'
    };
    const query = new URLSearchParams(window.location.search);
    const requestedComparison = query.get('comparison');
    const comparison = Object.prototype.hasOwnProperty.call(comparisonLabels, requestedComparison) ? requestedComparison : 'none';

    const reportDataSets = [
        [window.SALES_REPORT_DATA, 'transactions'],
        [window.LOYALTY_REPORT_DATA, 'pointEvents'],
        [window.CUSTOMER_ANALYTICS_DATA, 'transactions'],
        [window.FINANCIAL_REPORT_DATA, 'transactions'],
        [window.OPERATIONS_REPORT_DATA, 'transactions'],
        [window.OPERATIONS_REPORT_DATA, 'pointEvents']
    ].filter(([data, key]) => data && Array.isArray(data[key]));
    const originalRecords = reportDataSets.flatMap(([data, key]) => data[key]);

    function recordDate(record) {
        return Number(record.refunded_rsd) > 0
            ? (record.refunded_at || record.refund_date || record.date)
            : record.date;
    }

    function periodParts(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return null;
        const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
            year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Europe/Belgrade'
        }).formatToParts(date).map(part => [part.type, part.value]));
        return { year: Number(parts.year), month: Number(parts.month) };
    }

    function periodOrdinal(value, mode = comparison) {
        const parts = periodParts(value);
        if (!parts) return null;
        if (mode === 'mom') return parts.year * 12 + parts.month - 1;
        if (mode === 'qoq') return parts.year * 4 + Math.floor((parts.month - 1) / 3);
        if (mode === 'yoy') return parts.year;
        return null;
    }

    const datedRecords = originalRecords.filter(record => periodParts(recordDate(record)));
    const latestRecord = document.body.dataset.demoDay ? {date: document.body.dataset.demoDay} : datedRecords.reduce((latest, record) =>
        !latest || new Date(recordDate(record)) > new Date(recordDate(latest)) ? record : latest, null);
    const currentOrdinal = latestRecord ? periodOrdinal(recordDate(latestRecord)) : null;
    const hasPreviousData = comparison !== 'none' && originalRecords.some(record =>
        periodOrdinal(recordDate(record)) === currentOrdinal - 1
    );

    function periodLabel(value, mode = comparison) {
        const parts = periodParts(value);
        if (!parts) return 'Not available';
        if (mode === 'mom') {
            return new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' })
                .format(new Date(Date.UTC(parts.year, parts.month - 1, 1)));
        }
        if (mode === 'qoq') return `Q${Math.floor((parts.month - 1) / 3) + 1} ${parts.year}`;
        return String(parts.year);
    }

    const currentPeriod = comparison === 'none' || !latestRecord
        ? 'All available periods'
        : periodLabel(recordDate(latestRecord));
    let previousPeriod = 'Not selected';
    if (comparison !== 'none' && latestRecord) {
        const parts = periodParts(recordDate(latestRecord));
        const date = comparison === 'mom'
            ? new Date(Date.UTC(parts.year, parts.month - 2, 1))
            : comparison === 'qoq'
                ? new Date(Date.UTC(parts.year, Math.floor((parts.month - 1) / 3) * 3 - 3, 1))
                : new Date(Date.UTC(parts.year - 1, parts.month - 1, 1));
        previousPeriod = comparison === 'qoq'
            ? `Q${Math.floor(date.getUTCMonth() / 3) + 1} ${date.getUTCFullYear()}`
            : comparison === 'mom'
                ? new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(date)
                : String(date.getUTCFullYear());
    }

    function filterPeriod(records, targetOrdinal) {
        if (!Array.isArray(records) || comparison === 'none' || currentOrdinal === null) return records;
        return records.filter(record => periodOrdinal(recordDate(record)) === targetOrdinal);
    }

    window.REPORTS_TIMEFRAME = Object.freeze({
        comparison,
        label: comparisonLabels[comparison],
        enabled: comparison !== 'none',
        currentPeriod,
        previousPeriod,
        previousDataAvailable: hasPreviousData,
        filterCurrent(records) {
            return filterPeriod(records, currentOrdinal);
        },
        filterPrevious(records) {
            if (comparison === 'none' || currentOrdinal === null) return [];
            return filterPeriod(records, currentOrdinal - 1);
        }
    });
    window.REPORTS_TIMEFRAME_DATA = Object.freeze({ records: originalRecords.slice() });

    if (comparison !== 'none' && currentOrdinal !== null) {
        reportDataSets.forEach(([data, key]) => {
            data[key] = filterPeriod(data[key], currentOrdinal);
        });
    }

    function preserveComparisonOnReportLinks() {
        document.querySelectorAll('.sidebar-navigation a[href]').forEach(link => {
            const linkUrl = new URL(link.href, window.location.origin);
            if (!linkUrl.pathname.startsWith('/module/reports/')) return;
            if (comparison === 'none') linkUrl.searchParams.delete('comparison');
            else linkUrl.searchParams.set('comparison', comparison);
            link.href = `${linkUrl.pathname}${linkUrl.search}${linkUrl.hash}`;
        });
    }

    function displayActiveComparison() {
        if (!window.REPORTS_TIMEFRAME.enabled) return;
        const header = document.querySelector('.reports-page-header');
        if (header && !header.querySelector('.reports-timeframe-badge')) {
            const badge = document.createElement('span');
            badge.className = 'reports-timeframe-badge';
            badge.textContent = `Comparison: ${comparisonLabels[comparison]}`;
            badge.setAttribute('aria-label', `Active report comparison: ${comparisonLabels[comparison]}`);
            header.append(badge);
        }

        if (document.querySelector('[data-operations-report="reporting_timeframes"]')) return;
        const content = document.querySelector('.reports-content');
        if (!content || content.querySelector('.reports-timeframe-context')) return;
        const context = document.createElement('aside');
        context.className = 'reports-timeframe-context';
        context.setAttribute('aria-label', 'Active reporting timeframe');
        context.textContent = `${comparisonLabels[comparison]} · Current period: ${currentPeriod}. Prior period: ${previousPeriod}. Prior-period records are ${hasPreviousData ? 'available in demo data' : 'not available in demo data'}.`;
        content.prepend(context);
    }

    function availableTransactionDates() {
        return originalRecords.map(record => new Date(recordDate(record)))
            .filter(date => !Number.isNaN(date.getTime()));
    }

    function formatCoverage(dates) {
        if (!dates.length) return 'Not available';
        const toDay = date => new Intl.DateTimeFormat('en-GB', {
            day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Europe/Belgrade'
        }).format(date);
        const earliest = new Date(Math.min(...dates.map(date => date.getTime())));
        const latest = new Date(Math.max(...dates.map(date => date.getTime())));
        return earliest.toDateString() === latest.toDateString()
            ? toDay(latest)
            : `${toDay(earliest)} – ${toDay(latest)}`;
    }

    function setupTimeframePanel() {
        const options = Array.from(document.querySelectorAll('input[name="reportComparison"]'));
        if (!options.length) return;
        options.forEach(option => { option.checked = option.value === comparison; });

        const summary = document.getElementById('reportTimeframeSelectionSummary');
        const selectedOption = () => options.find(option => option.checked)?.value || 'none';
        const updateSummary = () => {
            if (summary) summary.textContent = `Selected comparison: ${comparisonLabels[selectedOption()]}.`;
        };
        options.forEach(option => option.addEventListener('change', updateSummary));
        updateSummary();

        const active = document.getElementById('reportTimeframeActive');
        if (active) active.textContent = comparisonLabels[comparison];
        const coverage = document.getElementById('reportTimeframeCoverage');
        if (coverage) coverage.textContent = formatCoverage(availableTransactionDates());
        const history = document.getElementById('reportTimeframeHistory');
        if (history) history.textContent = comparison === 'none'
            ? 'Not selected'
            : (hasPreviousData ? 'Available' : 'Not available');

        function applySelection(value) {
            const nextUrl = new URL(window.location.href);
            if (value === 'none') nextUrl.searchParams.delete('comparison');
            else nextUrl.searchParams.set('comparison', value);
            window.location.assign(nextUrl.toString());
        }

        document.getElementById('applyReportTimeframe')?.addEventListener('click', () => applySelection(selectedOption()));
        document.getElementById('clearReportTimeframe')?.addEventListener('click', () => applySelection('none'));
    }

    document.addEventListener('DOMContentLoaded', () => {
        preserveComparisonOnReportLinks();
        displayActiveComparison();
        setupTimeframePanel();
    });
})();
