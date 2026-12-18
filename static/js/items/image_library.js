document.addEventListener('DOMContentLoaded', () => {
    const images = (Array.isArray(window.INITIAL_IMAGE_LIBRARY)
        ? window.INITIAL_IMAGE_LIBRARY
        : []).map(image => ({ ...image, data_url: image.data_url || '', file_name: image.file_name || '' }));
    const products = Array.isArray(window.IMAGE_PRODUCTS) ? window.IMAGE_PRODUCTS : [];
    const categories = Array.isArray(window.IMAGE_CATEGORIES) ? window.IMAGE_CATEGORIES : [];
    const escapeHTML = window.AppUtils.escapeHTML;
    const productMap = new Map(products.map(product => [Number(product.id), product]));
    const categoryMap = new Map(categories.map(category => [category.name, category]));

    const gallery = document.getElementById('imageGallery');
    const emptyState = document.getElementById('imageLibraryEmptyState');
    const modalOverlay = document.getElementById('imageModalOverlay');
    const form = document.getElementById('imageForm');
    const formError = document.getElementById('imageFormError');
    const imageFileInput = document.getElementById('imageFile');
    const imageLabelInput = document.getElementById('imageLabel');
    const imageAltInput = document.getElementById('imageAltText');
    const productSelect = document.getElementById('imageProduct');
    const primaryCheckbox = document.getElementById('imageIsPrimary');
    const previewImage = document.getElementById('imageUploadPreviewElement');
    const previewPlaceholder = document.getElementById('imageUploadPlaceholder');
    const searchInput = document.getElementById('imageSearch');
    const assignmentFilter = document.getElementById('imageAssignmentFilter');
    const categoryFilter = document.getElementById('imageCategoryFilter');
    const sourceFilter = document.getElementById('imageSourceFilter');
    const modalTitle = document.getElementById('imageModalTitle');

    let modalReturnFocus = null;
    let pendingDataUrl = '';
    let pendingFileName = '';
    let idSequence = images.length + 1;
    let editingImageId = '';

    function getProduct(image) {
        return image.product_id === null || image.product_id === undefined
            ? null
            : productMap.get(Number(image.product_id)) || null;
    }

    function getCategoryName(image) {
        const product = getProduct(image);
        return product ? product.category : (image.preview_category || '');
    }

    function getCategoryIcon(categoryName) {
        const category = categoryMap.get(categoryName);
        return category ? category.icon : '▧';
    }

    function renderStatistics() {
        document.getElementById('totalImages').textContent = images.length;
        document.getElementById('assignedImages').textContent =
            images.filter(image => Boolean(getProduct(image))).length;
        document.getElementById('unassignedImages').textContent =
            images.filter(image => !getProduct(image)).length;
        document.getElementById('imagesMissingAlt').textContent =
            images.filter(image => !String(image.alt_text || '').trim()).length;
    }

    function getFilteredImages() {
        const query = searchInput.value.trim().toLowerCase();

        return images.filter(image => {
            const product = getProduct(image);
            const categoryName = getCategoryName(image);
            const isAssigned = Boolean(product);
            const isUploaded = Boolean(image.data_url);
            const searchable = [
                image.label,
                image.file_name,
                image.alt_text,
                product ? product.name : 'Unassigned',
                product ? product.sku : '',
                product ? product.brand : '',
                categoryName
            ].join(' ').toLowerCase();

            return searchable.includes(query) &&
                (assignmentFilter.value === 'all' ||
                    (assignmentFilter.value === 'assigned' && isAssigned) ||
                    (assignmentFilter.value === 'unassigned' && !isAssigned)) &&
                (categoryFilter.value === 'all' || categoryName === categoryFilter.value) &&
                (sourceFilter.value === 'all' ||
                    (sourceFilter.value === 'uploaded' && isUploaded) ||
                    (sourceFilter.value === 'demo' && !isUploaded));
        });
    }

    function renderImageCard(image) {
        const product = getProduct(image);
        const categoryName = getCategoryName(image);
        const icon = getCategoryIcon(categoryName);
        const preview = image.data_url
            ? `<img src="${escapeHTML(image.data_url)}" alt="${escapeHTML(image.alt_text || '')}" loading="lazy">`
            : `<div class="image-demo-placeholder">
                    <span class="image-demo-icon" aria-hidden="true">${escapeHTML(icon)}</span>
                    <span class="image-demo-caption">Demo preview</span>
               </div>`;
        const assignedText = product
            ? `${escapeHTML(product.name)} · ${escapeHTML(product.sku)}`
            : 'Unassigned';
        const altText = String(image.alt_text || '').trim();
        const sourceLabel = image.data_url ? 'Uploaded' : 'Demo placeholder';
        const primaryBadge = product && image.is_primary
            ? '<span class="image-card-badge primary">Primary</span>'
            : '';
        const altContent = altText
            ? `<span class="image-card-alt-text">${escapeHTML(altText)}</span>`
            : '<span class="image-card-alt-text">Alt text needed</span>';
        const card = document.createElement('article');
        card.className = 'image-card';
        card.innerHTML = `
            <div class="image-card-preview">
                ${preview}
                <div class="image-card-badges">
                    <span class="image-card-badge">${sourceLabel}</span>
                    ${primaryBadge}
                </div>
            </div>
            <div class="image-card-content">
                <span class="image-card-label" title="${escapeHTML(image.label)}">${escapeHTML(image.label)}</span>
                <span class="image-card-product" title="${assignedText}">${assignedText}</span>
                <span class="image-card-alt ${altText ? '' : 'missing'}">
                    <span aria-hidden="true">${altText ? 'Alt' : '!'}</span>
                    ${altContent}
                </span>
                <div class="image-card-actions">
                    <button type="button" data-action="edit" data-id="${escapeHTML(image.id)}" aria-label="Edit ${escapeHTML(image.label)}">Edit</button>
                    <button type="button" class="remove-image-button" data-action="remove" data-id="${escapeHTML(image.id)}" aria-label="Remove ${escapeHTML(image.label)}">Remove</button>
                </div>
            </div>`;
        return card;
    }

    function renderImages() {
        const filteredImages = getFilteredImages();
        gallery.replaceChildren(...filteredImages.map(renderImageCard));
        document.getElementById('imageResultCount').textContent =
            `${filteredImages.length} ${filteredImages.length === 1 ? 'image' : 'images'}`;
        gallery.hidden = filteredImages.length === 0;
        emptyState.hidden = filteredImages.length > 0;
        renderStatistics();
    }

    function setPreview(dataUrl, altText, categoryName) {
        if (dataUrl) {
            previewImage.src = dataUrl;
            previewImage.alt = altText || 'Selected image preview';
            previewImage.hidden = false;
            previewPlaceholder.hidden = true;
            return;
        }

        previewImage.removeAttribute('src');
        previewImage.hidden = true;
        previewPlaceholder.hidden = false;
        previewPlaceholder.querySelector('span').textContent = getCategoryIcon(categoryName);
    }

    function syncPrimaryControl() {
        const hasProduct = Boolean(productSelect.value);
        primaryCheckbox.disabled = !hasProduct;
        if (!hasProduct) primaryCheckbox.checked = false;
    }

    function clearFormError() {
        formError.hidden = true;
        formError.textContent = '';
    }

    function openModal(image = null, trigger = document.getElementById('addImageButton')) {
        modalReturnFocus = trigger;
        editingImageId = image ? image.id : '';
        pendingDataUrl = '';
        pendingFileName = '';
        form.reset();
        document.getElementById('imageId').value = image ? image.id : '';
        imageLabelInput.value = image ? image.label : '';
        imageAltInput.value = image ? (image.alt_text || '') : '';
        productSelect.value = image && image.product_id !== null && image.product_id !== undefined
            ? String(image.product_id)
            : '';
        primaryCheckbox.checked = Boolean(image && image.is_primary && image.product_id !== null);
        modalTitle.textContent = image ? 'Edit image' : 'Add image';
        document.getElementById('imageFileRequiredMark').hidden = Boolean(image);
        document.getElementById('imageFileHint').textContent = image
            ? 'Choose a file to replace the current image preview.'
            : 'Choose an image file. New uploads are kept only until this page is reloaded.';
        clearFormError();
        syncPrimaryControl();
        setPreview(image ? image.data_url : '', image ? image.alt_text : '', getCategoryName(image || {}));
        modalOverlay.hidden = false;
        document.body.classList.add('image-modal-open');
        image ? imageLabelInput.focus() : imageFileInput.focus();
    }

    function closeModal(focusTarget = modalReturnFocus) {
        modalOverlay.hidden = true;
        document.body.classList.remove('image-modal-open');
        clearFormError();
        if (focusTarget && typeof focusTarget.focus === 'function') {
            focusTarget.focus();
        }
    }

    function validateForm() {
        const label = imageLabelInput.value.trim();
        const editingImage = images.find(image => image.id === editingImageId);
        if (!label) return 'Enter an image label.';
        if (!editingImage && !pendingDataUrl) return 'Choose an image file to upload.';
        return '';
    }

    function saveImage(event) {
        event.preventDefault();
        const validationMessage = validateForm();
        if (validationMessage) {
            formError.textContent = validationMessage;
            formError.hidden = false;
            return;
        }

        const existingIndex = images.findIndex(image => image.id === editingImageId);
        const existing = existingIndex >= 0 ? images[existingIndex] : null;
        const productId = productSelect.value ? Number(productSelect.value) : null;
        const product = productId === null ? null : productMap.get(productId);
        const record = {
            id: existing ? existing.id : `IMG-${String(idSequence++).padStart(3, '0')}`,
            product_id: product ? product.id : null,
            label: imageLabelInput.value.trim(),
            alt_text: imageAltInput.value.trim(),
            is_primary: Boolean(product && primaryCheckbox.checked),
            preview_category: product ? product.category : (existing ? getCategoryName(existing) : ''),
            data_url: pendingDataUrl || (existing ? existing.data_url : ''),
            file_name: pendingFileName || (existing ? existing.file_name : '')
        };

        if (record.is_primary) {
            images.forEach(image => {
                if (image.id !== record.id && Number(image.product_id) === Number(record.product_id)) {
                    image.is_primary = false;
                }
            });
        }

        if (existingIndex >= 0) {
            images[existingIndex] = record;
        } else {
            images.unshift(record);
        }

        renderImages();
        const editTrigger = Array.from(gallery.querySelectorAll('[data-action="edit"]'))
            .find(button => button.dataset.id === record.id);
        closeModal(editTrigger || document.getElementById('addImageButton'));
    }

    function handleFileSelection() {
        const file = imageFileInput.files && imageFileInput.files[0];
        if (!file) return;

        const allowedTypes = new Set(['image/jpeg', 'image/png', 'image/webp', 'image/gif']);
        if (!allowedTypes.has(file.type)) {
            imageFileInput.value = '';
            formError.textContent = 'Choose a JPG, PNG, WEBP, or GIF image.';
            formError.hidden = false;
            return;
        }
        if (file.size > 5 * 1024 * 1024) {
            imageFileInput.value = '';
            formError.textContent = 'Image files must be 5 MB or smaller.';
            formError.hidden = false;
            return;
        }

        const reader = new FileReader();
        reader.addEventListener('load', () => {
            if (typeof reader.result !== 'string') return;
            pendingDataUrl = reader.result;
            pendingFileName = file.name;
            setPreview(pendingDataUrl, imageAltInput.value.trim(), getCategoryName({ product_id: productSelect.value }));
            if (!imageLabelInput.value.trim()) {
                imageLabelInput.value = file.name.replace(/\.[^.]+$/, '').replace(/[-_]+/g, ' ');
            }
            clearFormError();
        });
        reader.addEventListener('error', () => {
            formError.textContent = 'This image could not be previewed. Choose another file.';
            formError.hidden = false;
        });
        reader.readAsDataURL(file);
    }

    document.getElementById('addImageButton').addEventListener('click', event => {
        openModal(null, event.currentTarget);
    });

    document.querySelectorAll('[data-close-image-modal]').forEach(button => {
        button.addEventListener('click', closeModal);
    });

    modalOverlay.addEventListener('click', event => {
        if (event.target === modalOverlay) closeModal();
    });

    modalOverlay.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            event.preventDefault();
            closeModal();
            return;
        }
        if (event.key !== 'Tab') return;

        const focusable = Array.from(modalOverlay.querySelectorAll(
            'button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )).filter(element => !element.closest('[hidden]'));
        if (focusable.length === 0) return;

        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });

    imageFileInput.addEventListener('change', handleFileSelection);
    imageAltInput.addEventListener('input', () => {
        if (pendingDataUrl) setPreview(pendingDataUrl, imageAltInput.value.trim(), getCategoryName({ product_id: productSelect.value }));
    });
    productSelect.addEventListener('change', () => {
        syncPrimaryControl();
        if (!pendingDataUrl) {
            const existing = images.find(image => image.id === editingImageId);
            setPreview(existing ? existing.data_url : '', imageAltInput.value.trim(), getCategoryName({ product_id: productSelect.value }));
        }
    });

    form.addEventListener('submit', saveImage);
    [searchInput, assignmentFilter, categoryFilter, sourceFilter].forEach(control => {
        control.addEventListener(control === searchInput ? 'input' : 'change', renderImages);
    });

    document.getElementById('clearImageFilters').addEventListener('click', () => {
        searchInput.value = '';
        assignmentFilter.value = 'all';
        categoryFilter.value = 'all';
        sourceFilter.value = 'all';
        renderImages();
    });

    gallery.addEventListener('click', event => {
        const button = event.target.closest('[data-action]');
        if (!button) return;
        const image = images.find(entry => entry.id === button.dataset.id);
        if (!image) return;

        if (button.dataset.action === 'edit') {
            openModal(image, button);
        } else if (button.dataset.action === 'remove' && window.confirm(`Remove "${image.label}" from the image library?`)) {
            const index = images.findIndex(entry => entry.id === image.id);
            images.splice(index, 1);
            renderImages();
        }
    });

    renderImages();
});
