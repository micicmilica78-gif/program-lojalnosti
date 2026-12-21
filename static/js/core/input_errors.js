// Display a short validation hint inside a text control without replacing its value.
(() => {
    const active = new Map();
    let sequence = 0;

    function messageFor(field) {
        const validity = field.validity;
        if (validity.valueMissing || !field.value.trim()) {
            const hints = {
                username: 'Enter your username or email',
                password: 'Enter your password',
                email: 'Enter your email',
                location: 'Enter the store location',
                description: 'Describe the problem'
            };
            return hints[field.name] || 'This field is required';
        }
        if (field.type === 'email') return 'Enter a valid email';
        if (validity.tooShort) return 'Use at least ' + field.minLength + ' characters';
        if (validity.tooLong) return 'Use up to ' + field.maxLength + ' characters';
        if (field.type === 'url') return 'Enter a valid URL';
        return 'Check this value';
    }

    function clear(field) {
        const state = active.get(field);
        if (!state) return;
        clearTimeout(state.timer);
        state.hint.remove();
        field.classList.remove('has-input-hint');
        for (const [key, value] of Object.entries(state.previous)) {
            if (value === null) field.removeAttribute(key);
            else field.setAttribute(key, value);
        }
        if (!field.parentElement?.querySelector('.input-error-hint')) {
            field.parentElement?.classList.remove('input-error-anchor', 'input-error-inline');
        }
        active.delete(field);
    }

    function show(field, message = null) {
        if (!field.matches('textarea, input') || !['text', 'email', 'password', 'tel', 'url', 'search', 'textarea'].includes(field.type)) return;
        clear(field);
        const previous = {
            'aria-invalid': field.getAttribute('aria-invalid'),
            'aria-describedby': field.getAttribute('aria-describedby')
        };
        const parent = field.parentElement;
        if (getComputedStyle(parent).position === 'static') {
            parent.classList.add('input-error-anchor');
            if (getComputedStyle(parent).display === 'inline') parent.classList.add('input-error-inline');
        }
        const hint = document.createElement('span');
        hint.className = 'input-error-hint';
        hint.id = 'input-error-' + (++sequence);
        hint.setAttribute('role', 'alert');
        hint.setAttribute('aria-atomic', 'true');
        parent.append(hint);
        const css = getComputedStyle(field);
        const inset = parseFloat(css.paddingLeft) + parseFloat(css.borderLeftWidth);
        const right = parseFloat(css.paddingRight) + parseFloat(css.borderRightWidth);
        const top = field.tagName === 'TEXTAREA' ? parseFloat(css.paddingTop) : 0;
        Object.assign(hint.style, {
            left: (field.offsetLeft + inset) + 'px',
            top: (field.offsetTop + top) + 'px',
            width: Math.max(0, field.offsetWidth - inset - right) + 'px',
            height: (top ? 22 : field.offsetHeight) + 'px',
            fontFamily: css.fontFamily,
            fontSize: Math.min(parseFloat(css.fontSize), 14) + 'px'
        });
        hint.textContent = message || messageFor(field);
        field.setAttribute('aria-invalid', 'true');
        field.setAttribute('aria-describedby', [previous['aria-describedby'], hint.id].filter(Boolean).join(' '));
        field.classList.add('has-input-hint');
        active.set(field, { previous, hint, timer: setTimeout(() => clear(field), 3000) });
    }

    for (const type of ['input', 'keydown', 'pointerdown']) {
        document.addEventListener(type, event => {
            if (event.type === 'keydown' && ['Tab','Shift','Enter'].includes(event.key)) return;
            for (const field of active.keys()) {
                if (field === event.target || (field.id === 'password' && event.target.id === 'username')) clear(field);
            }
        }, true);
    }
    document.addEventListener('reset', event => {
        for (const field of active.keys()) if (field.form === event.target) clear(field);
    });
    window.addEventListener('resize', () => active.forEach((_, field) => clear(field)));
    window.inputErrors = { show, clear };
})();
