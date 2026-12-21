// Reveal the first invalid control and animate each field without changing the form's validation rules.
(function () {
    const scope = [
        '#itemModal',
        '#categoryModal',
        'main.inventory-page',
        'main.discounts-page',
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
        '#transactionDialog',
        '#stockAdjustmentModal',
        '#inventoryDetailsModal',
        '#discountModalOverlay',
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
    ].join(', ');

    function visibleControl(field) {
        return field.closest('.glass-select')?.querySelector('.glass-select-button') || field;
    }

    function reveal(field) {
        const control = visibleControl(field);
        control.focus({ preventScroll: true });
        // A sticky header or a scrollable dialog can cover an otherwise on-screen field.
        const box = control.getBoundingClientRect();
        const x = box.left + box.width / 2;
        if (![box.top + 2, box.bottom - 2].every(y => control.contains(document.elementFromPoint(x, y)))) {
            control.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' });
        }
    }

    function flash(field, shakeTarget) {
        if (field) {
            field.classList.remove('field-flash');
        }
        if (shakeTarget) {
            shakeTarget.classList.remove('field-shake');
        }
        void document.body.offsetWidth;
        if (field) {
            field.classList.add('field-flash');
        }
        if (shakeTarget) {
            shakeTarget.classList.add('field-shake');
        }
    }

    function shakeTargetFor(element) {
        return element.closest('.glass-select') ||
            element.closest('.form-field, .discount-form-field, .inventory-form-row > div, label') ||
            element;
    }

    // Native required / min / max checks (inventory dialog, Promotions, Early Access, ...)
    document.addEventListener('invalid', event => {
        const field = event.target;
        if (!field.closest || !field.closest(scope)) {
            return;
        }
        event.preventDefault();
        // The live calculator checks validity on every keystroke.
        const form = field.form;
        if (form && !form.matches('[data-preview]') &&
            form.querySelector('input:invalid, select:invalid, textarea:invalid') === field) {
            reveal(field);
        }
        if (!form?.matches('[data-preview]')) {
            window.inputErrors.show(field);
        }
        flash(visibleControl(field), shakeTargetFor(field));
    }, true);

    document.addEventListener('animationend', event => {
        const name = event.animationName || '';
        if (name.includes('field-flash')) {
            event.target.classList.remove('field-flash');
        } else if (name.includes('field-shake')) {
            event.target.classList.remove('field-shake');
        }
    });

    // Discount form checks fields in code and shows a message: also mark the field it names.
    const discountForm = document.getElementById('discountForm');
    const discountError = document.getElementById('discountFormError');
    if (discountForm && discountError) {
        discountForm.addEventListener('submit', () => {
            setTimeout(() => {
                if (discountError.hidden) {
                    return;
                }
                const message = discountError.textContent.toLowerCase();
                let field = null;
                let shake = null;
                if (message.includes('name')) {
                    field = document.getElementById('discountName');
                } else if (message.includes('value') || message.includes('percentage') || message.includes('rsd amount')) {
                    field = document.getElementById('discountValue');
                    shake = field && field.closest('.discount-form-field');
                } else if (message.includes('category or product')) {
                    field = ['discountCategoryTargets', 'discountProductTargets']
                        .map(id => document.getElementById(id))
                        .find(el => el && !el.closest('[hidden]'));
                } else if (message.includes('sales channel')) {
                    shake = discountForm.querySelector('.discount-channel-field');
                } else if (message.includes('end date')) {
                    field = document.getElementById('discountEndDate');
                }
                if (field || shake) {
                    const target = field || shake.querySelector('input');
                    if (target) reveal(target);
                    flash(field && visibleControl(field), shake || shakeTargetFor(field));
                }
            });
        });
    }
    // Forms that check fields in code (novalidate) on the catalog pages: after a
    // submit that left the form open, also mark the required fields that are empty.
    document.addEventListener('submit', event => {
        const form = event.target;
        if (!form.noValidate || !form.closest('#channelListingModalOverlay, #imageModalOverlay, #priceListModal, #itemPriceModal')) {
            return;
        }
        setTimeout(() => {
            if (form.closest('[hidden]')) {
                return;
            }
            const invalid = [...form.querySelectorAll(':invalid')]
                .filter(field => field.matches('input, select, textarea') && !field.closest('[hidden]'));
            if (invalid.length) reveal(invalid[0]);
            invalid.forEach(field => flash(visibleControl(field), shakeTargetFor(field)));
        });
    }, true);
})();
