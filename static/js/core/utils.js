/* Shared, framework-independent helpers for catalog, report and settings pages. */
window.AppUtils = Object.freeze({
    escapeHTML(value) {
        return String(value ?? '').replace(/[&<>"']/g, character => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        })[character]);
    },

    // Formats a price in RSD. Invalid values show as 0.
    // With style 'currency' Intl adds the RSD symbol; otherwise ' RSD' is appended.
    formatPrice(value, options = {}) {
        const text = new Intl.NumberFormat('sr-RS', options).format(Number(value) || 0);
        return options.style === 'currency' ? text : `${text} RSD`;
    },

    formatWholeRsd(value) {
        return window.AppUtils.formatPrice(value, {
            style: 'currency', currency: 'RSD', maximumFractionDigits: 0
        });
    },

    setText(id, value) {
        const element = document.getElementById(id);
        if (element) element.textContent = value;
    },

    // Opt in only on pages with native dialogs and data-open-dialog triggers.
    bindDialogControls(selector) {
        function openDialog(id) {
            const dialog = document.getElementById(id);
            if (!dialog || typeof dialog.showModal !== 'function') return;
            dialog.showModal();
            const firstField = dialog.querySelector('input, select, textarea');
            if (firstField) firstField.focus();
        }

        document.querySelectorAll('[data-open-dialog]').forEach((button) => {
            button.addEventListener('click', () => openDialog(button.dataset.openDialog));
        });

        document.querySelectorAll('[data-close-dialog]').forEach((button) => {
            button.addEventListener('click', () => {
                const dialog = button.closest('dialog');
                if (dialog && dialog.open) dialog.close();
            });
        });

        document.querySelectorAll(selector).forEach((dialog) => {
            dialog.addEventListener('click', (event) => {
                if (event.target === dialog) dialog.close();
            });
        });
    }
});
