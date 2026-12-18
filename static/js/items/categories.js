
(() => {
    const categories = Array.isArray(window.INITIAL_CATEGORIES)
        ? [...window.INITIAL_CATEGORIES]
        : [];

    const products = Array.isArray(window.CATEGORY_PRODUCTS)
        ? [...window.CATEGORY_PRODUCTS]
        : [];

    const container = document.getElementById('categoriesContainer');
    const searchInput = document.getElementById('categorySearch');
    const statusFilter = document.getElementById('categoryStatusFilter');
    const sortSelect = document.getElementById('categorySort');

    const categoryModal = document.getElementById('categoryModal');
    const detailsModal = document.getElementById('categoryDetailsModal');
    const categoryForm = document.getElementById('categoryForm');

    const createButton = document.getElementById('createCategoryButton');
    const emptyCreateButton = document.getElementById('emptyCreateButton');

    const gridButton = document.getElementById('gridViewButton');
    const listButton = document.getElementById('listViewButton');

    let currentDetailsId = null;
    let openMenuId = null;
    let currentView = 'grid';

    const getProductCount = (categoryName) => {
        return products.filter(product =>
            String(product.category || '').toLowerCase() ===
            String(categoryName).toLowerCase()
        ).length;
    };

    const getCategoryById = (id) =>
        categories.find(category => category.id === id);

    const escapeHTML = window.AppUtils.escapeHTML;

    // Category icons (electronics-minimal set); other categories keep their emoji.
    const CATEGORY_ICON_FILES = {
        'smartphones': 'smartphones',
        'laptops & computers': 'laptops',
        'tablets': 'tablets',
        'tvs & monitors': 'televisions',
        'audio & headphones': 'headphones',
        'gaming': 'gaming',
        'smartwatches': 'smartwatches',
        'accessories': 'accessories'
    };

    const categoryIconHTML = (category, fallback) => {
        const file = CATEGORY_ICON_FILES[String(category.name || '').trim().toLowerCase()];
        return file
            ? `<img class="category-icon-image" src="/static/img/categories/${file}.png" alt="">`
            : escapeHTML(category.icon || fallback);
    };

    const formatPrice = (price) => window.AppUtils.formatPrice(price, { style: 'currency', currency: 'RSD', maximumFractionDigits: 0 });

    const updateStatistics = () => {
        const active = categories.filter(category => category.status === 'Active').length;
        const inactive = categories.filter(category => category.status === 'Inactive').length;

        document.getElementById('totalCategories').textContent = categories.length;
        document.getElementById('activeCategories').textContent = active;
        document.getElementById('inactiveCategories').textContent = inactive;

        const categorizedProducts = categories.reduce(
            (sum, category) => sum + getProductCount(category.name),
            0
        );

        document.getElementById('totalCategoryProducts').textContent =
            categorizedProducts;
    };

    const getFilteredCategories = () => {
        const searchTerm = searchInput.value.trim().toLowerCase();
        const selectedStatus = statusFilter.value;
        const sortValue = sortSelect.value;

        let result = categories.filter(category => {
            const matchesSearch =
                category.name.toLowerCase().includes(searchTerm) ||
                category.id.toLowerCase().includes(searchTerm) ||
                (category.description || '').toLowerCase().includes(searchTerm);

            const matchesStatus =
                selectedStatus === 'all' || category.status === selectedStatus;

            return matchesSearch && matchesStatus;
        });

        result.sort((a, b) => {
            switch (sortValue) {
                case 'name-desc':
                    return b.name.localeCompare(a.name);
                case 'products-desc':
                    return getProductCount(b.name) - getProductCount(a.name);
                case 'products-asc':
                    return getProductCount(a.name) - getProductCount(b.name);
                default:
                    return a.name.localeCompare(b.name);
            }
        });

        return result;
    };

    const renderCategories = () => {
        const filteredCategories = getFilteredCategories();

        container.innerHTML = '';
        container.classList.toggle('list-view', currentView === 'list');

        document.getElementById('categoryResultCount').textContent =
            `${filteredCategories.length} ${filteredCategories.length === 1 ? 'category' : 'categories'}`;

        document.getElementById('categoriesEmptyState').hidden =
            filteredCategories.length !== 0;

        filteredCategories.forEach(category => {
            const count = getProductCount(category.name);
            const card = document.createElement('article');

            card.className = 'category-card';
            card.dataset.id = category.id;

            card.innerHTML = `
                <div class="category-card-top">
                    <div class="category-card-icon">
                        ${categoryIconHTML(category, '📦')}
                    </div>

                    <button
                        class="category-menu-button"
                        data-action="menu"
                        data-id="${escapeHTML(category.id)}"
                        aria-label="Category actions"
                        title="More actions"
                    >···</button>
                </div>

                <h3>${escapeHTML(category.name)}</h3>

                <p class="category-card-description">
                    ${escapeHTML(category.description || 'No description provided.')}
                </p>

                <div class="category-card-bottom">
                    <span class="category-product-count">
                        <strong>${count}</strong>
                        ${count === 1 ? 'Product' : 'Products'}
                    </span>

                    <span class="category-status ${category.status === 'Active' ? 'active' : 'inactive'}">
                        ${escapeHTML(category.status)}
                    </span>
                </div>

                ${openMenuId === category.id ? `
                    <div class="category-action-menu">
                        <button data-action="details" data-id="${escapeHTML(category.id)}">View Details</button>
                        <button data-action="edit" data-id="${escapeHTML(category.id)}">Edit Category</button>
                        <button class="delete-action" data-action="delete" data-id="${escapeHTML(category.id)}">Delete Category</button>
                    </div>
                ` : ''}
            `;

            container.appendChild(card);
        });
    };

    const refreshPage = () => {
        updateStatistics();
        renderCategories();
    };

    const openCreateModal = () => {
        categoryForm.reset();

        document.getElementById('categoryEditId').value = '';
        document.getElementById('categoryModalTitle').textContent = 'Create Category';
        document.getElementById('saveCategoryButton').textContent = 'Create Category';
        document.getElementById('categoryStatus').value = 'Active';

        categoryModal.classList.add('open');
        document.getElementById('categoryName').focus({ preventScroll: true });
    };

    const closeCreateModal = () => {
        categoryModal.classList.remove('open');
    };

    const openEditModal = (id) => {
        const category = getCategoryById(id);
        if (!category) return;

        categoryForm.reset();

        document.getElementById('categoryEditId').value = category.id;
        document.getElementById('categoryName').value = category.name;
        document.getElementById('categoryDescription').value = category.description || '';
        document.getElementById('categoryIcon').value = category.icon || '📦';
        document.getElementById('categoryStatus').value = category.status;

        document.getElementById('categoryModalTitle').textContent = 'Edit Category';
        document.getElementById('saveCategoryButton').textContent = 'Save Changes';

        detailsModal.classList.remove('open');
        categoryModal.classList.add('open');
        document.getElementById('categoryName').focus({ preventScroll: true });
    };

    const generateCategoryId = () => {
        const highestNumber = categories.reduce((highest, category) => {
            const match = String(category.id).match(/CAT-(\d+)/);
            return match ? Math.max(highest, Number(match[1])) : highest;
        }, 0);

        return `CAT-${String(highestNumber + 1).padStart(3, '0')}`;
    };

    categoryForm.addEventListener('submit', (event) => {
        event.preventDefault();

        const editId = document.getElementById('categoryEditId').value;
        const name = document.getElementById('categoryName').value.trim();
        const description = document.getElementById('categoryDescription').value.trim();
        const icon = document.getElementById('categoryIcon').value;
        const status = document.getElementById('categoryStatus').value;

        if (!name) {
            alert('Please enter a category name.');
            return;
        }

        const duplicate = categories.some(category =>
            category.name.toLowerCase() === name.toLowerCase() &&
            category.id !== editId
        );

        if (duplicate) {
            alert('A category with this name already exists.');
            return;
        }

        if (editId) {
            const category = getCategoryById(editId);

            if (category) {
                const oldName = category.name;

                category.name = name;
                category.description = description;
                category.icon = icon;
                category.status = status;

                // Keep existing products connected if the category is renamed.
                products.forEach(product => {
                    if (
                        String(product.category || '').toLowerCase() ===
                        oldName.toLowerCase()
                    ) {
                        product.category = name;
                    }
                });
            }
        } else {
            categories.push({
                id: generateCategoryId(),
                name,
                description,
                icon,
                status
            });
        }

        closeCreateModal();
        refreshPage();
    });

    const deleteCategory = (id) => {
        const category = getCategoryById(id);
        if (!category) return;

        const productCount = getProductCount(category.name);

        if (productCount > 0) {
            alert(
                `This category contains ${productCount} product(s). ` +
                'Move those products to another category before deleting it.'
            );
            return;
        }

        const confirmed = confirm(
            `Are you sure you want to delete "${category.name}"?`
        );

        if (!confirmed) return;

        const index = categories.findIndex(item => item.id === id);
        if (index !== -1) {
            categories.splice(index, 1);
        }

        openMenuId = null;
        refreshPage();
    };

    const openDetailsModal = (id) => {
        const category = getCategoryById(id);
        if (!category) return;

        currentDetailsId = id;

        const categoryProducts = products.filter(product =>
            String(product.category || '').toLowerCase() ===
            category.name.toLowerCase()
        );

        document.getElementById('detailsCategoryIcon').innerHTML =
            categoryIconHTML(category, '📦');

        document.getElementById('detailsCategoryName').textContent =
            category.name;

        document.getElementById('detailsCategoryDescription').textContent =
            category.description || 'No description provided.';

        document.getElementById('detailsCategoryId').textContent = category.id;
        document.getElementById('detailsProductCount').textContent = categoryProducts.length;
        document.getElementById('detailsCategoryStatus').textContent = category.status;

        const productsList = document.getElementById('detailsProductsList');
        productsList.innerHTML = '';

        if (categoryProducts.length === 0) {
            productsList.innerHTML = `
                <div class="details-no-products">
                    There are no products in this category yet.
                </div>
            `;
        } else {
            categoryProducts.forEach(product => {
                const row = document.createElement('div');
                row.className = 'details-product-row';

                row.innerHTML = `
                    <div>
                        <strong>${escapeHTML(product.name)}</strong>
                        <span>${escapeHTML(product.sku || 'No SKU')}</span>
                    </div>
                    <span class="details-product-price">
                        ${formatPrice(product.price)}
                    </span>
                `;

                productsList.appendChild(row);
            });
        }

        openMenuId = null;
        renderCategories();
        detailsModal.classList.add('open');
    };

    container.addEventListener('click', (event) => {
        const actionButton = event.target.closest('[data-action]');

        if (actionButton) {
            event.stopPropagation();

            const action = actionButton.dataset.action;
            const id = actionButton.dataset.id;

            if (action === 'menu') {
                openMenuId = openMenuId === id ? null : id;
                renderCategories();
            } else if (action === 'details') {
                openDetailsModal(id);
            } else if (action === 'edit') {
                openMenuId = null;
                openEditModal(id);
            } else if (action === 'delete') {
                deleteCategory(id);
            }

            return;
        }

        const card = event.target.closest('.category-card');
        if (card) {
            openDetailsModal(card.dataset.id);
        } else if (openMenuId) {
            openMenuId = null;
            renderCategories();
        }
    });

    document.getElementById('closeCategoryModal')
        .addEventListener('click', closeCreateModal);

    document.getElementById('cancelCategoryModal')
        .addEventListener('click', closeCreateModal);

    document.getElementById('closeDetailsModal')
        .addEventListener('click', () => detailsModal.classList.remove('open'));

    document.getElementById('detailsCloseButton')
        .addEventListener('click', () => detailsModal.classList.remove('open'));

    document.getElementById('detailsEditButton')
        .addEventListener('click', () => {
            if (currentDetailsId) {
                openEditModal(currentDetailsId);
            }
        });

    categoryModal.addEventListener('click', (event) => {
        if (event.target === categoryModal) closeCreateModal();
    });

    detailsModal.addEventListener('click', (event) => {
        if (event.target === detailsModal) {
            detailsModal.classList.remove('open');
        }
    });

    createButton.addEventListener('click', openCreateModal);
    emptyCreateButton.addEventListener('click', openCreateModal);

    searchInput.addEventListener('input', renderCategories);
    statusFilter.addEventListener('change', renderCategories);
    sortSelect.addEventListener('change', renderCategories);

    gridButton.addEventListener('click', () => {
        currentView = 'grid';
        gridButton.classList.add('active');
        listButton.classList.remove('active');
        renderCategories();
    });

    listButton.addEventListener('click', () => {
        currentView = 'list';
        listButton.classList.add('active');
        gridButton.classList.remove('active');
        renderCategories();
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            closeCreateModal();
            detailsModal.classList.remove('open');
            openMenuId = null;
            renderCategories();
        }
    });

    refreshPage();
})();
