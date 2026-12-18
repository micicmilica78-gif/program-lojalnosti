(function () {
    const settingsPage = document.querySelector('.account-settings-page[data-account-settings-page]');
    if (!settingsPage) return;

    function showFeedback(element, message) {
        if (!element) return;
        element.textContent = message;
        element.hidden = false;
    }

    const profileForm = document.getElementById('personalInformationForm');
    profileForm?.addEventListener('submit', event => {
        event.preventDefault();
        if (!profileForm.reportValidity()) return;

        const displayName = document.getElementById('profileDisplayName').value.trim();
        const avatar = document.querySelector('.account-profile-avatar');
        const summaryName = document.getElementById('profileSummaryName');
        if (avatar) avatar.textContent = displayName.slice(0, 1).toUpperCase() || 'A';
        if (summaryName) summaryName.textContent = displayName || '—';
        showFeedback(
            document.getElementById('personalInformationFeedback'),
            'Profile preview updated for this page. It does not change the demo login.'
        );
    });

    const businessForm = document.getElementById('myBusinessForm');
    businessForm?.addEventListener('submit', event => {
        event.preventDefault();
        if (!businessForm.reportValidity()) return;
        showFeedback(
            document.getElementById('myBusinessFeedback'),
            'Business preview updated on this page only. Other pages keep their configured demo values.'
        );
    });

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
        notificationForm.addEventListener('submit', event => {
            event.preventDefault();
            showFeedback(
                document.getElementById('notificationPreferencesFeedback'),
                'Notification preview updated. No alerts are sent and preferences are not saved.'
            );
        });
    }
}());
