// Visual feedback for the sign-in and support forms: a missing or wrong field
// gets a red border that slowly fades and a short shake. The browser's own
// "Please fill out this field" message is not shown.
(function () {
    function restart(element, className) {
        element.classList.remove(className);
        void element.offsetWidth; // restart the animation on every attempt
        element.classList.add(className);
    }

    document.addEventListener('invalid', event => {
        const field = event.target;
        if (!field.matches('input, textarea')) {
            return;
        }
        event.preventDefault();
        if (field.form?.querySelector('input:invalid, textarea:invalid') === field) {
            field.focus({ preventScroll: true });
            field.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' });
        }
        restart(field, 'field-flash');
        restart(field.closest('.input-group') || field, 'field-shake');
    }, true);

    document.addEventListener('animationend', event => {
        if (event.animationName === 'field-shake') {
            event.target.classList.remove('field-shake');
        }
        if (event.animationName === 'field-flash') {
            event.target.classList.remove('field-flash');
        }
    });
})();
