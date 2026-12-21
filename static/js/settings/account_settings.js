(function () {
    const settingsPage = document.querySelector('.account-settings-page[data-account-settings-page]');
    if (!settingsPage) return;

    const notificationForm = document.getElementById('notificationPreferencesForm');
    if (notificationForm) {
        notificationForm.querySelectorAll('.notification-toggle input').forEach(input => {
            const updateState = () => {
                const state = input.closest('.notification-toggle')?.querySelector('[data-toggle-state]');
                if (state) state.textContent = input.checked ? 'On' : 'Off';
            };
            input.addEventListener('change', updateState);
            updateState();
        });
    }
}());
