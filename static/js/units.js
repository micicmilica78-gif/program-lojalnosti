
document.addEventListener('DOMContentLoaded', () => {

    // ==========================================
    // INITIAL DATA
    // ==========================================

    let units = Array.isArray(window.INITIAL_UNITS)
        ? window.INITIAL_UNITS.map(unit => ({ ...unit }))
        : [];

    const products = Array.isArray(window.UNIT_PRODUCTS)
        ? window.UNIT_PRODUCTS
        : [];

    let selectedUnitId = null;

    const $ = id => document.getElementById(id);


    // ==========================================
    // ELEMENTS
    // ==========================================

    const unitSearch = $('unitSearch');
    const unitTypeFilter = $('unitTypeFilter');
    const unitStatusFilter = $('unitStatusFilter');
    const unitSort = $('unitSort');

    const unitsTableBody = $('unitsTableBody');
    const unitsEmptyState = $('unitsEmptyState');
    const unitsCount = $('unitsCount');

    const unitModal = $('unitModal');
    const unitForm = $('unitForm');
    const unitModalTitle = $('unitModalTitle');
    const unitEditId = $('unitEditId');

    const unitName = $('unitName');
    const unitSymbol = $('unitSymbol');
    const unitType = $('unitType');
    const unitDescription = $('unitDescription');
    const unitStatus = $('unitStatus');

    const unitDetailsModal = $('unitDetailsModal');


    // ==========================================
    // HELPERS
    // ==========================================

    function escapeHTML(value) {
        return String(value ?? '').replace(/[&<>"']/g, character => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        })[character]);
    }


    function getProductCount(unitId) {
        return products.filter(product => product.unit_id === unitId).length;
    }


    function getNextUnitId() {
        const highestNumber = units.reduce((highest, unit) => {
            const match = String(unit.id).match(/UNIT-(\d+)/);
            return match ? Math.max(highest, Number(match[1])) : highest;
        }, 0);

        return `UNIT-${String(highestNumber + 1).padStart(3, '0')}`;
    }


    function showModal(modal) {
        modal.hidden = false;
        document.body.style.overflow = 'hidden';
    }


    function hideModal(modal) {
        modal.hidden = true;

        if ($('unitModal').hidden && $('unitDetailsModal').hidden) {
            document.body.style.overflow = '';
        }
    }


    function getStatusClass(status) {
        return status === 'Active' ? 'active' : 'inactive';
    }


    // ==========================================
    // STATISTICS
    // ==========================================

    function updateStatistics() {
        const active = units.filter(unit => unit.status === 'Active').length;
        const inactive = units.filter(unit => unit.status === 'Inactive').length;

        const assignedProductIds = new Set(
            products
                .filter(product => product.unit_id)
                .map(product => product.id)
        );

        $('totalUnits').textContent = units.length;
        $('activeUnits').textContent = active;
        $('inactiveUnits').textContent = inactive;
        $('assignedProducts').textContent = assignedProductIds.size;
    }


    // ==========================================
    // FILTERING AND SORTING
    // ==========================================

    function getFilteredUnits() {
        const search = unitSearch.value.trim().toLowerCase();
        const type = unitTypeFilter.value;
        const status = unitStatusFilter.value;
        const sort = unitSort.value;

        let filtered = units.filter(unit => {

            const matchesSearch = [
                unit.name,
                unit.symbol,
                unit.id,
                unit.type,
                unit.description
            ].some(value =>
                String(value || '').toLowerCase().includes(search)
            );

            const matchesType = type === 'all' || unit.type === type;
            const matchesStatus = status === 'all' || unit.status === status;

            return matchesSearch && matchesType && matchesStatus;
        });

        if (sort === 'name-asc') {
            filtered.sort((a, b) => a.name.localeCompare(b.name));
        } else if (sort === 'name-desc') {
            filtered.sort((a, b) => b.name.localeCompare(a.name));
        } else if (sort === 'newest') {
            filtered.reverse();
        } else if (sort === 'oldest') {
            // Keep original insertion order.
            filtered.sort((a, b) => units.indexOf(a) - units.indexOf(b));
        }

        return filtered;
    }


    // ==========================================
    // TABLE RENDERING
    // ==========================================

    function renderUnits() {
        const filtered = getFilteredUnits();

        unitsTableBody.innerHTML = '';

        unitsCount.textContent =
            `${filtered.length} ${filtered.length === 1 ? 'unit' : 'units'}`;

        unitsEmptyState.hidden = filtered.length !== 0;

        filtered.forEach(unit => {
            const productCount = getProductCount(unit.id);

            const row = document.createElement('tr');

            row.innerHTML = `
                <td>
                    <div class="unit-name-cell">
                        <div class="unit-symbol-icon">
                            ${escapeHTML(unit.symbol)}
                        </div>

                        <div>
                            <div class="unit-name-text">
                                ${escapeHTML(unit.name)}
                            </div>
                            <span class="unit-id-text">
                                ${escapeHTML(unit.id)}
                            </span>
                        </div>
                    </div>
                </td>

                <td>
                    <span class="unit-symbol">
                        ${escapeHTML(unit.symbol)}
                    </span>
                </td>

                <td>
                    <span class="unit-type-tag">
                        ${escapeHTML(unit.type)}
                    </span>
                </td>

                <td>
                    <span class="unit-product-count">
                        ${productCount}
                    </span>
                </td>

                <td>
                    <span class="unit-status ${getStatusClass(unit.status)}">
                        ${escapeHTML(unit.status)}
                    </span>
                </td>

                <td>
                    <div class="unit-actions">
                        <button class="unit-action-button"
                                type="button"
                                data-action="details"
                                data-id="${escapeHTML(unit.id)}"
                                title="View details">
                            ↗
                        </button>

                        <button class="unit-action-button"
                                type="button"
                                data-action="edit"
                                data-id="${escapeHTML(unit.id)}"
                                title="Edit unit">
                            ✎
                        </button>

                        <button class="unit-action-button"
                                type="button"
                                data-action="delete"
                                data-id="${escapeHTML(unit.id)}"
                                title="Delete unit">
                            ×
                        </button>
                    </div>
                </td>
            `;

            unitsTableBody.appendChild(row);
        });
    }


    function refreshPage() {
        updateStatistics();
        renderUnits();
    }


    // ==========================================
    // CREATE MODAL
    // ==========================================

    function openCreateModal() {
        unitForm.reset();

        unitEditId.value = '';
        unitStatus.value = 'Active';

        unitModalTitle.textContent = 'Create unit';
        $('saveUnitButton').textContent = 'Create unit';

        showModal(unitModal);
        unitName.focus();
    }


    // ==========================================
    // EDIT MODAL
    // ==========================================

    function openEditModal(unitId) {
        const unit = units.find(item => item.id === unitId);

        if (!unit) return;

        unitEditId.value = unit.id;
        unitName.value = unit.name;
        unitSymbol.value = unit.symbol;
        unitType.value = unit.type;
        unitDescription.value = unit.description || '';
        unitStatus.value = unit.status;

        unitModalTitle.textContent = 'Edit unit';
        $('saveUnitButton').textContent = 'Save changes';

        hideModal(unitDetailsModal);
        showModal(unitModal);

        unitName.focus();
    }


    // ==========================================
    // SAVE UNIT
    // ==========================================

    unitForm.addEventListener('submit', event => {
        event.preventDefault();

        const editId = unitEditId.value;

        const name = unitName.value.trim();
        const symbol = unitSymbol.value.trim();
        const type = unitType.value;
        const description = unitDescription.value.trim();
        const status = unitStatus.value;

        if (!name || !symbol || !type) {
            alert('Please complete all required fields.');
            return;
        }

        const duplicateName = units.some(unit =>
            unit.name.toLowerCase() === name.toLowerCase() &&
            unit.id !== editId
        );

        if (duplicateName) {
            alert('A unit with this name already exists.');
            unitName.focus();
            return;
        }

        const duplicateSymbol = units.some(unit =>
            unit.symbol.toLowerCase() === symbol.toLowerCase() &&
            unit.id !== editId
        );

        if (duplicateSymbol) {
            alert('A unit with this symbol already exists.');
            unitSymbol.focus();
            return;
        }

        if (editId) {
            const unit = units.find(item => item.id === editId);

            if (!unit) return;

            unit.name = name;
            unit.symbol = symbol;
            unit.type = type;
            unit.description = description;
            unit.status = status;

        } else {
            units.push({
                id: getNextUnitId(),
                name,
                symbol,
                type,
                description,
                status
            });
        }

        hideModal(unitModal);
        refreshPage();
    });


    // ==========================================
    // DETAILS MODAL
    // ==========================================

    function openDetailsModal(unitId) {
        const unit = units.find(item => item.id === unitId);

        if (!unit) return;

        selectedUnitId = unitId;

        $('detailsUnitName').textContent = unit.name;
        $('detailsUnitSymbol').textContent = unit.symbol;
        $('detailsUnitId').textContent = unit.id;
        $('detailsUnitType').textContent = unit.type;
        $('detailsUnitProducts').textContent = getProductCount(unit.id);
        $('detailsUnitStatus').textContent = unit.status;
        $('detailsUnitDescription').textContent =
            unit.description || 'No description provided.';

        showModal(unitDetailsModal);
    }


    // ==========================================
    // DELETE UNIT
    // ==========================================

    function deleteUnit(unitId) {
        const unit = units.find(item => item.id === unitId);

        if (!unit) return;

        const productCount = getProductCount(unitId);

        if (productCount > 0) {
            alert(
                `This unit cannot be deleted because it is assigned to ${productCount} product(s).`
            );
            return;
        }

        const confirmed = confirm(
            `Are you sure you want to delete "${unit.name}"?`
        );

        if (!confirmed) return;

        units = units.filter(item => item.id !== unitId);

        if (selectedUnitId === unitId) {
            selectedUnitId = null;
            hideModal(unitDetailsModal);
        }

        refreshPage();
    }


    // ==========================================
    // TABLE ACTIONS
    // ==========================================

    unitsTableBody.addEventListener('click', event => {
        const button = event.target.closest('button[data-action]');

        if (!button) return;

        const action = button.dataset.action;
        const unitId = button.dataset.id;

        if (action === 'details') {
            openDetailsModal(unitId);
        } else if (action === 'edit') {
            openEditModal(unitId);
        } else if (action === 'delete') {
            deleteUnit(unitId);
        }
    });


    // ==========================================
    // EVENT LISTENERS
    // ==========================================

    $('createUnitButton').addEventListener('click', openCreateModal);
    $('emptyCreateUnitButton').addEventListener('click', openCreateModal);

    $('closeUnitModal').addEventListener('click', () => hideModal(unitModal));
    $('cancelUnitModal').addEventListener('click', () => hideModal(unitModal));

    $('closeUnitDetails').addEventListener('click', () => hideModal(unitDetailsModal));
    $('closeUnitDetailsButton').addEventListener('click', () => hideModal(unitDetailsModal));

    $('editUnitFromDetails').addEventListener('click', () => {
        if (selectedUnitId) {
            openEditModal(selectedUnitId);
        }
    });

    $('deleteUnitFromDetails').addEventListener('click', () => {
        if (selectedUnitId) {
            deleteUnit(selectedUnitId);
        }
    });

    unitSearch.addEventListener('input', renderUnits);
    unitTypeFilter.addEventListener('change', renderUnits);
    unitStatusFilter.addEventListener('change', renderUnits);
    unitSort.addEventListener('change', renderUnits);


    // Close modal when clicking outside its content.
    [unitModal, unitDetailsModal].forEach(modal => {
        modal.addEventListener('click', event => {
            if (event.target === modal) {
                hideModal(modal);
            }
        });
    });


    // Close modal with Escape.
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            if (!unitModal.hidden) {
                hideModal(unitModal);
            }

            if (!unitDetailsModal.hidden) {
                hideModal(unitDetailsModal);
            }
        }
    });


    // ==========================================
    // INITIAL RENDER
    // ==========================================

    refreshPage();

});
