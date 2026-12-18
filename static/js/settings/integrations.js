(function () {
    const page = document.querySelector('.integration-settings-page');
    if (!page) return;

    const data = window.INTEGRATION_DATA || {};
    const posIntegrations = Array.isArray(data.pos) ? data.pos.slice() : [];
    const ecommerceIntegrations = Array.isArray(data.ecommerce) ? data.ecommerce.slice() : [];
    const apiConnections = Array.isArray(data.apiConnections) ? data.apiConnections.slice() : [];
    const locations = Array.isArray(data.locations) ? data.locations : [];

    const { setText, bindDialogControls } = window.AppUtils;
    bindDialogControls('.integration-dialog');

    function getLocationName(key) {
        const location = locations.find((entry) => entry.key === key);
        return location ? location.name : 'Not assigned';
    }

    function appendCell(row, value) {
        const cell = document.createElement('td');
        cell.textContent = value || 'Not configured';
        row.appendChild(cell);
        return cell;
    }

    function appendStatus(row, label) {
        const cell = document.createElement('td');
        const status = document.createElement('span');
        status.className = 'integration-status-pill is-draft';
        status.textContent = label;
        cell.appendChild(status);
        row.appendChild(cell);
    }

    function renderPosIntegrations() {
        const tableBody = document.getElementById('posIntegrationTableBody');
        if (!tableBody || !posIntegrations.length) return;
        tableBody.replaceChildren();
        posIntegrations.forEach((connection) => {
            const row = document.createElement('tr');
            const providerCell = document.createElement('td');
            const provider = document.createElement('strong');
            provider.textContent = connection.name;
            providerCell.appendChild(provider);
            row.appendChild(providerCell);
            appendCell(row, connection.location_name);
            appendStatus(row, 'Draft only');
            appendCell(row, 'Never');
            tableBody.appendChild(row);
        });
        setText('posProviderKpi', String(posIntegrations.length));
        setText('posBranchMappingKpi', String(posIntegrations.filter((connection) => connection.location_key).length));
    }

    if (page.dataset.integrationPage === 'pos-integration') {
        const form = document.getElementById('addPosIntegrationForm');
        if (form) {
            form.addEventListener('submit', (event) => {
                event.preventDefault();
                const providerName = document.getElementById('posProviderName').value.trim();
                const locationKey = document.getElementById('posBranchMapping').value;
                if (!providerName || !locationKey) return;
                posIntegrations.push({
                    name: providerName,
                    location_key: locationKey,
                    location_name: getLocationName(locationKey),
                    status: 'Draft only',
                    last_sync: ''
                });
                form.closest('dialog').close();
                form.reset();
                renderPosIntegrations();
            });
        }
        renderPosIntegrations();
    }

    function renderEcommerceIntegrations() {
        const tableBody = document.getElementById('ecommerceIntegrationTableBody');
        if (!tableBody || !ecommerceIntegrations.length) return;
        tableBody.replaceChildren();
        ecommerceIntegrations.forEach((connection) => {
            const row = document.createElement('tr');
            const nameCell = document.createElement('td');
            const name = document.createElement('strong');
            name.textContent = connection.name;
            nameCell.appendChild(name);
            row.appendChild(nameCell);
            appendCell(row, connection.url || 'Not provided');
            appendCell(row, 'Online Store');
            appendStatus(row, 'Draft only');
            appendCell(row, 'Never');
            tableBody.appendChild(row);
        });
        setText('ecommerceProviderKpi', String(ecommerceIntegrations.length));
    }

    if (page.dataset.integrationPage === 'e-commerce-integration') {
        const form = document.getElementById('addEcommerceIntegrationForm');
        if (form) {
            form.addEventListener('submit', (event) => {
                event.preventDefault();
                const name = document.getElementById('ecommerceStoreName').value.trim();
                const url = document.getElementById('ecommerceStoreUrl').value.trim();
                if (!name) return;
                ecommerceIntegrations.push({ name, url, status: 'Draft only', last_sync: '' });
                form.closest('dialog').close();
                form.reset();
                renderEcommerceIntegrations();
            });
        }
        renderEcommerceIntegrations();
    }

    function renderApiConnections() {
        const tableBody = document.getElementById('apiConnectionTableBody');
        if (!tableBody || !apiConnections.length) return;
        tableBody.replaceChildren();
        apiConnections.forEach((connection) => {
            const row = document.createElement('tr');
            const nameCell = document.createElement('td');
            const name = document.createElement('strong');
            name.textContent = connection.name;
            nameCell.appendChild(name);
            row.appendChild(nameCell);
            appendCell(row, connection.type);
            appendCell(row, 'Not configured');
            appendCell(row, 'Not issued');
            appendStatus(row, 'Draft only');
            tableBody.appendChild(row);
        });
        setText('apiConnectionsKpi', String(apiConnections.length));
    }

    if (page.dataset.integrationPage === 'api-connections') {
        const form = document.getElementById('addApiConnectionForm');
        if (form) {
            form.addEventListener('submit', (event) => {
                event.preventDefault();
                const name = document.getElementById('apiConnectionName').value.trim();
                const type = document.getElementById('apiConnectionType').value;
                if (!name || !type) return;
                apiConnections.push({ name, type, status: 'Draft only' });
                form.closest('dialog').close();
                form.reset();
                renderApiConnections();
            });
        }
        renderApiConnections();
    }
})();
