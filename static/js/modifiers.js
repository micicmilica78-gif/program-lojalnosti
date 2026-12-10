
document.addEventListener('DOMContentLoaded', () => {

    // ==========================================
    // INITIAL DATA
    // ==========================================

    let modifiers = Array.isArray(window.INITIAL_MODIFIERS)
        ? window.INITIAL_MODIFIERS.map(modifier => ({
            ...modifier,
            options: (modifier.options || []).map(option => ({ ...option })),
            product_ids: [...(modifier.product_ids || [])]
        }))
        : [];

    const products = Array.isArray(window.MODIFIER_PRODUCTS)
        ? window.MODIFIER_PRODUCTS
        : [];

    let selectedModifierId = null;

    const $ = id => document.getElementById(id);


    // ==========================================
    // ELEMENTS
    // ==========================================

    const modifierSearch = $('modifierSearch');
    const modifierSelectionFilter = $('modifierSelectionFilter');
    const modifierStatusFilter = $('modifierStatusFilter');
    const modifierSort = $('modifierSort');

    const modifiersTableBody = $('modifiersTableBody');
    const modifiersEmptyState = $('modifiersEmptyState');
    const modifiersCount = $('modifiersCount');

    const modifierModal = $('modifierModal');
    const modifierDetailsModal = $('modifierDetailsModal');
    const modifierForm = $('modifierForm');

    const modifierEditId = $('modifierEditId');
    const modifierName = $('modifierName');
    const modifierCode = $('modifierCode');
    const modifierDescription = $('modifierDescription');
    const modifierSelectionType = $('modifierSelectionType');
    const modifierStatus = $('modifierStatus');
    const modifierOptions = $('modifierOptions');
    const modifierProducts = $('modifierProducts');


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


    function formatPrice(value) {
        return new Intl.NumberFormat('sr-RS').format(value) + ' RSD';
    }


    function getAssignedProducts(modifier) {
        return products.filter(product =>
            modifier.product_ids.includes(product.id)
        );
    }


    function getNextModifierId() {
        const highestNumber = modifiers.reduce((highest, modifier) => {
            const match = String(modifier.id).match(/MOD-(\d+)/);
            return match ? Math.max(highest, Number(match[1])) : highest;
        }, 0);

        return `MOD-${String(highestNumber + 1).padStart(3, '0')}`;
    }


    function showModal(modal) {
        modal.hidden = false;
        document.body.style.overflow = 'hidden';
    }


    function hideModal(modal) {
        modal.hidden = true;

        if (modifierModal.hidden && modifierDetailsModal.hidden) {
            document.body.style.overflow = '';
        }
    }


    function getStatusClass(status) {
        return status === 'Active' ? 'active' : 'inactive';
    }


    function getModifierIcon(name) {
        const normalized = name.toLowerCase();

        if (normalized.includes('warranty')) return '⌑';
        if (normalized.includes('setup')) return '⚙';
        if (normalized.includes('data')) return '⇄';
        if (normalized.includes('gift')) return '◇';
        if (normalized.includes('screen')) return '▣';

        return '＋';
    }


    // ==========================================
    // OPTIONS PARSING
    // ==========================================

    function parseOptions(value) {
        const lines = value.split('\n')
            .map(line => line.trim())
            .filter(Boolean);

        const parsed = [];

        for (const line of lines) {
            const separatorIndex = line.lastIndexOf('|');

            if (separatorIndex === -1) {
                return {
                    error: `Invalid option format: "${line}". Use Option name | Price.`
                };
            }

            const name = line.slice(0, separatorIndex).trim();
            const priceText = line.slice(separatorIndex + 1).trim();
            const price = Number(priceText.replace(',', '.'));

            if (!name || priceText === '' || !Number.isFinite(price) || price < 0) {
                return {
                    error: `Check the name and price in: "${line}".`
                };
            }

            parsed.push({
                name,
                price: Math.round(price * 100) / 100
            });
        }

        if (parsed.length === 0) {
            return { error: 'Add at least one modifier option.' };
        }

        const duplicateNames = parsed.map(option => option.name.toLowerCase());

        if (new Set(duplicateNames).size !== duplicateNames.length) {
            return { error: 'Option names must be unique within a modifier group.' };
        }

        return { options: parsed };
    }


    function optionsToText(options) {
        return (options || [])
            .map(option => `${option.name} | ${option.price}`)
            .join('\n');
    }


    // ==========================================
    // STATISTICS
    // ==========================================

    function updateStatistics() {
        const active = modifiers.filter(item => item.status === 'Active').length;
        const inactive = modifiers.filter(item => item.status === 'Inactive').length;

        const assignedProductIds = new Set(
            modifiers.flatMap(item => item.product_ids || [])
        );

        $('totalModifiers').textContent = modifiers.length;
        $('activeModifiers').textContent = active;
        $('inactiveModifiers').textContent = inactive;
        $('assignedProducts').textContent = assignedProductIds.size;
    }


    // ==========================================
    // FILTERING AND SORTING
    // ==========================================

    function getFilteredModifiers() {
        const search = modifierSearch.value.trim().toLowerCase();
        const selection = modifierSelectionFilter.value;
        const status = modifierStatusFilter.value;
        const sort = modifierSort.value;

        let filtered = modifiers.filter(modifier => {

            const matchesSearch = [
                modifier.name,
                modifier.code,
                modifier.id,
                modifier.description
            ].some(value =>
                String(value || '').toLowerCase().includes(search)
            );

            const matchesSelection =
                selection === 'all' || modifier.selection_type === selection;

            const matchesStatus =
                status === 'all' || modifier.status === status;

            return matchesSearch && matchesSelection && matchesStatus;
        });

        if (sort === 'name-asc') {
            filtered.sort((a, b) => a.name.localeCompare(b.name));
        } else if (sort === 'name-desc') {
            filtered.sort((a, b) => b.name.localeCompare(a.name));
        } else if (sort === 'newest') {
            filtered.reverse();
        } else if (sort === 'oldest') {
            filtered.sort((a, b) => modifiers.indexOf(a) - modifiers.indexOf(b));
        }

        return filtered;
    }


    // ==========================================
    // TABLE RENDERING
    // ==========================================

    function renderModifiers() {
        const filtered = getFilteredModifiers();

        modifiersTableBody.innerHTML = '';

        modifiersCount.textContent =
            `${filtered.length} ${filtered.length === 1 ? 'modifier' : 'modifiers'}`;

        modifiersEmptyState.hidden = filtered.length !== 0;

        filtered.forEach(modifier => {
            const row = document.createElement('tr');

            row.innerHTML = `
                <td>
                    <div class="modifier-name-cell">
                        <div class="modifier-icon">
                            ${getModifierIcon(modifier.name)}
                        </div>

                        <div>
                            <div class="modifier-name-text">
                                ${escapeHTML(modifier.name)}
                            </div>
                            <span class="modifier-id-text">
                                ${escapeHTML(modifier.id)}
                            </span>
                        </div>
                    </div>
                </td>

                <td>
                    <span class="modifier-code">
                        ${escapeHTML(modifier.code)}
                    </span>
                </td>

                <td>
                    <span class="modifier-options-count">
                        ${(modifier.options || []).length}
                    </span>
                </td>

                <td>
                    <span class="modifier-selection-tag">
                        ${escapeHTML(modifier.selection_type)}
                    </span>
                </td>

                <td>
                    <span class="modifier-product-count">
                        ${(modifier.product_ids || []).length}
                    </span>
                </td>

                <td>
                    <span class="modifier-status ${getStatusClass(modifier.status)}">
                        ${escapeHTML(modifier.status)}
                    </span>
                </td>

                <td>
                    <div class="modifier-actions">

                        <button class="modifier-action-button"
                                type="button"
                                data-action="details"
                                data-id="${escapeHTML(modifier.id)}"
                                title="View details">↗</button>

                        <button class="modifier-action-button"
                                type="button"
                                data-action="edit"
                                data-id="${escapeHTML(modifier.id)}"
                                title="Edit modifier">✎</button>

                        <button class="modifier-action-button"
                                type="button"
                                data-action="delete"
                                data-id="${escapeHTML(modifier.id)}"
                                title="Delete modifier">×</button>

                    </div>
                </td>
            `;

            modifiersTableBody.appendChild(row);
        });
    }


    function refreshPage() {
        updateStatistics();
        renderModifiers();
    }


    // ==========================================
    // PRODUCT SELECT
    // ==========================================

    function setSelectedProducts(productIds) {
        const selected = new Set(productIds || []);

        Array.from(modifierProducts.options).forEach(option => {
            option.selected = selected.has(Number(option.value));
        });
    }


    function getSelectedProductIds() {
        return Array.from(modifierProducts.selectedOptions)
            .map(option => Number(option.value));
    }


    // ==========================================
    // CREATE MODAL
    // ==========================================

    function openCreateModal() {
        modifierForm.reset();

        modifierEditId.value = '';
        modifierStatus.value = 'Active';
        modifierSelectionType.value = 'Single';

        setSelectedProducts([]);

        $('modifierModalTitle').textContent = 'Create modifier';
        $('saveModifierButton').textContent = 'Create modifier';

        showModal(modifierModal);
        modifierName.focus();
    }


    // ==========================================
    // EDIT MODAL
    // ==========================================

    function openEditModal(modifierId) {
        const modifier = modifiers.find(item => item.id === modifierId);

        if (!modifier) return;

        modifierEditId.value = modifier.id;
        modifierName.value = modifier.name;
        modifierCode.value = modifier.code;
        modifierDescription.value = modifier.description || '';
        modifierSelectionType.value = modifier.selection_type;
        modifierStatus.value = modifier.status;
        modifierOptions.value = optionsToText(modifier.options);

        setSelectedProducts(modifier.product_ids);

        $('modifierModalTitle').textContent = 'Edit modifier';
        $('saveModifierButton').textContent = 'Save changes';

        hideModal(modifierDetailsModal);
        showModal(modifierModal);

        modifierName.focus();
    }


    // ==========================================
    // SAVE MODIFIER
    // ==========================================

    modifierForm.addEventListener('submit', event => {
        event.preventDefault();

        const editId = modifierEditId.value;

        const name = modifierName.value.trim();
        const code = modifierCode.value.trim().toUpperCase();
        const description = modifierDescription.value.trim();
        const selectionType = modifierSelectionType.value;
        const status = modifierStatus.value;

        if (!name || !code) {
            alert('Please complete all required fields.');
            return;
        }

        const parsedOptions = parseOptions(modifierOptions.value);

        if (parsedOptions.error) {
            alert(parsedOptions.error);
            modifierOptions.focus();
            return;
        }

        const duplicateName = modifiers.some(item =>
            item.name.toLowerCase() === name.toLowerCase() &&
            item.id !== editId
        );

        if (duplicateName) {
            alert('A modifier with this name already exists.');
            modifierName.focus();
            return;
        }

        const duplicateCode = modifiers.some(item =>
            item.code.toLowerCase() === code.toLowerCase() &&
            item.id !== editId
        );

        if (duplicateCode) {
            alert('A modifier with this code already exists.');
            modifierCode.focus();
            return;
        }

        const productIds = getSelectedProductIds();

        if (editId) {
            const modifier = modifiers.find(item => item.id === editId);

            if (!modifier) return;

            modifier.name = name;
            modifier.code = code;
            modifier.description = description;
            modifier.selection_type = selectionType;
            modifier.status = status;
            modifier.options = parsedOptions.options;
            modifier.product_ids = productIds;

        } else {
            modifiers.push({
                id: getNextModifierId(),
                name,
                code,
                description,
                selection_type: selectionType,
                required: false,
                status,
                product_ids: productIds,
                options: parsedOptions.options
            });
        }

        hideModal(modifierModal);
        refreshPage();
    });


    // ==========================================
    // DETAILS MODAL
    // ==========================================

    function openDetailsModal(modifierId) {
        const modifier = modifiers.find(item => item.id === modifierId);

        if (!modifier) return;

        selectedModifierId = modifierId;

        const assignedProducts = getAssignedProducts(modifier);

        $('detailsModifierName').textContent = modifier.name;
        $('detailsModifierDescription').textContent =
            modifier.description || 'No description provided.';

        $('detailsModifierId').textContent = modifier.id;
        $('detailsModifierCode').textContent = modifier.code;
        $('detailsModifierSelection').textContent = modifier.selection_type;
        $('detailsModifierProductsCount').textContent = assignedProducts.length;
        $('detailsModifierStatus').textContent = modifier.status;
        $('detailsModifierRequired').textContent = modifier.required ? 'Yes' : 'No';


        // Options
        const optionsContainer = $('detailsModifierOptions');
        optionsContainer.innerHTML = '';

        (modifier.options || []).forEach(option => {
            const optionRow = document.createElement('div');
            optionRow.className = 'details-option-row';

            optionRow.innerHTML = `
                <span class="details-option-name">
                    ${escapeHTML(option.name)}
                </span>
                <span class="details-option-price">
                    ${formatPrice(option.price)}
                </span>
            `;

            optionsContainer.appendChild(optionRow);
        });


        // Assigned products
        const productsContainer = $('detailsModifierProducts');
        productsContainer.innerHTML = '';

        if (assignedProducts.length === 0) {
            productsContainer.innerHTML =
                '<span class="details-empty">No products assigned.</span>';
        } else {
            assignedProducts.forEach(product => {
                const productItem = document.createElement('div');
                productItem.className = 'details-product-item';
                productItem.textContent = product.name;
                productsContainer.appendChild(productItem);
            });
        }

        showModal(modifierDetailsModal);
    }


    // ==========================================
    // DELETE MODIFIER
    // ==========================================

    function deleteModifier(modifierId) {
        const modifier = modifiers.find(item => item.id === modifierId);

        if (!modifier) return;

        const confirmed = confirm(
            `Are you sure you want to delete "${modifier.name}"?`
        );

        if (!confirmed) return;

        modifiers = modifiers.filter(item => item.id !== modifierId);

        if (selectedModifierId === modifierId) {
            selectedModifierId = null;
            hideModal(modifierDetailsModal);
        }

        refreshPage();
    }


    // ==========================================
    // TABLE ACTIONS
    // ==========================================

    modifiersTableBody.addEventListener('click', event => {
        const button = event.target.closest('button[data-action]');

        if (!button) return;

        const action = button.dataset.action;
        const modifierId = button.dataset.id;

        if (action === 'details') {
            openDetailsModal(modifierId);
        } else if (action === 'edit') {
            openEditModal(modifierId);
        } else if (action === 'delete') {
            deleteModifier(modifierId);
        }
    });


    // ==========================================
    // EVENT LISTENERS
    // ==========================================

    $('createModifierButton').addEventListener('click', openCreateModal);
    $('emptyCreateModifierButton').addEventListener('click', openCreateModal);

    $('closeModifierModal').addEventListener('click', () => {
        hideModal(modifierModal);
    });

    $('cancelModifierModal').addEventListener('click', () => {
        hideModal(modifierModal);
    });

    $('closeModifierDetails').addEventListener('click', () => {
        hideModal(modifierDetailsModal);
    });

    $('closeModifierDetailsButton').addEventListener('click', () => {
        hideModal(modifierDetailsModal);
    });

    $('editModifierFromDetails').addEventListener('click', () => {
        if (selectedModifierId) {
            openEditModal(selectedModifierId);
        }
    });

    $('deleteModifierFromDetails').addEventListener('click', () => {
        if (selectedModifierId) {
            deleteModifier(selectedModifierId);
        }
    });


    modifierSearch.addEventListener('input', renderModifiers);
    modifierSelectionFilter.addEventListener('change', renderModifiers);
    modifierStatusFilter.addEventListener('change', renderModifiers);
    modifierSort.addEventListener('change', renderModifiers);


    // Close modal by clicking backdrop.
    [modifierModal, modifierDetailsModal].forEach(modal => {
        modal.addEventListener('click', event => {
            if (event.target === modal) {
                hideModal(modal);
            }
        });
    });


    // Close modal with Escape.
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            if (!modifierModal.hidden) {
                hideModal(modifierModal);
            }

            if (!modifierDetailsModal.hidden) {
                hideModal(modifierDetailsModal);
            }
        }
    });


    // ==========================================
    // INITIAL RENDER
    // ==========================================

    refreshPage();

});
