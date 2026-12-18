# Shared UI refactor — phase 1

Historical notes from the first UI pass. See [Architecture](ARCHITECTURE.md#folder-layout) for current module paths and the [implementation log](IMPLEMENTATION_PROGRESS.md) for the pre-database review.

## Added
- `static/css/core/components.css`: common page header, breadcrumb and buttons moved verbatim from `item_library.css`.
- `static/js/core/utils.js`: shared `escapeHTML` utility.

## Updated
- `static/css/item_library.css`: removed only the moved shared CSS rules.
- `static/js/item_library.js` and `static/js/categories.js`: use the shared escaping utility.
- `templates/modules/item_library.html` and `templates/modules/categories.html`: load shared CSS and JS before page-specific code.

No Flask routes, demo data, modal logic, filtering, CRUD or other modules were changed. Existing category and product prices retain their different formats.

## Manual browser checks
1. Log in and open Item Library and Categories; confirm the original header/button styles.
2. Search, filter, create, edit, view and delete in Item Library.
3. Search, filter, sort, toggle grid/list, open details, create, rename and delete categories.
4. Check both modal close buttons, backdrop click and Escape behavior.
5. Check browser console for JavaScript errors.

This is a deliberately small first step, not a complete CSS/JS refactor. Changes remain in browser memory until database integration.


## Shared frontend refactor — phase 2

### Updated
- static/js/core/utils.js is now loaded by all seven interactive Items pages.
- brands.js, product_variants.js, units.js, modifiers.js, and custom_attributes.js now use AppUtils.escapeHTML instead of local copies.
- Updated the affected templates to load the shared utility before page-specific JavaScript.

The change consolidates identical escaping behavior without changing page markup, routes, demo data, or CRUD behavior. No database, persistence, or external dependency was added.

### Checks
- Parse each external JavaScript file with node --check.
- Check shared escaping behavior for text and attribute-special characters.
- Render all existing Flask routes with a logged-in demo session.
- Browser visual checks remain desirable when a local server can run in the environment.

## Inventory page — owner verification
- The owner manually reviewed the Inventory page and confirmed that it works and looks good.
