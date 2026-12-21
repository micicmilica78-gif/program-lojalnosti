document.querySelectorAll('[data-change]').forEach(el => el.addEventListener('change', () => el.form.requestSubmit()));
document.querySelectorAll('[data-filter]').forEach(el => {
    const panel = el.closest('.panel');
    const filters = Array.from(panel.querySelectorAll('[data-column]'));
    function filterRows() {
        const term = el.value.toLowerCase().trim();
        panel.querySelectorAll('tbody tr, [data-row]').forEach(row => {
            row.hidden = !row.textContent.toLowerCase().includes(term) ||
                filters.some(f => f.value && row.cells?.[Number(f.dataset.column)]?.textContent.trim() !== f.value);
        });
    }
    el.addEventListener('input', filterRows);
    filters.forEach(f => f.addEventListener('change', filterRows));
});

document.querySelectorAll('[data-card]').forEach(image => {
    const refresh = () => {
        image.src = image.dataset.card + '?v=' + Date.now();
    };
    setInterval(refresh, 5000);
});

document.querySelectorAll('[data-review]').forEach(form => {
    const rewarded = form.querySelector('[name=rewarded]');
    rewarded?.addEventListener('change', () => {
        form.querySelector('[name=accept]').required = rewarded.checked;
    });
});

const preview = document.querySelector('[data-preview]');
if (preview) {
    function update() {
        const data = new FormData(preview);
        const price = Number(data.get('price'));
        const quantity = Number(data.get('qty'));
        const points = Number(data.get('points'));
        const limit = Math.floor(price / 2) * quantity;
        const used = Math.min(points, limit);
        const net = price * quantity - used;
        const format = value => value.toLocaleString('sr-Latn-RS');
        const earned = Math.floor(net * Number(data.get('rate')) / 10000);
        preview.querySelector('output').textContent = preview.checkValidity()
            ? `Limit ${format(limit)} pts · Applied ${format(used)} pts · ${format(net)} RSD net · ${format(earned)} new points`
            : 'Enter valid quantities and non-negative amounts.';
    }
    preview.addEventListener('input', update);
    update();
}

const recommendation = document.querySelector('[data-recommend]');
if (recommendation) {
    const form = recommendation.closest('form');
    const hint = recommendation.textContent;
    function suggest() {
        if (form.elements.pickup_only?.checked) {
            recommendation.textContent = 'Pickup is free. Only the selected reward will be included.';
            return;
        }
        const selected = ['sku', 'second'].filter((key, index) => {
            const product = form.elements[key];
            const quantity = form.elements[index ? 'qty2' : 'qty'];
            return !product.disabled && product.value && Number(quantity.value) > 0;
        });
        const categories = selected.map(k => form.elements[k].selectedOptions[0]?.dataset.category);
        const skus = selected.map(k => form.elements[k].value);
        const channel = form.elements.channel?.value || 'Retail Store';
        const options = [...form.elements.reward.options].filter(option => {
            const { match, sku, stock, channel: scope } = option.dataset;
            return Number(stock) > 0 && ['All', channel].includes(scope) &&
                (sku ? skus.includes(sku) : categories.includes(match));
        });
        recommendation.textContent = options.length ? 'Compatible rewards · ' + options.map(o => o.textContent).join(', ') + '. ' + hint : hint;
    }
    form.addEventListener('selectionchange:cart', suggest);
}

// Retries of one submitted form use the same event reference.
document.querySelectorAll('form[method="post"]').forEach(form => {
    const eventId = document.createElement('input');
    eventId.type = 'hidden';
    eventId.name = 'event_id';
    eventId.value = Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
    form.append(eventId);
});

const checkout = document.querySelector('[data-checkout]');
if (checkout) {
    const controls = checkout.elements;
    const prior = checkout.querySelector('[data-recheck]');
    for (const name of ['qty','qty2','rewards','gift']) {
        const field = controls.namedItem(name);
        if (!field) continue;
        field.min = name === 'gift' || name === 'qty' ? '0' : '1';
        if (name !== 'gift') field.max = '10';
    }
    if (prior) {
        const data = JSON.parse(prior.textContent);
        const products = [...new Set(data.items)];
        for (const [name, value] of Object.entries({
            sku: products[0] || controls.sku.value, second: products[1] || '',
            qty: data.items.filter(s => s === products[0]).length,
            qty2: data.items.filter(s => s === products[1]).length || 1,
            reward: data.reward || '', rewards: data.qty || 1, gift: data.gift,
            method: data.method, channel: data.location, delivery: data.delivery
        })) {
            if (controls.namedItem(name) && value != null) controls.namedItem(name).value = value;
        }
        if (controls.bank) controls.bank.checked = !!data.bank;
    }
    if (controls.pickup_only && prior) {
        controls.pickup_only.checked = Number(controls.qty.value) === 0 && !controls.second.value;
    }
    function matchAccount() {
        const member = controls.buyer.value === 'member';
        checkout.querySelectorAll('[data-member-only]').forEach(group => {
            group.hidden = !member;
            group.querySelectorAll('input, select').forEach(input => input.disabled = !member);
        });
        for (const input of [controls.simulate, controls.scan, controls.bank]) {
            if (!input) continue;
            input.closest('label').hidden = !member;
            input.disabled = !member || (input === controls.scan && controls.simulate?.checked);
        }
        const pickup = member && !!controls.pickup_only?.checked;
        checkout.querySelectorAll('[data-products]').forEach(group => {
            group.hidden = pickup;
            group.querySelectorAll('input, select').forEach(input => input.disabled = pickup);
        });
        checkout.querySelector('[data-payment]').hidden = pickup;
        controls.gift.disabled = pickup;
        checkout.querySelector('[data-calculate]').textContent = pickup ? 'Review pickup' : 'Calculate purchase';
        const discount = checkout.querySelector('[value="quote_points"]');
        if (discount) discount.hidden = !member || pickup;
        if (controls.reward) {
            controls.reward.required = pickup;
            controls.rewards.disabled = !member || !controls.reward.value;
            controls.rewards.closest('label').hidden = controls.rewards.disabled;
        }
        controls.qty2.disabled = pickup || !controls.second.value;
        controls.qty2.closest('label').hidden = controls.qty2.disabled;
        checkout.dispatchEvent(new Event('selectionchange:cart'));
    }
    checkout.addEventListener('change', matchAccount);
    matchAccount();
}

const manual = document.querySelector('[data-manual]');
if (manual) {
    function matchAction() {
        const action = manual.elements.kind.value;
        const fields = {
            amount: ['Correction'],
            target: ['Merge', 'Restore verified debt'],
            deadline: ['Suspend'],
            identity_verified: ['Merge']
        };
        for (const [name, actions] of Object.entries(fields)) {
            const control = manual.elements.namedItem(name);
            control.disabled = !actions.includes(action);
            control.closest('label').hidden = control.disabled;
            control.required = !control.disabled;
        }
    }
    manual.elements.kind.addEventListener('change', matchAction);
    matchAction();
}

const launch = document.querySelector('[data-launch]');
if (launch?.elements.sku?.selectedOptions.length) {
    function loadTerms() {
        const fields = launch.elements;
        const values = fields.sku.selectedOptions[0].dataset;
        for (const key of ['date', 'channel', 'hours', 'limit']) {
            fields.namedItem(key).value = values[key];
        }
        fields.allowed.checked = values.allowed === '1';
        fields.reason.value = '';
    }
    launch.elements.sku.addEventListener('change', loadTerms);
    loadTerms();
}
