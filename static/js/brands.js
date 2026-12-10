
(() => {
    let brands = Array.isArray(window.INITIAL_BRANDS)
        ? [...window.INITIAL_BRANDS]
        : [];

    let products = Array.isArray(window.BRAND_PRODUCTS)
        ? [...window.BRAND_PRODUCTS]
        : [];

    let selectedBrandId = null;

    const $ = (id) => document.getElementById(id);

    const grid = $('brandsGrid');
    const emptyState = $('brandsEmptyState');

    const brandModal = $('brandModal');
    const detailsModal = $('brandDetailsModal');
    const brandForm = $('brandForm');

    const searchInput = $('brandSearch');
    const statusFilter = $('brandStatusFilter');
    const sortSelect = $('brandSort');


    // -------------------------------------
    // Helpers
    // -------------------------------------

    function escapeHTML(value) {
        return String(value ?? '').replace(/[&<>"']/g, (char) => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        })[char]);
    }

    function getBrandProducts(brandName) {
        return products.filter(product =>
            String(product.brand || '').toLowerCase() ===
            String(brandName || '').toLowerCase()
        );
    }

    function formatPrice(value) {
        return new Intl.NumberFormat('sr-RS').format(Number(value) || 0) + ' RSD';
    }

    function closeAllMenus() {
        document.querySelectorAll('.brand-menu.open').forEach(menu => {
            menu.classList.remove('open');
        });
    }


    // -------------------------------------
    // Statistics
    // -------------------------------------

    function updateStatistics() {
        const active = brands.filter(brand => brand.status === 'Active').length;
        const inactive = brands.filter(brand => brand.status === 'Inactive').length;

        $('totalBrands').textContent = brands.length;
        $('activeBrands').textContent = active;
        $('inactiveBrands').textContent = inactive;
        $('totalBrandProducts').textContent = products.length;
    }


    // -------------------------------------
    // Rendering
    // -------------------------------------

    function getFilteredBrands() {
        const query = searchInput.value.trim().toLowerCase();
        const selectedStatus = statusFilter.value;
        const sort = sortSelect.value;

        let result = brands.filter(brand => {
            const matchesSearch =
                brand.name.toLowerCase().includes(query) ||
                (brand.description || '').toLowerCase().includes(query) ||
                (brand.country || '').toLowerCase().includes(query);

            const matchesStatus =
                selectedStatus === 'All' || brand.status === selectedStatus;

            return matchesSearch && matchesStatus;
        });

        result.sort((a, b) => {
            if (sort === 'name-asc') {
                return a.name.localeCompare(b.name);
            }

            if (sort === 'name-desc') {
                return b.name.localeCompare(a.name);
            }

            if (sort === 'products-desc') {
                return getBrandProducts(b.name).length -
                       getBrandProducts(a.name).length;
            }

            if (sort === 'products-asc') {
                return getBrandProducts(a.name).length -
                       getBrandProducts(b.name).length;
            }

            return 0;
        });

        return result;
    }

    function renderBrands() {
        const filtered = getFilteredBrands();

        grid.innerHTML = '';

        $('brandsCount').textContent =
            `${filtered.length} ${filtered.length === 1 ? 'brand' : 'brands'}`;

        emptyState.hidden = filtered.length > 0;
        grid.style.display = filtered.length > 0 ? 'grid' : 'none';

        filtered.forEach(brand => {
            const count = getBrandProducts(brand.name).length;
            const initial = brand.name.charAt(0).toUpperCase();

            const card = document.createElement('article');
            card.className = 'brand-card';
            card.dataset.id = brand.id;

            card.innerHTML = `
                <div class="brand-card-top">
                    <div class="brand-avatar">
                        ${escapeHTML(initial)}
                    </div>

                    <div class="brand-menu">
                        <button
                            type="button"
                            class="brand-menu-button"
                            aria-label="Brand options"
                            data-action="menu"
                        >···</button>

                        <div class="brand-menu-dropdown">
                            <button type="button" data-action="edit">
                                Edit brand
                            </button>

                            <button type="button" data-action="details">
                                View details
                            </button>

                            <button
                                type="button"
                                class="delete-brand"
                                data-action="delete"
                            >
                                Delete brand
                            </button>
                        </div>
                    </div>
                </div>

                <div class="brand-card-info">
                    <h3>${escapeHTML(brand.name)}</h3>

                    <p>
                        ${escapeHTML(brand.description || 'No description provided.')}
                    </p>
                </div>

                <div class="brand-card-bottom">
                    <span class="brand-product-count">
                        <strong>${count}</strong>
                        ${count === 1 ? 'product' : 'products'}
                    </span>

                    <span class="brand-status ${brand.status.toLowerCase()}">
                        ${escapeHTML(brand.status)}
                    </span>
                </div>
            `;

            grid.appendChild(card);
        });

        updateStatistics();
    }


    // -------------------------------------
    // Create / Edit Modal
    // -------------------------------------

    function openBrandModal(brand = null) {
        brandForm.reset();

        $('brandEditId').value = brand ? brand.id : '';
        $('brandModalTitle').textContent = brand ? 'Edit Brand' : 'Add Brand';
        $('saveBrandButton').textContent = brand ? 'Save Changes' : 'Save Brand';

        $('brandName').value = brand ? brand.name : '';
        $('brandDescription').value = brand ? brand.description || '' : '';
        $('brandCountry').value = brand ? brand.country || '' : '';
        $('brandStatus').value = brand ? brand.status : 'Active';

        brandModal.classList.add('active');
        document.body.classList.add('modal-open');

        $('brandName').focus();
    }

    function closeBrandModal() {
        brandModal.classList.remove('active');
        document.body.classList.remove('modal-open');
    }

    function saveBrand(event) {
        event.preventDefault();

        const id = $('brandEditId').value;
        const name = $('brandName').value.trim();
        const description = $('brandDescription').value.trim();
        const country = $('brandCountry').value.trim();
        const status = $('brandStatus').value;

        if (!name) {
            $('brandName').focus();
            return;
        }

        const duplicate = brands.some(brand =>
            brand.name.toLowerCase() === name.toLowerCase() &&
            brand.id !== id
        );

        if (duplicate) {
            alert('A brand with this name already exists.');
            $('brandName').focus();
            return;
        }

        if (id) {
            const brand = brands.find(item => item.id === id);

            if (!brand) return;

            const oldName = brand.name;

            brand.name = name;
            brand.description = description;
            brand.country = country;
            brand.status = status;

            products.forEach(product => {
                if (
                    String(product.brand || '').toLowerCase() ===
                    oldName.toLowerCase()
                ) {
                    product.brand = name;
                }
            });

        } else {
            const nextNumber = brands.reduce((max, brand) => {
                const number = Number(brand.id.replace('BR-', '')) || 0;
                return Math.max(max, number);
            }, 0) + 1;

            brands.push({
                id: `BR-${String(nextNumber).padStart(3, '0')}`,
                name,
                description,
                country,
                status
            });
        }

        closeBrandModal();
        renderBrands();
    }


    // -------------------------------------
    // Details Modal
    // -------------------------------------

    function openDetailsModal(brandId) {
        const brand = brands.find(item => item.id === brandId);

        if (!brand) return;

        selectedBrandId = brandId;

        const brandProducts = getBrandProducts(brand.name);

        $('detailsBrandName').textContent = brand.name;
        $('detailsBrandDescription').textContent =
            brand.description || 'No description provided.';

        $('detailsBrandId').textContent = brand.id;
        $('detailsBrandCountry').textContent = brand.country || 'Not specified';
        $('detailsBrandStatus').textContent = brand.status;
        $('detailsBrandProductCount').textContent = brandProducts.length;

        $('detailsProductsCount').textContent =
            `${brandProducts.length} ${brandProducts.length === 1 ? 'product' : 'products'}`;

        const list = $('detailsBrandProducts');
        list.innerHTML = '';

        if (brandProducts.length === 0) {
            list.innerHTML = `
                <p class="brand-no-products">
                    No products assigned to this brand.
                </p>
            `;
        } else {
            brandProducts.forEach(product => {
                const row = document.createElement('div');
                row.className = 'brand-product-row';

                row.innerHTML = `
                    <div>
                        <div class="brand-product-name">
                            ${escapeHTML(product.name)}
                        </div>

                        <div class="brand-product-sku">
                            ${escapeHTML(product.sku)}
                        </div>
                    </div>

                    <div class="brand-product-price">
                        ${formatPrice(product.price)}
                    </div>
                `;

                list.appendChild(row);
            });
        }

        detailsModal.classList.add('active');
        document.body.classList.add('modal-open');
    }

    function closeDetailsModal() {
        detailsModal.classList.remove('active');
        document.body.classList.remove('modal-open');
    }


    // -------------------------------------
    // Delete Brand
    // -------------------------------------

    function deleteBrand(brandId) {
        const brand = brands.find(item => item.id === brandId);

        if (!brand) return;

        const assignedProducts = getBrandProducts(brand.name);

        if (assignedProducts.length > 0) {
            alert(
                `This brand cannot be deleted because ${assignedProducts.length} product(s) are assigned to it.`
            );
            return;
        }

        const confirmed = confirm(
            `Are you sure you want to delete "${brand.name}"?`
        );

        if (!confirmed) return;

        brands = brands.filter(item => item.id !== brandId);

        renderBrands();
    }


    // -------------------------------------
    // Card Actions
    // -------------------------------------

    grid.addEventListener('click', event => {
        const card = event.target.closest('.brand-card');

        if (!card) return;

        const brandId = card.dataset.id;
        const actionButton = event.target.closest('[data-action]');

        if (actionButton) {
            event.stopPropagation();

            const action = actionButton.dataset.action;

            if (action === 'menu') {
                const menu = actionButton.closest('.brand-menu');
                const wasOpen = menu.classList.contains('open');

                closeAllMenus();

                if (!wasOpen) {
                    menu.classList.add('open');
                }

                return;
            }

            closeAllMenus();

            if (action === 'edit') {
                const brand = brands.find(item => item.id === brandId);
                openBrandModal(brand);
            }

            if (action === 'details') {
                openDetailsModal(brandId);
            }

            if (action === 'delete') {
                deleteBrand(brandId);
            }

            return;
        }

        openDetailsModal(brandId);
    });

    document.addEventListener('click', event => {
        if (!event.target.closest('.brand-menu')) {
            closeAllMenus();
        }
    });


    // -------------------------------------
    // Event Listeners
    // -------------------------------------

    $('createBrandButton').addEventListener('click', () => openBrandModal());

    $('closeBrandModal').addEventListener('click', closeBrandModal);
    $('cancelBrandModal').addEventListener('click', closeBrandModal);

    $('closeBrandDetails').addEventListener('click', closeDetailsModal);
    $('closeBrandDetailsButton').addEventListener('click', closeDetailsModal);

    $('editBrandFromDetails').addEventListener('click', () => {
        const brand = brands.find(item => item.id === selectedBrandId);

        if (!brand) return;

        closeDetailsModal();
        openBrandModal(brand);
    });

    brandForm.addEventListener('submit', saveBrand);

    searchInput.addEventListener('input', renderBrands);
    statusFilter.addEventListener('change', renderBrands);
    sortSelect.addEventListener('change', renderBrands);


    // Modal backdrop

    brandModal.addEventListener('click', event => {
        if (event.target === brandModal) {
            closeBrandModal();
        }
    });

    detailsModal.addEventListener('click', event => {
        if (event.target === detailsModal) {
            closeDetailsModal();
        }
    });


    // Keyboard shortcuts

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            closeBrandModal();
            closeDetailsModal();
            closeAllMenus();
        }
    });


    // -------------------------------------
    // Initial Render
    // -------------------------------------

    renderBrands();

})();
