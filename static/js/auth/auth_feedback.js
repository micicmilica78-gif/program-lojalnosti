// Keep the input, its message and the password toggle together during feedback.
(() => {
    function animate(field) {
        const group = field.closest('.input-group, label') || field;
        field.classList.remove('field-flash');
        group.classList.remove('field-shake');
        void group.offsetWidth;
        field.classList.add('field-flash');
        group.classList.add('field-shake');
    }

    document.addEventListener('invalid', event => {
        const field = event.target;
        if (!field.matches('textarea, input:not([type=checkbox]):not([type=radio])')) return;
        if (!field.closest('.input-group') && !['text', 'email', 'password', 'tel', 'url'].includes(field.type)) return;
        event.preventDefault();
        if (field.form?.querySelector('input:invalid, textarea:invalid') === field) {
            field.focus({ preventScroll: true });
            field.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' });
        }
        window.inputErrors.show(field);
        animate(field);
    }, true);

    document.addEventListener('animationend', event => {
        if (event.animationName === 'field-shake' || event.animationName === 'input-nudge') {
            event.target.classList.remove('field-shake');
        }
        if (event.animationName === 'field-flash') event.target.classList.remove('field-flash');
    });

    const error = document.querySelector('[data-login-error]');
    if (error) {
        const username = document.getElementById('username');
        const password = document.getElementById('password');
        error.hidden = true;
        password.focus({ preventScroll: true });
        window.inputErrors.show(password, error.textContent.trim());
        animate(username);
        animate(password);
    }
})();
