const businessCard = document.getElementById('businessCard');
const businessToggle = document.getElementById('businessToggle');
const businessInformation = document.getElementById('businessInformation');
const businessCollapse = document.getElementById('businessCollapse');

const navigationGroups = Array.from(
    document.querySelectorAll('.navigation-section')
).map(section => ({
    details: section.querySelector('details'),
    summary: section.querySelector('summary'),
    links: Array.from(section.querySelectorAll('.nav-link'))
}));

const searchTrigger = document.getElementById('settingsSearch');
const searchDialog = document.getElementById('sidebarSearchDialog');
const searchInput = document.getElementById('sidebarSearchInput');
const searchInputWrap = document.getElementById('searchInputWrap');
const searchPlaceholder = document.getElementById('searchAnimatedPlaceholder');
const searchCategoryContainer = document.getElementById('sidebarSearchCategories');
const searchResults = document.getElementById('sidebarSearchResults');
const closeSearchButton = document.getElementById('closeSidebarSearch');
const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function setBusinessExpanded(isExpanded) {
    if (!businessCard || !businessToggle || !businessInformation) {
        return;
    }

    businessCard.classList.toggle('is-open', isExpanded);
    businessToggle.setAttribute('aria-expanded', String(isExpanded));
    businessInformation.setAttribute('aria-hidden', String(!isExpanded));
    businessInformation.inert = !isExpanded;

    if (!isExpanded) {
        businessToggle.focus({ preventScroll: true });
    }
}

if (businessToggle) {
    businessToggle.addEventListener('click', () => {
        const isExpanded = businessToggle.getAttribute('aria-expanded') === 'true';
        setBusinessExpanded(!isExpanded);
    });
}

if (businessCollapse) {
    businessCollapse.addEventListener('click', () => setBusinessExpanded(false));
}

const navigationCategoryNames = navigationGroups
    .map(group => group.summary?.textContent.trim())
    .filter(Boolean);

let placeholderIndex = 0;
let placeholderInterval = null;
let placeholderTransitionTimeout = null;
let dialogCloseTimeout = null;

function updateAnimatedPlaceholder(categoryName, shouldAnimate = true) {
    if (!searchPlaceholder || !categoryName) {
        return;
    }

    window.clearTimeout(placeholderTransitionTimeout);

    if (!shouldAnimate) {
        searchPlaceholder.textContent = `Search ${categoryName}`;
        searchPlaceholder.classList.remove('is-changing');
        return;
    }

    searchPlaceholder.classList.add('is-changing');
    placeholderTransitionTimeout = window.setTimeout(() => {
        searchPlaceholder.textContent = `Search ${categoryName}`;
        window.requestAnimationFrame(() => {
            searchPlaceholder.classList.remove('is-changing');
        });
    }, 180);
}

function startPlaceholderAnimation() {
    window.clearInterval(placeholderInterval);

    if (prefersReducedMotion || navigationCategoryNames.length < 2) {
        return;
    }

    placeholderInterval = window.setInterval(() => {
        if (searchInput.value.trim()) {
            return;
        }

        placeholderIndex = (placeholderIndex + 1) % navigationCategoryNames.length;
        updateAnimatedPlaceholder(navigationCategoryNames[placeholderIndex]);
    }, 2400);
}

function stopPlaceholderAnimation() {
    window.clearInterval(placeholderInterval);
    window.clearTimeout(placeholderTransitionTimeout);
    placeholderInterval = null;
    placeholderTransitionTimeout = null;
}

function closeSearchDialog(restoreFocus = true, afterClose = null) {
    if (!searchDialog?.open) {
        return;
    }

    stopPlaceholderAnimation();
    searchDialog.classList.remove('is-visible');
    window.clearTimeout(dialogCloseTimeout);

    dialogCloseTimeout = window.setTimeout(() => {
        if (searchDialog.open) {
            searchDialog.close();
        }

        if (restoreFocus) {
            searchTrigger?.focus({ preventScroll: true });
        }

        if (typeof afterClose === 'function') {
            afterClose();
        }
    }, 220);
}

function openSearchDialog() {
    if (!searchDialog || searchDialog.open) {
        return;
    }

    searchInput.value = '';
    placeholderIndex = 0;
    updateAnimatedPlaceholder(navigationCategoryNames[placeholderIndex] || 'Navigation');
    renderSearchCategories('');
    renderSearchResults('');
    searchInputWrap.classList.remove('has-query');

    searchDialog.showModal();
    window.requestAnimationFrame(() => searchDialog.classList.add('is-visible'));
    searchInput.focus({ preventScroll: true });
    startPlaceholderAnimation();
}

function renderSearchCategories(query) {
    if (!searchCategoryContainer) {
        return;
    }

    searchCategoryContainer.replaceChildren();
    const normalizedQuery = query.toLocaleLowerCase();

    navigationGroups.forEach(group => {
        const categoryName = group.summary?.textContent.trim();

        if (!categoryName) {
            return;
        }

        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'search-category-chip';
        chip.textContent = categoryName;
        chip.classList.toggle(
            'is-selected',
            normalizedQuery === categoryName.toLocaleLowerCase()
        );
        chip.setAttribute('aria-pressed', String(chip.classList.contains('is-selected')));
        chip.addEventListener('click', () => {
            // A second click on the selected category clears it.
            searchInput.value = chip.classList.contains('is-selected') ? '' : categoryName;
            updateSearchResults();
            searchInput.focus({ preventScroll: true });
        });

        searchCategoryContainer.append(chip);
    });
}

function createSearchAction(label, className, onSelect, iconSrc) {
    const action = document.createElement('button');
    action.type = 'button';
    action.className = `search-result-action ${className}`.trim();

    if (iconSrc) {
        // Section icon in front of the suggestion name.
        const icon = document.createElement('img');
        icon.className = 'search-result-icon';
        icon.src = iconSrc;
        icon.alt = '';
        const text = document.createElement('span');
        text.className = 'search-result-label';
        text.textContent = label;
        action.classList.add('has-icon');
        action.append(icon, text);
    } else {
        action.textContent = label;
    }

    action.addEventListener('click', onSelect);
    return action;
}

function renderSearchResults(query) {
    if (!searchResults) {
        return;
    }

    searchResults.replaceChildren();
    const normalizedQuery = query.toLocaleLowerCase().trim();

    if (!normalizedQuery) {
        return;
    }

    let hasResults = false;

    navigationGroups.forEach(group => {
        const categoryName = group.summary?.textContent.trim() || '';
        const categoryMatches = categoryName.toLocaleLowerCase().includes(normalizedQuery);
        const sectionIcon = group.summary?.querySelector('.nav-section-icon')?.getAttribute('src') || '';
        const matchingLinks = group.links.filter(link =>
            categoryMatches || link.textContent.trim().toLocaleLowerCase().includes(normalizedQuery)
        );

        if (!categoryMatches && matchingLinks.length === 0) {
            return;
        }

        hasResults = true;
        const resultGroup = document.createElement('section');
        resultGroup.className = 'search-result-group';

        const heading = document.createElement('p');
        heading.className = 'search-result-heading';
        heading.textContent = categoryName;
        resultGroup.append(heading);

        if (categoryMatches) {
            resultGroup.append(createSearchAction(
                categoryName,
                'search-result-category',
                () => {
                    group.details.open = true;
                    closeSearchDialog(false, () => {
                        group.summary.focus({ preventScroll: true });
                        group.summary.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                    });
                },
                sectionIcon
            ));
        }

        matchingLinks.forEach(link => {
            const itemName = link.textContent.trim();
            resultGroup.append(createSearchAction(itemName, 'search-result-item', () => {
                closeSearchDialog(false, () => link.click());
            }));
        });

        searchResults.append(resultGroup);
    });

    if (!hasResults) {
        const emptyState = document.createElement('p');
        emptyState.className = 'search-empty-state';
        emptyState.textContent = 'No matching pages found.';
        searchResults.append(emptyState);
    }
}

function updateSearchResults() {
    const query = searchInput.value.trim();
    searchInputWrap.classList.toggle('has-query', Boolean(query));
    renderSearchCategories(query);
    renderSearchResults(query);
}

if (searchTrigger && searchDialog && searchInput) {
    searchTrigger.addEventListener('click', openSearchDialog);
    searchInput.addEventListener('input', updateSearchResults);
    closeSearchButton?.addEventListener('click', () => closeSearchDialog());

    searchDialog.addEventListener('click', event => {
        if (event.target === searchDialog) {
            closeSearchDialog();
        }
    });

    searchDialog.addEventListener('cancel', event => {
        event.preventDefault();
        closeSearchDialog();
    });
}

navigationGroups.forEach(group => {
    group.links.forEach(link => {
        link.addEventListener('click', function (event) {
            if (this.getAttribute('href') !== '#') {
                return;
            }

            event.preventDefault();
            document.querySelectorAll('.nav-link.active').forEach(activeLink => {
                activeLink.classList.remove('active');
            });
            this.classList.add('active');
        });
    });
});

// Keep module navigation reachable without reserving a desktop column on narrow screens.
const mobileMenuButton = document.querySelector('.mobile-menu-toggle');
if (mobileMenuButton) {
    const sidebar = mobileMenuButton.closest('.sidebar');
    const breakpoint = window.matchMedia('(max-width: 850px)');
    const main = document.querySelector('.app-layout > main');
    function setMobileMenu(open) {
        mobileMenuButton.setAttribute('aria-expanded', String(open));
        mobileMenuButton.textContent = open ? 'Close' : 'Menu';
        sidebar.classList.toggle('menu-expanded', open);
        if (main) main.inert = open;
    }
    mobileMenuButton.addEventListener('click', () => {
        setMobileMenu(!sidebar.classList.contains('menu-expanded'));
    });
    sidebar.addEventListener('keydown', event => {
        if (event.key === 'Escape' && sidebar.classList.contains('menu-expanded') && !searchDialog?.open) {
            setMobileMenu(false);
            mobileMenuButton.focus();
        }
    });
    breakpoint.addEventListener('change', () => setMobileMenu(false));
    window.addEventListener('pageshow', () => setMobileMenu(false));
}


// Animated open and close of sidebar sub-menus. Only one sub-menu stays open at a time.
(function animateSidebarSections() {
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const duration = 340;
    const easing = 'cubic-bezier(0.22, 1, 0.36, 1)';
    const sections = [];

    function canAnimate(panel) {
        return !reduceMotion.matches && typeof panel.animate === 'function';
    }

    document.querySelectorAll('.sidebar .navigation-section details').forEach(details => {
        const summary = details.querySelector('summary');
        const panel = details.querySelector('.sub-navigation');
        if (!summary || !panel) {
            return;
        }
        const section = { details, animation: null };

        function finish(isOpen) {
            section.animation = null;
            details.open = isOpen;
            details.classList.remove('is-closing');
            panel.style.height = '';
            panel.style.overflow = '';
        }

        function run(from, to, isOpen) {
            if (section.animation) {
                section.animation.cancel();
            }
            panel.style.overflow = 'hidden';
            section.animation = panel.animate(
                [{ height: from + 'px', opacity: from ? 1 : 0 }, { height: to + 'px', opacity: isOpen ? 1 : 0 }],
                { duration, easing }
            );
            section.animation.onfinish = () => finish(isOpen);
        }

        section.isOpen = () => details.open && !details.classList.contains('is-closing');

        section.close = () => {
            if (!section.isOpen()) {
                return;
            }
            if (!canAnimate(panel)) {
                details.open = false;
                return;
            }
            details.classList.add('is-closing');
            run(panel.offsetHeight, 0, false);
        };

        section.open = () => {
            sections.forEach(other => other !== section && other.close());
            if (section.isOpen()) {
                return;
            }
            if (!canAnimate(panel)) {
                details.open = true;
                return;
            }
            // A closed <details> can still report its old height, so start from 0 then.
            const start = details.open ? panel.offsetHeight : 0;
            details.classList.remove('is-closing');
            details.open = true;
            run(start, panel.scrollHeight, true);
        };

        summary.addEventListener('click', event => {
            event.preventDefault();
            if (section.isOpen()) {
                section.close();
            } else {
                section.open();
            }
        });

        // Sub-menus opened from search also close the others.
        details.addEventListener('toggle', () => {
            if (details.open && !details.classList.contains('is-closing')) {
                sections.forEach(other => other !== section && other.close());
            }
        });

        sections.push(section);
    });
})();

