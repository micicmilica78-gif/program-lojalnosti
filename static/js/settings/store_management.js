(function () {
    const mapRoot = document.getElementById('storeLocationMap');
    if (!mapRoot) return;

    const locations = Array.isArray(window.STORE_LOCATIONS) ? window.STORE_LOCATIONS : [];
    const scene = document.getElementById('storeMapScene');
    const zoomLabel = document.getElementById('mapZoomLevel');
    const zoomInButton = document.getElementById('mapZoomIn');
    const zoomOutButton = document.getElementById('mapZoomOut');
    const recenterButton = document.getElementById('mapRecenter');
    const selectedName = document.getElementById('selectedLocationName');
    const selectedRole = document.getElementById('selectedLocationRole');
    const selectedAddress = document.getElementById('selectedLocationAddress');
    const selectedCity = document.getElementById('selectedLocationCity');
    const selectedCountry = document.getElementById('selectedLocationCountry');

    if (!scene || !locations.length) return;

    let selectedLocation = locations[0];
    let zoom = 1;

    function updateMapTransform() {
        const x = Number(selectedLocation.schematic_x) || 50;
        const y = Number(selectedLocation.schematic_y) || 50;
        const offsetX = (50 - x) * zoom;
        const offsetY = (50 - y) * zoom;

        scene.style.transform = `translate(${offsetX}%, ${offsetY}%) scale(${zoom})`;
        if (zoomLabel) zoomLabel.textContent = `${Math.round(zoom * 100)}%`;
    }

    function updateDetails(location) {
        if (selectedName) selectedName.textContent = location.name || 'Store location';
        if (selectedRole) selectedRole.textContent = location.role || 'Location';
        if (selectedAddress) selectedAddress.textContent = location.address || 'Address not provided';
        if (selectedCity) selectedCity.textContent = location.city || 'City not provided';
        if (selectedCountry) selectedCountry.textContent = location.country || 'Country not provided';
    }

    function selectLocation(key) {
        const location = locations.find((item) => item.key === key);
        if (!location) return;

        selectedLocation = location;
        mapRoot.querySelectorAll('[data-store-location-key]').forEach((control) => {
            const isSelected = control.dataset.storeLocationKey === key;
            control.classList.toggle('is-selected', isSelected);
            control.setAttribute('aria-pressed', String(isSelected));
        });

        zoom = Math.max(zoom, 1.15);
        updateDetails(location);
        updateMapTransform();
    }

    mapRoot.querySelectorAll('[data-store-location-key]').forEach((control) => {
        control.addEventListener('click', () => selectLocation(control.dataset.storeLocationKey));
    });

    if (zoomInButton) {
        zoomInButton.addEventListener('click', () => {
            zoom = Math.min(1.8, Math.round((zoom + 0.15) * 100) / 100);
            updateMapTransform();
        });
    }

    if (zoomOutButton) {
        zoomOutButton.addEventListener('click', () => {
            zoom = Math.max(1, Math.round((zoom - 0.15) * 100) / 100);
            updateMapTransform();
        });
    }

    if (recenterButton) {
        recenterButton.addEventListener('click', () => {
            zoom = 1;
            scene.style.transform = 'translate(0, 0) scale(1)';
            if (zoomLabel) zoomLabel.textContent = '100%';
        });
    }

    updateDetails(selectedLocation);
    updateMapTransform();
})();
