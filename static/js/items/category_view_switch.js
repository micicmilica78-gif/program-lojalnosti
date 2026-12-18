// Animated switch between the card grid and the list on the Categories page.
// The original view buttons still do the switching; this only animates it.
(function () {
    const container = document.getElementById('categoriesContainer');
    const buttons = [
        document.getElementById('gridViewButton'),
        document.getElementById('listViewButton')
    ].filter(Boolean);

    if (!container || !buttons.length) {
        return;
    }

    let replaying = false;

    function nameCards() {
        container.querySelectorAll('.category-card').forEach((card, index) => {
            const id = (card.dataset.id || String(index)).replace(/[^a-zA-Z0-9_-]/g, '');
            card.style.viewTransitionName = 'category-' + id;
        });
    }

    function clearNames() {
        container.querySelectorAll('.category-card').forEach(card => {
            card.style.viewTransitionName = '';
        });
    }

    function switchView(button) {
        replaying = true;
        button.click();
        replaying = false;
    }

    buttons.forEach(button => {
        button.addEventListener('click', event => {
            if (replaying || button.classList.contains('active')) {
                return;
            }
            if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
                return;
            }

            event.stopImmediatePropagation();

            if (typeof document.startViewTransition === 'function') {
                // Each card glides from its grid spot to its list row (and back).
                nameCards();
                const transition = document.startViewTransition(() => {
                    switchView(button);
                    nameCards();
                });
                transition.finished.finally(clearNames);
            } else {
                // Older browsers: cards fade and slide in.
                switchView(button);
                container.classList.remove('view-swap');
                void container.offsetWidth;
                container.classList.add('view-swap');
            }
        }, true);
    });

    container.addEventListener('animationend', event => {
        if (event.target === container.lastElementChild) {
            container.classList.remove('view-swap');
        }
    });
})();
