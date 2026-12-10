document.addEventListener('DOMContentLoaded', () => {

    // ==========================================
    // INITIAL DATA
    // ==========================================

    let attributes = JSON.parse(
        JSON.stringify(window.INITIAL_CUSTOM_ATTRIBUTES || [])
    );

    const products = window.ATTRIBUTE_PRODUCTS || [];

    let currentAttributeId = null;


    // ==========================================
    // DOM ELEMENTS
    // ==========================================

    const tableBody = document.getElementById('attributesTableBody');
    const emptyState = document.getElementById('attributesEmptyState');

    const searchInput = document.getElementById('attributeSearch');
    const typeFilter = document.getElementById('attributeTypeFilter');
    const statusFilter = document.getElementById('attributeStatusFilter');
    const sortSelect = document.getElementById('attributeSort');

    const attributeModal = document.getElementById('attributeModal');
    const attributeDetailsModal = document.getElementById('attributeDetailsModal');

    const attributeForm = document.getElementById('attributeForm');

    const nameInput = document.getElementById('attributeName');
    const codeInput = document.getElementById('attributeCode');
    const descriptionInput = document.getElementById('attributeDescription');
    const typeInput = document.getElementById('attributeInputType');
    const statusInput = document.getElementById('attributeStatus');
    const optionsInput = document.getElementById('attributeOptions');
    const productsInput = document.getElementById('attributeProducts');
    const requiredInput = document.getElementById('attributeRequired');

    const optionsGroup = document.getElementById('attributeOptionsGroup');


    // ==========================================
    // HELPER FUNCTIONS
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


    function getAssignedProducts(attribute) {
        return products.filter(product =>
            (attribute.product_ids || []).includes(product.id)
        );
    }


    function getNextAttributeId() {
        const numbers = attributes.map(attribute => {
            const match = attribute.id.match(/ATTR-(\d+)/);
            return match ? Number(match[1]) : 0;
        });

        const nextNumber = Math.max(0, ...numbers) + 1;

        return `ATTR-${String(nextNumber).padStart(3, '0')}`;
    }


    function getTypeIcon(type) {
        const icons = {
            'Dropdown': '▾',
            'Multi-select': '☷',
            'Text': 'T',
            'Number': '#',
            'Boolean': '◉'
        };

        return icons[type] || '◈';
    }


    function getOptionsPreview(attribute) {
        const options = attribute.options || [];

        if (attribute.input_type === 'Boolean') {
            return 'Yes / No';
        }

        if (attribute.input_type === 'Text') {
            return 'Free text';
        }

        if (attribute.input_type === 'Number') {
            return 'Numeric value';
        }

        if (options.length === 0) {
            return 'No options';
        }

        return options.slice(0, 3).join(', ') +
            (options.length > 3 ? ` +${options.length - 3}` : '');
    }


    function parseOptions() {
        return optionsInput.value
            .split('\n')
            .map(option => option.trim())
            .filter(option => option.length > 0);
    }


    function updateOptionsVisibility() {
        const type = typeInput.value;

        const supportsOptions = [
            'Dropdown',
            'Multi-select'
        ].includes(type);

        optionsGroup.hidden = !supportsOptions;

        optionsInput.required = false;
    }


    function getSelectedProductIds() {
        return Array.from(productsInput.selectedOptions)
            .map(option => Number(option.value));
    }


    function openModal(modal) {
        modal.hidden = false;
        document.body.style.overflow = 'hidden';
    }


    function closeModal(modal) {
        modal.hidden = true;

        if (
            attributeModal.hidden &&
            attributeDetailsModal.hidden
        ) {
            document.body.style.overflow = '';
        }
    }


    // ==========================================
    // STATISTICS
    // ==========================================

    function updateStatistics() {

        const total = attributes.length;

        const active = attributes.filter(
            attribute => attribute.status === 'Active'
        ).length;

        const inactive = attributes.filter(
            attribute => attribute.status === 'Inactive'
        ).length;

        const assignedProductIds = new Set();

        attributes.forEach(attribute => {
            (attribute.product_ids || []).forEach(id => {
                assignedProductIds.add(id);
            });
        });

        document.getElementById('totalAttributes').textContent = total;

        document.getElementById('activeAttributes').textContent = active;

        document.getElementById('inactiveAttributes').textContent = inactive;

        document.getElementById('assignedProducts').textContent =
            assignedProductIds.size;
    }


    // ==========================================
    // FILTERING AND SORTING
    // ==========================================

    function getFilteredAttributes() {

        let result = [...attributes];

        const search = searchInput.value.toLowerCase().trim();
        const selectedType = typeFilter.value;
        const selectedStatus = statusFilter.value;
        const sort = sortSelect.value;


        if (search) {
            result = result.filter(attribute =>
                attribute.name.toLowerCase().includes(search) ||
                attribute.code.toLowerCase().includes(search) ||
                attribute.description.toLowerCase().includes(search)
            );
        }


        if (selectedType !== 'all') {
            result = result.filter(attribute =>
                attribute.input_type === selectedType
            );
        }


        if (selectedStatus !== 'all') {
            result = result.filter(attribute =>
                attribute.status === selectedStatus
            );
        }


        if (sort === 'newest') {
            result.sort((a, b) => b.id.localeCompare(a.id));
        }

        if (sort === 'oldest') {
            result.sort((a, b) => a.id.localeCompare(b.id));
        }

        if (sort === 'name-asc') {
            result.sort((a, b) => a.name.localeCompare(b.name));
        }

        if (sort === 'name-desc') {
            result.sort((a, b) => b.name.localeCompare(a.name));
        }

        return result;
    }


    // ==========================================
    // RENDER TABLE
    // ==========================================

    function renderAttributes() {

        const filteredAttributes = getFilteredAttributes();

        tableBody.innerHTML = '';

        document.getElementById('attributesCount').textContent =
            `${filteredAttributes.length} attributes`;

        emptyState.hidden = filteredAttributes.length !== 0;


        filteredAttributes.forEach(attribute => {

            const assignedProducts = getAssignedProducts(attribute);

            const row = document.createElement('tr');

            row.innerHTML = `
                <td>
                    <div class="attribute-name-cell">

                        <div class="attribute-type-icon">
                            ${escapeHTML(getTypeIcon(attribute.input_type))}
                        </div>

                        <div class="attribute-name-text">
                            <strong>${escapeHTML(attribute.name)}</strong>
                            <small>${escapeHTML(attribute.description)}</small>
                        </div>

                    </div>
                </td>

                <td>
                    <span class="attribute-code">
                        ${escapeHTML(attribute.code)}
                    </span>
                </td>

                <td>
                    <span class="input-type-badge">
                        ${escapeHTML(attribute.input_type)}
                    </span>
                </td>

                <td>
                    <span class="attribute-options-preview">
                        ${escapeHTML(getOptionsPreview(attribute))}
                    </span>
                </td>

                <td>
                    <span class="product-count">
                        ${assignedProducts.length}
                    </span>
                </td>

                <td>
                    <span class="status-badge ${
                        attribute.status === 'Active'
                            ? 'status-active'
                            : 'status-inactive'
                    }">
                        ${escapeHTML(attribute.status)}
                    </span>
                </td>

                <td>
                    <div class="attribute-actions">

                        <button
                            class="attribute-action-button"
                            data-action="details"
                            data-id="${escapeHTML(attribute.id)}"
                            title="View details">
                            ◉
                        </button>

                        <button
                            class="attribute-action-button"
                            data-action="edit"
                            data-id="${escapeHTML(attribute.id)}"
                            title="Edit attribute">
                            ✎
                        </button>

                        <button
                            class="attribute-action-button delete"
                            data-action="delete"
                            data-id="${escapeHTML(attribute.id)}"
                            title="Delete attribute">
                            ×
                        </button>

                    </div>
                </td>
            `;

            tableBody.appendChild(row);
        });

        updateStatistics();
    }


    // ==========================================
    // CREATE ATTRIBUTE
    // ==========================================

    function resetForm() {

        attributeForm.reset();

        document.getElementById('attributeEditId').value = '';

        Array.from(productsInput.options).forEach(option => {
            option.selected = false;
        });

        updateOptionsVisibility();
    }


    function openCreateModal() {

        resetForm();

        currentAttributeId = null;

        document.getElementById('attributeModalTitle').textContent =
            'Create Attribute';

        document.getElementById('saveAttributeButton').textContent =
            'Create Attribute';

        openModal(attributeModal);
    }


    // ==========================================
    // EDIT ATTRIBUTE
    // ==========================================

    function openEditModal(id) {

        const attribute = attributes.find(item => item.id === id);

        if (!attribute) return;

        resetForm();

        currentAttributeId = id;

        document.getElementById('attributeEditId').value = id;

        nameInput.value = attribute.name;
        codeInput.value = attribute.code;
        descriptionInput.value = attribute.description || '';
        typeInput.value = attribute.input_type;
        statusInput.value = attribute.status;
        requiredInput.checked = attribute.required || false;

        optionsInput.value = (attribute.options || []).join('\n');

        const selectedIds = attribute.product_ids || [];

        Array.from(productsInput.options).forEach(option => {
            option.selected = selectedIds.includes(Number(option.value));
        });

        document.getElementById('attributeModalTitle').textContent =
            'Edit Attribute';

        document.getElementById('saveAttributeButton').textContent =
            'Save Changes';

        updateOptionsVisibility();

        closeModal(attributeDetailsModal);
        openModal(attributeModal);
    }


    // ==========================================
    // SAVE ATTRIBUTE
    // ==========================================

    attributeForm.addEventListener('submit', event => {

        event.preventDefault();

        const name = nameInput.value.trim();

        const code = codeInput.value.trim().toUpperCase();

        const description = descriptionInput.value.trim();

        const inputType = typeInput.value;

        const status = statusInput.value;

        const required = requiredInput.checked;

        const productIds = getSelectedProductIds();

        const options = [
            'Dropdown',
            'Multi-select'
        ].includes(inputType)
            ? parseOptions()
            : [];


        if (!name || !code) {
            alert('Please enter an attribute name and code.');
            return;
        }


        const duplicateName = attributes.some(attribute =>
            attribute.name.toLowerCase() === name.toLowerCase() &&
            attribute.id !== currentAttributeId
        );

        if (duplicateName) {
            alert('An attribute with this name already exists.');
            return;
        }


        const duplicateCode = attributes.some(attribute =>
            attribute.code.toLowerCase() === code.toLowerCase() &&
            attribute.id !== currentAttributeId
        );

        if (duplicateCode) {
            alert('An attribute with this code already exists.');
            return;
        }


        if (
            ['Dropdown', 'Multi-select'].includes(inputType) &&
            options.length === 0
        ) {
            alert('Please enter at least one available option.');
            return;
        }


        if (
            ['Dropdown', 'Multi-select'].includes(inputType) &&
            new Set(options.map(option => option.toLowerCase())).size !== options.length
        ) {
            alert('Available options must be unique.');
            return;
        }


        const attributeData = {
            id: currentAttributeId || getNextAttributeId(),
            name,
            code,
            description,
            input_type: inputType,
            required,
            status,
            product_ids: productIds,
            options
        };


        if (currentAttributeId) {

            const index = attributes.findIndex(
                attribute => attribute.id === currentAttributeId
            );

            attributes[index] = attributeData;

        } else {

            attributes.push(attributeData);

        }


        closeModal(attributeModal);

        resetForm();

        currentAttributeId = null;

        renderAttributes();
    });


    // ==========================================
    // ATTRIBUTE DETAILS
    // ==========================================

    function openDetailsModal(id) {

        const attribute = attributes.find(item => item.id === id);

        if (!attribute) return;

        currentAttributeId = id;

        const assignedProducts = getAssignedProducts(attribute);

        document.getElementById('detailsAttributeName').textContent =
            attribute.name;

        document.getElementById('detailsAttributeDescription').textContent =
            attribute.description || 'No description provided.';

        document.getElementById('detailsAttributeId').textContent =
            attribute.id;

        document.getElementById('detailsAttributeCode').textContent =
            attribute.code;

        document.getElementById('detailsAttributeType').textContent =
            attribute.input_type;

        document.getElementById('detailsAttributeStatus').textContent =
            attribute.status;

        document.getElementById('detailsAttributeRequired').textContent =
            attribute.required ? 'Yes' : 'No';

        document.getElementById('detailsAttributeProductsCount').textContent =
            assignedProducts.length;


        // OPTIONS

        const optionsContainer = document.getElementById(
            'detailsAttributeOptions'
        );

        const optionsSection = document.getElementById(
            'detailsOptionsSection'
        );

        optionsContainer.innerHTML = '';

        if (attribute.options && attribute.options.length > 0) {

            optionsSection.hidden = false;

            attribute.options.forEach(option => {

                const chip = document.createElement('span');

                chip.className = 'option-chip';
                chip.textContent = option;

                optionsContainer.appendChild(chip);
            });

        } else {

            optionsSection.hidden = true;

        }


        // PRODUCTS

        const productsContainer = document.getElementById(
            'detailsAttributeProducts'
        );

        productsContainer.innerHTML = '';

        if (assignedProducts.length === 0) {

            productsContainer.innerHTML = `
                <span class="details-no-data">
                    No products assigned to this attribute.
                </span>
            `;

        } else {

            assignedProducts.forEach(product => {

                const productElement = document.createElement('div');

                productElement.className = 'details-product';

                productElement.innerHTML = `
                    <strong>${escapeHTML(product.name)}</strong>
                    <span>${escapeHTML(product.sku)}</span>
                `;

                productsContainer.appendChild(productElement);
            });
        }


        openModal(attributeDetailsModal);
    }


    // ==========================================
    // DELETE ATTRIBUTE
    // ==========================================

    function deleteAttribute(id) {

        const attribute = attributes.find(item => item.id === id);

        if (!attribute) return;

        const confirmed = confirm(
            `Are you sure you want to delete "${attribute.name}"?`
        );

        if (!confirmed) return;

        attributes = attributes.filter(item => item.id !== id);

        currentAttributeId = null;

        renderAttributes();
    }


    // ==========================================
    // TABLE ACTIONS
    // ==========================================

    tableBody.addEventListener('click', event => {

        const button = event.target.closest('[data-action]');

        if (!button) return;

        const id = button.dataset.id;
        const action = button.dataset.action;

        if (action === 'details') {
            openDetailsModal(id);
        }

        if (action === 'edit') {
            openEditModal(id);
        }

        if (action === 'delete') {
            deleteAttribute(id);
        }
    });


    // ==========================================
    // EVENT LISTENERS
    // ==========================================

    searchInput.addEventListener('input', renderAttributes);

    typeFilter.addEventListener('change', renderAttributes);

    statusFilter.addEventListener('change', renderAttributes);

    sortSelect.addEventListener('change', renderAttributes);

    typeInput.addEventListener('change', updateOptionsVisibility);


    document.getElementById('createAttributeButton')
        .addEventListener('click', openCreateModal);

    document.getElementById('emptyCreateAttributeButton')
        .addEventListener('click', openCreateModal);


    document.getElementById('closeAttributeModal')
        .addEventListener('click', () => closeModal(attributeModal));

    document.getElementById('cancelAttributeModal')
        .addEventListener('click', () => closeModal(attributeModal));


    document.getElementById('closeAttributeDetails')
        .addEventListener('click', () => closeModal(attributeDetailsModal));

    document.getElementById('closeAttributeDetailsButton')
        .addEventListener('click', () => closeModal(attributeDetailsModal));


    document.getElementById('editAttributeFromDetails')
        .addEventListener('click', () => {
            if (currentAttributeId) {
                openEditModal(currentAttributeId);
            }
        });


    // Close modal when clicking outside

    [attributeModal, attributeDetailsModal].forEach(modal => {

        modal.addEventListener('click', event => {

            if (event.target === modal) {
                closeModal(modal);
            }

        });

    });


    // Close modal with Escape

    document.addEventListener('keydown', event => {

        if (event.key === 'Escape') {

            if (!attributeModal.hidden) {
                closeModal(attributeModal);
            }

            if (!attributeDetailsModal.hidden) {
                closeModal(attributeDetailsModal);
            }

        }

    });


    // ==========================================
    // INITIALIZATION
    // ==========================================

    updateOptionsVisibility();

    renderAttributes();

});