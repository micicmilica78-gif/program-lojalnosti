window.PaymentsUtils = Object.freeze({
    escapeHTML: window.AppUtils.escapeHTML,

    formatCurrency(value) {
        return new Intl.NumberFormat('sr-RS', {
            style: 'currency',
            currency: 'RSD',
            maximumFractionDigits: 0
        }).format(Number(value) || 0);
    },

    formatDate(value) {
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return 'Date unavailable';

        return new Intl.DateTimeFormat('en-GB', {
            dateStyle: 'medium',
            timeStyle: 'short',
            timeZone: 'Europe/Belgrade'
        }).format(date);
    },

    formatCount(value) {
        return new Intl.NumberFormat('sr-Latn-RS', {
            maximumFractionDigits: 0
        }).format(Number(value) || 0);
    },

    matchesDateRange(transaction, selectedRange) {
        if (selectedRange === 'all') return true;

        const transactionDate = new Date(transaction.date);
        if (selectedRange.includes('-')) {
            return new Intl.DateTimeFormat('sv-SE', {timeZone: 'Europe/Belgrade'}).format(transactionDate) === selectedRange;
        }
        if (Number.isNaN(transactionDate.getTime())) return false;

        const today = window.DEMO_DAY ? new Date(window.DEMO_DAY+'T00:00:00') : new Date();
        today.setHours(0, 0, 0, 0);

        if (selectedRange === 'today') {
            const tomorrow = new Date(today);
            tomorrow.setDate(tomorrow.getDate() + 1);
            return transactionDate >= today && transactionDate < tomorrow;
        }

        const dayCount = Number(selectedRange);
        if (!Number.isFinite(dayCount) || dayCount <= 0) return true;

        const startDate = new Date(today);
        startDate.setDate(startDate.getDate() - (dayCount - 1));
        return transactionDate >= startDate;
    },

    statusClass(value) {
        return String(value || '').toLowerCase().replace(/[^a-z0-9]+/g, '-');
    }
});
