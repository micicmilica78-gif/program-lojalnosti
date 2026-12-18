# Changelog

## 2026-12-17

- Separated fixtures and form handlers from page routing and workspace management. Shared template layouts, common asset includes, repeated theme values and JavaScript helpers. Added regression tests for template compilation, asset dependencies and workspace isolation. Demo routes, storage lifetime and business rules remain unchanged.

- Reorganized files and folders without changing code behavior or the look of any page. Styles, scripts and templates are grouped by module; shared files are in core/. Redesign blocks that had been appended to the end of files moved verbatim into their own theme files (sidebar, auth, Item Library, Categories); the modal scroll lock moved out of sidebar.js into js/core/modal_scroll_lock.js. items_theme.css is now core/shared_theme.css. Unused templates and modules.css moved to _unused/ folders. Documentation moved to docs/. A full backup of the previous state is in _backups/.
- Small cleanup with no change in behavior or look: removed unused imports and an unreachable render in app.py (module_page.html moved to templates/_unused/), renamed a loop variable that shadowed Flask's g in workspace.py, removed leftover console.log calls in item_library.js and categories.js.
- Added icons to the top-level sidebar sections (not to sub-menu links) and to the category cards and category details on the Categories page. Icon files are in static/img/sidebar/ and static/img/categories/.

## 2026-12-16

- Updated V2.5 approval, hold review, message retry, member history and student verification flows.
- Added per-branch stock and cashier assignment, an independent shipping basis and a configurable warranty rule.
- Reorganized the six modules, preserved legacy links and separated analytical charts from operational records.
- Standardized the shared program views and refined checkout, pickup, catalog, promotion, launch and oversight forms.
- Separated the RSD 10,000 Bluetooth speaker example from the cleaning kit reward. Archived 24 obsolete templates and seven unused assets after checking references and the source snapshot.
- Updated regression coverage and the local demo guide.

## 2026-12-10
- Established a local Git baseline for the audited project.
- Added project instructions, setup notes, roadmap, design guidance, architecture notes, dependency declaration, and Git ignore rules.
- Recorded the previously completed first shared UI refactor in REFACTOR_NOTES.md.
- Consolidated HTML escaping across all seven interactive Items pages using AppUtils.
- Added the Inventory page with in-memory stock adjustments, stock status filters, and demo activity history.
- Aligned the Galaxy S25 Ultra product stock with the sum of its demo variant stocks.
- Owner manually verified the Inventory page and confirmed it works and looks good.
- Added Price Lists with fixed per-SKU overrides, sales-context labels, and a single active default list.
- Reworked Price Lists so the saved-list selector spans the page above the selected list details and item table.
- Standardized Items KPI-card hover, table typography and cell spacing, section headings, and search/filter sizing around the Item Library baseline.
- Restored the Product Variants header layout so Add Variant aligns at the upper right, and added hover feedback to Inventory summary cells.
- Changed Inventory summary metrics into four separate KPI cards matching the Item Library layout and hover treatment.
