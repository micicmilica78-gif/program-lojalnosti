(function () {
    const page = document.querySelector('.device-management-page');
    if (!page) return;

    const data = window.DEVICE_MANAGEMENT_DATA || {};
    const locations = Array.isArray(data.locations) ? data.locations : [];
    const devices = Array.isArray(data.devices) ? data.devices.slice() : [];
    const codes = Array.isArray(data.deviceCodes) ? data.deviceCodes.slice() : [];
    const printerProfiles = Array.isArray(data.printerProfiles) ? data.printerProfiles.slice() : [];
    const kiosks = Array.isArray(data.kiosks) ? data.kiosks.slice() : [];

    const { setText, bindDialogControls } = window.AppUtils;
    bindDialogControls('.device-management-dialog');

    function createCell(row, value, className) {
        const cell = document.createElement('td');
        if (className) cell.className = className;
        cell.textContent = value || 'Not configured';
        row.appendChild(cell);
        return cell;
    }

    function createEmptyRow(colspan, title, description) {
        const row = document.createElement('tr');
        row.className = 'device-empty-row';
        const cell = document.createElement('td');
        cell.colSpan = colspan;
        const state = document.createElement('div');
        state.className = 'device-empty-state';
        const mark = document.createElement('span');
        mark.className = 'device-empty-mark';
        mark.setAttribute('aria-hidden', 'true');
        const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        icon.setAttribute('viewBox', '0 0 24 24');
        const outline = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        outline.setAttribute('x', '3');
        outline.setAttribute('y', '4');
        outline.setAttribute('width', '18');
        outline.setAttribute('height', '16');
        outline.setAttribute('rx', '3');
        const lines = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        lines.setAttribute('d', 'M7 9h10M7 13h6M7 17h8');
        icon.append(outline, lines);
        mark.appendChild(icon);
        const heading = document.createElement('strong');
        heading.textContent = title;
        const copy = document.createElement('span');
        copy.textContent = description;
        state.append(mark, heading, copy);
        cell.appendChild(state);
        row.appendChild(cell);
        return row;
    }

    function getLocationName(key) {
        const location = locations.find((entry) => entry.key === key);
        return location ? location.name : 'Not assigned';
    }

    if (page.dataset.deviceManagementPage === 'devices') {
        const tableBody = document.getElementById('deviceTableBody');
        const search = document.getElementById('deviceSearch');
        const typeFilter = document.getElementById('deviceTypeFilter');
        const statusFilter = document.getElementById('deviceStatusFilter');
        const form = document.getElementById('addDeviceForm');

        function renderDevices() {
            if (!tableBody) return;
            if (!devices.length) return;
            const query = search ? search.value.trim().toLowerCase() : '';
            const selectedType = typeFilter ? typeFilter.value : '';
            const selectedStatus = statusFilter ? statusFilter.value : '';
            const matchingDevices = devices.filter((device) => {
                const searchable = `${device.name || ''} ${device.id || ''} ${device.type || ''} ${getLocationName(device.location_key)}`.toLowerCase();
                return searchable.includes(query)
                    && (!selectedType || device.type === selectedType)
                    && (!selectedStatus || device.status === selectedStatus);
            });

            tableBody.replaceChildren();
            if (!matchingDevices.length) {
                tableBody.appendChild(createEmptyRow(
                    5,
                    devices.length ? 'No devices match these filters' : 'No devices added',
                    devices.length ? 'Change the search or filters to see device records.' : 'Add a device record to preview the hardware inventory.'
                ));
                return;
            }

            matchingDevices.forEach((device) => {
                const row = document.createElement('tr');
                row.dataset.deviceType = device.type || '';
                row.dataset.deviceStatus = device.status || '';
                const deviceCell = document.createElement('td');
                const name = document.createElement('strong');
                name.className = 'device-row-name';
                name.textContent = device.name || 'Unnamed device';
                const id = document.createElement('small');
                id.className = 'device-row-id';
                id.textContent = device.id || 'Preview record';
                deviceCell.append(name, id);
                row.appendChild(deviceCell);
                createCell(row, device.type, 'device-row-type');
                createCell(row, getLocationName(device.location_key));
                const statusCell = createCell(row, '', 'device-row-status');
                const status = document.createElement('span');
                status.className = 'device-status-pill';
                status.textContent = device.status || 'Needs setup';
                statusCell.replaceChildren(status);
                createCell(row, device.last_activity || 'Not available');
                tableBody.appendChild(row);
            });
        }

        [search, typeFilter, statusFilter].forEach((control) => {
            if (!control) return;
            control.addEventListener(control === search ? 'input' : 'change', renderDevices);
        });

        if (form) {
            form.addEventListener('submit', (event) => {
                event.preventDefault();
                const nameInput = document.getElementById('newDeviceName');
                const typeInput = document.getElementById('newDeviceType');
                const locationInput = document.getElementById('newDeviceLocation');
                const name = nameInput ? nameInput.value.trim() : '';
                const type = typeInput ? typeInput.value : '';
                const locationKey = locationInput ? locationInput.value : '';
                if (!name || !type || !locationKey) return;

                devices.push({
                    id: `DEMO-DEV-${String(devices.length + 1).padStart(3, '0')}`,
                    name,
                    type,
                    location_key: locationKey,
                    status: 'Needs setup',
                    last_activity: 'Not available'
                });
                setText('devicesKpiTotal', String(devices.length));
                setText('devicesKpiSetup', String(devices.filter((device) => device.status === 'Needs setup').length));
                form.closest('dialog').close();
                form.reset();
                renderDevices();
            });
        }

        renderDevices();
    }

    if (page.dataset.deviceManagementPage === 'device-codes') {
        const tableBody = document.getElementById('deviceCodeTableBody');
        const preview = document.getElementById('deviceCodePreview');
        const codeText = document.getElementById('deviceDemoCode');
        const generateButton = document.getElementById('generateDeviceCode');
        const copyButton = document.getElementById('copyDeviceCode');

        function renderCodes() {
            if (!tableBody) return;
            if (!codes.length) return;
            tableBody.replaceChildren();
            codes.slice().reverse().forEach((code) => {
                const row = document.createElement('tr');
                const codeCell = document.createElement('td');
                const codeName = document.createElement('strong');
                codeName.className = 'device-row-name';
                codeName.textContent = code.code;
                codeCell.appendChild(codeName);
                row.appendChild(codeCell);
                createCell(row, code.device_name || 'Unassigned');
                createCell(row, code.created_at || 'This session');
                createCell(row, code.expires_at || 'Not configured');
                const statusCell = createCell(row, '');
                const pill = document.createElement('span');
                pill.className = 'device-status-pill is-preview';
                pill.textContent = 'Preview only';
                statusCell.replaceChildren(pill);
                tableBody.appendChild(row);
            });
        }

        if (generateButton) {
            generateButton.addEventListener('click', () => {
                const randomValue = window.crypto && window.crypto.getRandomValues
                    ? window.crypto.getRandomValues(new Uint32Array(1))[0] % 1000000
                    : Math.floor(Math.random() * 1000000);
                const code = `DEMO-${String(randomValue).padStart(6, '0')}`;
                codes.push({ code, device_name: '', created_at: 'This session', expires_at: '', status: 'Preview only' });
                if (codeText) codeText.textContent = code;
                if (preview) preview.hidden = false;
                setText('deviceCodesKpi', String(codes.length));
                renderCodes();
            });
        }

        if (copyButton && codeText) {
            copyButton.addEventListener('click', async () => {
                const code = codeText.textContent;
                try {
                    await navigator.clipboard.writeText(code);
                    copyButton.textContent = 'Copied';
                } catch (error) {
                    const range = document.createRange();
                    range.selectNodeContents(codeText);
                    const selection = window.getSelection();
                    selection.removeAllRanges();
                    selection.addRange(range);
                    copyButton.textContent = 'Select code to copy';
                }
                window.setTimeout(() => { copyButton.textContent = 'Copy demo code'; }, 1800);
            });
        }

        renderCodes();
    }

    if (page.dataset.deviceManagementPage === 'printer-profiles') {
        const tableBody = document.getElementById('printerProfileTableBody');
        const form = document.getElementById('addPrinterProfileForm');

        function renderProfiles() {
            if (!tableBody) return;
            if (!printerProfiles.length) return;
            tableBody.replaceChildren();
            printerProfiles.forEach((profile) => {
                const row = document.createElement('tr');
                const profileCell = document.createElement('td');
                const profileName = document.createElement('strong');
                profileName.className = 'device-row-name';
                profileName.textContent = profile.name;
                profileCell.appendChild(profileName);
                row.appendChild(profileCell);
                createCell(row, profile.printer_model);
                createCell(row, profile.paper_width);
                createCell(row, profile.device_name || 'Not assigned');
                const statusCell = createCell(row, '');
                const pill = document.createElement('span');
                pill.className = 'device-status-pill is-preview';
                pill.textContent = 'Draft preview';
                statusCell.replaceChildren(pill);
                tableBody.appendChild(row);
            });
        }

        if (form) {
            form.addEventListener('submit', (event) => {
                event.preventDefault();
                const name = document.getElementById('newProfileName').value.trim();
                const model = document.getElementById('newPrinterModel').value.trim();
                const paperWidth = document.getElementById('newPaperWidth').value.trim();
                if (!name) return;
                printerProfiles.push({ name, printer_model: model, paper_width: paperWidth, device_name: '', status: 'Draft preview' });
                setText('printerProfilesKpi', String(printerProfiles.length));
                form.closest('dialog').close();
                form.reset();
                renderProfiles();
            });
        }

        renderProfiles();
    }

    if (page.dataset.deviceManagementPage === 'kiosk') {
        const form = document.getElementById('addKioskForm');
        const configList = document.getElementById('kioskConfigList');

        if (form && configList) {
            form.addEventListener('submit', (event) => {
                event.preventDefault();
                const name = document.getElementById('newKioskName').value.trim();
                const locationKey = document.getElementById('newKioskLocation').value;
                const deviceName = document.getElementById('newKioskDevice').value.trim();
                if (!name || !locationKey) return;

                const emptyState = document.getElementById('kioskEmptyState');
                if (emptyState) emptyState.remove();
                const row = document.createElement('article');
                row.className = 'kiosk-config-row';
                const icon = document.createElement('span');
                icon.className = 'kiosk-config-icon';
                icon.setAttribute('aria-hidden', 'true');
                icon.textContent = 'K';
                const content = document.createElement('div');
                const title = document.createElement('strong');
                title.textContent = name;
                const detail = document.createElement('small');
                detail.textContent = `${getLocationName(locationKey)} · ${deviceName || 'Device not assigned'}`;
                content.append(title, detail);
                const status = document.createElement('span');
                status.className = 'device-status-pill is-preview';
                status.textContent = 'Draft preview';
                row.append(icon, content, status);
                configList.appendChild(row);
                kiosks.push({ name, location_key: locationKey, device_name: deviceName, status: 'Draft preview' });
                setText('kioskSetupsKpi', String(kiosks.length));
                form.closest('dialog').close();
                form.reset();
            });
        }
    }
})();
