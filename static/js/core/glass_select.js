// The native select owns the value, validation and form events.
(function () {
    const singleSelectContainers = [
        '#discountModalOverlay',
        'main.module-items',
        'main.module-payments',
        'main.module-customers',
        'main.staff-page',
        'main.module-settings',
        'main.account-settings-page',
        'main.module-reports',
        'main.reports-page',
        '.device-management-dialog',
        '.integration-dialog',
        'main.brands-page',
        'main.variants-page',
        'main.units-page',
        'main.modifiers-page',
        'main.custom-attributes-page',
        'main.price-lists-page',
        'main.channel-listings-page',
        'main.image-library-page',
        'main.payment-finance-page',
        '#brandModal',
        '#brandDetailsModal',
        '#variantModal',
        '#variantDetailsModal',
        '#unitModal',
        '#unitDetailsModal',
        '#modifierModal',
        '#modifierDetailsModal',
        '#attributeModal',
        '#attributeDetailsModal',
        '#priceListModal',
        '#itemPriceModal',
        '#channelListingModalOverlay',
        '#imageModalOverlay',
    ];
    const selects = document.querySelectorAll([
        '.item-library-content .filter-group select',
        '#itemModal .form-field select',
        '.categories-page .toolbar-controls select',
        '#categoryModal .form-field select',
        '.inventory-page .inventory-filters select',
        '#stockAdjustmentModal select',
        '.discounts-page .discount-filters select',
        ...singleSelectContainers.map(container => `${container} select:not([multiple])`)
    ].join(', '));
    const all = [];

    function scrollParent(element) {
        let node = element.parentElement;
        while (node && node !== document.body) {
            const overflow = getComputedStyle(node).overflowY;
            if (overflow === 'auto' || overflow === 'scroll') {
                return node;
            }
            node = node.parentElement;
        }
        return null;
    }

    selects.forEach((select, controlIndex) => {
        const fieldLabels = Array.from(select.labels);
        const wrapper = document.createElement('div');
        wrapper.className = 'glass-select';
        // Read implicit labels without the text of their nested options.
        select.replaceWith(wrapper);
        const fieldName = select.getAttribute('aria-label') ||
            fieldLabels.map(field => field.textContent.trim()).join(' ').replace(/\s*\*$/, '') ||
            select.options[0]?.label;
        wrapper.appendChild(select);
        select.classList.add('glass-select-native');
        select.tabIndex = -1;
        select.setAttribute('aria-hidden', 'true');

        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'glass-select-button';
        button.setAttribute('role', 'combobox');
        button.setAttribute('aria-haspopup', 'listbox');
        button.setAttribute('aria-expanded', 'false');
        if (select.hasAttribute('aria-labelledby')) {
            button.setAttribute('aria-labelledby', select.getAttribute('aria-labelledby'));
        } else if (fieldName) {
            button.setAttribute('aria-label', fieldName);
        }
        if (select.hasAttribute('aria-describedby')) {
            button.setAttribute('aria-describedby', select.getAttribute('aria-describedby'));
        }
        select.addEventListener('focus', () => button.focus());
        fieldLabels.forEach(field => field.addEventListener('click', event => {
            if (wrapper.contains(event.target)) return;
            event.preventDefault();
            button.focus();
        }));
        const label = document.createElement('span');
        label.className = 'glass-select-label';
        const chevron = document.createElement('span');
        chevron.className = 'glass-select-chevron';
        chevron.setAttribute('aria-hidden', 'true');
        button.append(label, chevron);

        const list = document.createElement('ul');
        list.id = 'glass-list-' + controlIndex;
        button.setAttribute('aria-controls', list.id);
        list.className = 'glass-select-list';
        list.setAttribute('role', 'listbox');
        list.tabIndex = -1;
        list.addEventListener('mousedown', event => event.preventDefault());

        let items = [];
        let active = -1;
        let search = '';
        let lastKeyTime = 0;

        function available(index) {
            const option = select.options[index];
            return !!option && !option.matches(':disabled') && !option.closest('[hidden]');
        }

        function nextAvailable(start, step) {
            for (let i = start; i >= 0 && i < items.length; i += step) {
                if (available(i)) return i;
            }
            return -1;
        }

        function buildList() {
            list.textContent = '';
            items = Array.from(select.options).map((option, index) => {
                const item = document.createElement('li');
                item.id = list.id + '-' + index;
                item.setAttribute('role', 'option');
                item.className = 'glass-select-option';
                item.textContent = option.label;
                item.addEventListener('click', event => {
                    event.preventDefault();
                    choose(index);
                });
                item.addEventListener('mousemove', () => highlight(index, false));
                list.appendChild(item);
                return item;
            });
        }

        buildList();

        wrapper.append(button, list);

        function sync() {
            const option = select.options[select.selectedIndex];
            label.textContent = option ? option.label : '';
            wrapper.classList.toggle('is-placeholder', !!option && option.value === '' && select.required);
            button.disabled = select.matches(':disabled');
            button.setAttribute('aria-required', String(select.required));
            if (button.disabled) close();
            items.forEach((item, index) => {
                const source = select.options[index];
                item.hidden = !source || !!source.closest('[hidden]');
                item.setAttribute('aria-disabled', String(!available(index)));
                item.setAttribute('aria-selected', String(index === select.selectedIndex));
            });
        }

        function highlight(index, scroll = true) {
            if (!available(index)) return;
            active = index;
            items.forEach((item, i) => item.classList.toggle('is-active', i === active));
            const item = items[active];
            button.setAttribute('aria-activedescendant', item.id);
            if (scroll) {
                // Move only the list, never the document or the dialog underneath.
                const top = item.offsetTop;
                const bottom = top + item.offsetHeight;
                if (top < list.scrollTop) list.scrollTop = top;
                else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight;
            }
        }

        function placeList() {
            const box = wrapper.getBoundingClientRect();
            const bounds = scrollParent(wrapper)?.getBoundingClientRect();
            const sidebar = document.querySelector('.app-layout > .sidebar');
            const header = sidebar && !wrapper.closest('dialog, [role="dialog"], #itemModal, #categoryModal') &&
                getComputedStyle(sidebar).position === 'sticky' ? sidebar.getBoundingClientRect().bottom : 0;
            const left = Math.max(0, bounds?.left ?? 0) + 8;
            const right = Math.min(document.documentElement.clientWidth, bounds?.right ?? Infinity) - 8;
            const below = Math.min(window.innerHeight, bounds?.bottom ?? Infinity) - box.bottom - 10;
            const above = box.top - Math.max(header, bounds?.top ?? 0) - 10;

            list.style.maxWidth = '';
            list.style.maxHeight = '';
            if (list.offsetWidth > right - left) list.style.maxWidth = Math.max(0, right - left) + 'px';
            const width = list.offsetWidth;
            // Prefer aligning either edge with the field, even when the list is wider.
            const x = box.left + width <= right ? box.left : Math.max(left, Math.min(box.right, right) - width);
            list.style.left = Math.floor(x - box.left) + 'px';
            const up = list.offsetHeight > below && above > below;
            wrapper.classList.toggle('open-up', up);
            const room = up ? above : below;
            if (list.offsetHeight > room) list.style.maxHeight = Math.max(0, Math.floor(room)) + 'px';
        }

        function refreshList() {
            placeList();
            active = -1;
            button.removeAttribute('aria-activedescendant');
            items.forEach(item => item.classList.remove('is-active'));
            highlight(available(select.selectedIndex) ? select.selectedIndex : nextAvailable(0, 1));
        }

        function open() {
            if (select.matches(':disabled')) {
                return;
            }
            all.forEach(other => other !== control && other.close());
            sync();
            wrapper.classList.add('is-open');
            button.setAttribute('aria-expanded', 'true');
            button.focus({ preventScroll: true });
            refreshList();
            window.addEventListener('resize', placeList);
        }

        function close() {
            search = '';
            wrapper.classList.remove('is-open');
            button.setAttribute('aria-expanded', 'false');
            button.removeAttribute('aria-activedescendant');
            window.removeEventListener('resize', placeList);
        }

        function choose(index) {
            if (select.matches(':disabled') || !available(index)) return;
            if (select.selectedIndex !== index) {
                select.selectedIndex = index;
                select.dispatchEvent(new Event('input', { bubbles: true }));
                select.dispatchEvent(new Event('change', { bubbles: true }));
            }
            sync();
            close();
        }

        button.addEventListener('click', () => {
            wrapper.classList.contains('is-open') ? close() : open();
        });

        button.addEventListener('keydown', event => {
            const isOpen = wrapper.classList.contains('is-open');
            if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
                event.preventDefault();
                if (!isOpen) {
                    open();
                } else {
                    const step = event.key === 'ArrowDown' ? 1 : -1;
                    highlight(nextAvailable(active + step, step));
                }
            } else if (isOpen && (event.key === 'Home' || event.key === 'End')) {
                event.preventDefault();
                highlight(event.key === 'Home' ? nextAvailable(0, 1) : nextAvailable(items.length - 1, -1));
            } else if (event.key === 'Enter' || event.key === ' ') {
                if (isOpen) {
                    event.preventDefault();
                    choose(active);
                }
            } else if (event.key === 'Escape') {
                if (isOpen) {
                    event.preventDefault();
                    event.stopPropagation();
                    close();
                }
            } else if (event.key === 'Tab') {
                close();
            } else if (event.key.length === 1 && !event.isComposing && !event.ctrlKey && !event.altKey && !event.metaKey) {
                // Type to find an available option. Only Enter or Space commits it.
                event.preventDefault();
                if (!isOpen) open();
                const key = event.key.toLowerCase();
                search = event.timeStamp - lastKeyTime > 700 || search === key ? key : search + key;
                lastKeyTime = event.timeStamp;
                const start = active < 0 ? 0 : active + (search.length === 1 ? 1 : 0);
                for (let i = 0; i < items.length; i++) {
                    const index = (start + i) % items.length;
                    if (available(index) && items[index].textContent.toLowerCase().startsWith(search)) {
                        highlight(index);
                        break;
                    }
                }
            }
        });

        button.addEventListener('blur', close);
        select.addEventListener('change', sync);
        if (select.form) {
            select.form.addEventListener('reset', () => setTimeout(sync));
        }

        // Channel changes can disable individual options without replacing them.
        new MutationObserver(mutations => {
            if (mutations.some(m => m.type === 'childList' || m.attributeName === 'label')) {
                buildList();
            }
            sync();
            if (wrapper.classList.contains('is-open')) refreshList();
        }).observe(select, {
            childList: true, subtree: true, attributes: true,
            attributeFilter: ['disabled', 'hidden', 'label', 'selected', 'required']
        });

        // Value set from code (select.value = ... / selectedIndex = ...): keep the label in step.
        ['value', 'selectedIndex'].forEach(prop => {
            const proto = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, prop);
            Object.defineProperty(select, prop, {
                configurable: true,
                get() { return proto.get.call(this); },
                set(v) { proto.set.call(this, v); sync(); }
            });
        });

        const control = { wrapper, close, sync };
        all.push(control);
        sync();
    });

    // Dialogs fill their dropdowns from code before they open: refresh them then.
    const itemModal = document.getElementById('itemModal');
    if (itemModal) {
        new MutationObserver(() => {
            if (!itemModal.hidden) {
                all.forEach(control => control.sync());
            } else {
                all.forEach(control => control.close());
            }
        }).observe(itemModal, { attributes: true, attributeFilter: ['hidden'] });
    }

    const categoryModal = document.getElementById('categoryModal');
    if (categoryModal) {
        new MutationObserver(() => {
            if (categoryModal.classList.contains('open')) {
                all.forEach(control => control.sync());
            } else {
                all.forEach(control => control.close());
            }
        }).observe(categoryModal, { attributes: true, attributeFilter: ['class'] });
    }

    document.addEventListener('click', event => {
        all.forEach(control => {
            if (!control.wrapper.contains(event.target)) {
                control.close();
            }
        });
    });
})();
