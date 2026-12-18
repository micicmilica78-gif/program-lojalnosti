# Architecture

## V2.5 in-memory demo

The original Flask app registers the program routes through `workspace.install`. The login session holds the demo username and an opaque workspace reference. A bounded collection of per-login workspaces lives in one Python process. Request locking and copy-on-write form processing protect the demo from overlapping updates. There is no database or production API.

- `loyalty.py` implements grants, origin allocations, debt, orders, stock, returns, tiers, service messages, reviews and digital cards.
- `demo_fixtures.py` contains the illustrative input records and the `create_demo` factory. The online price list is identified by PL-002.
- `demo_data.py` constructs linked sample members, receipts and stock from the existing catalog and transaction fixtures.
- `workspace.py` manages program routes, login-scoped state, form retries and the QR response. `demo_access.py` limits simulated role actions.
- `program_actions.py` dispatches authorized submissions to checkout, order, membership, review and administration handlers. It operates on the copy passed by `workspace.render_work`.
- `program_reports.py` derives financial, membership, reconciliation, stock and aggregate export views. Existing Jinja reports receive data from the same demo.
- `templates/program/`, `static/css/program/program.css` and `static/js/program/program.js` implement the program screens. The shared sidebar supports a compact menu on narrow screens.

See [V2.5 acceptance and limits](ACCEPTANCE_V2_5.md).

## Routes and shared navigation

`app.py` owns the six module entry redirects, page-specific views and `MODULES`. `PAGE_LINKS` and `workspace.PAGES` populate a single `program_links` lookup for the sidebar. The 73 primary destinations include 32 shared program screens. Twenty secondary screens remain available directly. Seven historical GET addresses redirect via `workspace.OLD_LINKS`.

| Previous destination | Current destination |
| --- | --- |
| Feedback | Reviews |
| Memberships | Customer Directory with account and level filters |
| Membership Levels in Customers | Membership Levels in Settings |
| Points & Rewards | Points Management |
| QR Codes | Customer Profiles for revocation, Member Portal for the member card |
| Orders overview | All Orders |
| Activity Log in Reports | Audit Log with critical event filtering |

Welcome remains the entry point after login. Reports opens Sales Summary. The dashboard and demo clock are under Program Overview. The financial transaction charts link to matching payment records. Customer Acquisition and Membership Growth retain distinct metrics.

## Ownership and state

- The demo sales system supplies prices, stock, receipts, orders and payment outcomes. Inventory and retail discount forms simulate that side of the exchange. Inventory Associate is limited to stock actions.
- Each physical branch has an inventory dictionary keyed by SKU. The `stock` property provides the main branch for older callers. Checkout, reward holds, returns and adjustments use the order's location. Online Store and Mobile are channels.
- The member view shows a personal history. The demo login can also explore administrative screens. Employee identifiers and role checks simulate independent decisions without authenticating individuals.
- The server calculates the quote again before confirming a purchase. A released reservation requires a new quote and consent for point use. A fresh estimate can restore two product lines and one reward type. Any additional reward types require a new selection before packing.
- Shared program state survives a page refresh during the login. Some independent catalog and settings editors use page-local JavaScript arrays. Demo actions never persist business records on disk or in browser storage.

### Form lifecycle

1. `current()` loads the workspace and advances its clock once per request. Each process keeps at most 48 workspaces, evicting the least recently used entry when full.
2. `render_work` checks the member and store, copies the workspace, checks the operator and handles previously submitted event IDs. A repeat with different details raises an alarm.
3. An accepted action replaces the workspace in memory. On a validation error the original stays in place. `_retain_failed_attempt` carries over alarms and accepted QR scans to prevent reuse of an accepted scan after a cart error.
4. Reset rebuilds the demo. Sign-out discards the workspace. These boundaries and the isolation tests are the reference for any later change to storage.

## Front end

`templates/components/sidebar.html`, `static/js/core/sidebar.js` and `static/js/core/modal_scroll_lock.js` provide navigation, search, mobile access and the page scroll lock behind open dialogs. Program views share `templates/program/base.html`, core components, Item Library sizing tokens, `static/css/program/program.css` and `static/js/program/program.js`. Existing reports, staff and settings screens retain their own page layouts. Calendar values use Belgrade time.

The report and settings families each inherit their own `layout.html`. The base of each section supplies the page attributes, data and scripts. In `templates/components/`, `layout_styles.html` sets the layout, sidebar and round-button CSS order. `sidebar_scripts.html` pairs navigation with scroll locking. `field_scripts.html` loads custom selects before validation feedback. The native dialog controls are explicitly enabled by the Device Management and Integrations scripts.

## Folder layout

Files are grouped by sidebar module. Python modules stay at the project root.

```
app.py, workspace.py, loyalty.py, demo_access.py, program_actions.py, program_reports.py
demo_fixtures.py, demo_data.py
templates/
  auth/                 login, forgot password, welcome
  components/           sidebar and shared stylesheet and script includes
  program/              shared V2.5 program screens (base + includes)
  modules/
    items/              Item Library, Categories, Inventory, Discounts and the hidden catalog pages
    payments/           All Transactions, Transaction Details, finance/ (Invoices, Payment Methods, Disputes)
    reports/            layout.html, section bases and individual report pages
    settings/           layout.html, account_settings/, store_management/, device_management/, integrations/
    staff/              staff pages and base
  _unused/              old templates that no route renders (kept for reference)
static/
  css/ and js/
    core/               shared by many pages (see below)
    auth/ items/ payments/ program/ reports/ settings/ staff/   page styles and scripts by module
  css/_unused/          stylesheet that no page loads (kept for reference)
docs/                   architecture, design system, acceptance, roadmap, changelog, logs
tests/                  unittest suite (66 tests)
output/pdf/             V2.5 specification PDF and screen map
```

### Shared files (`core/`)

| File | Role | Loaded by |
| --- | --- | --- |
| `css/core/layout.css` | App shell: page base, sidebar structure, search dialog, main content area | every page with the sidebar |
| `css/core/sidebar_theme.css` | Redesign of the sidebar and search dialog (blue glass, glossy buttons) | directly after `layout.css` |
| `css/core/round_buttons.css` | Flat macOS-style look for every round icon button (back, close, collapse, week arrows, map zoom, dropdown chevrons, sidebar chevrons); uses `!important` | directly after `sidebar_theme.css` |
| `css/core/components.css` | Page header, breadcrumb, buttons | most module pages |
| `css/core/items_standard.css` | Item Library sizing tokens (tables, KPI cards, filters) | most module pages |
| `css/core/shared_theme.css` | Redesign layer shared by Items, Payments, Customers, Staff, Settings, Reports and the hidden pages (glass cards, dialogs, dropdowns, charts, compact tables) | last stylesheet of those pages |
| `img/sidebar/`, `img/categories/` | Icons for the top-level sidebar sections (mapped by name in `components/sidebar.html`) and for the Categories page (mapped by name in `js/items/categories.js`; other categories keep their emoji) | sidebar on every module page; Categories page |
| `css/core/auth_controls.css` | Sign-in controls shared by Login, Forgot password and Welcome | auth pages |
| `js/core/sidebar.js` | Sidebar navigation, search, mobile menu, animated sub-menus | every page with the sidebar |
| `js/core/modal_scroll_lock.js` | Locks page scroll while a dialog or overlay is open | directly after `sidebar.js` |
| `js/core/utils.js` | Escaping, RSD formatting, text updates and native dialog controls | interactive Items pages, Payments, Reports, Device Management and Integrations |
| `js/core/glass_select.js` | Themed dropdowns over native selects | themed pages |
| `js/core/field_feedback.js` | Red fade and shake on invalid fields | themed pages |
| `js/core/chart_theme.js` | Chart colors and curves on report pages | report bases |

### Base styles and theme layers

The redesign is kept apart from the original page styles. A page loads its base stylesheet first and its theme file right after it, so the cascade order is the same as when both were in one file:

- `css/auth/login.css` → `css/auth/auth_theme.css` (part shared by Login and Forgot password) → `css/auth/login_theme.css`
- `css/auth/forgot_password.css` → `css/auth/auth_theme.css` → `css/auth/forgot_password_theme.css`
- `css/auth/welcome_page.css` → `css/auth/welcome_page_theme.css`
- `css/items/item_library.css` → `css/items/item_library_theme.css` (wherever `item_library.css` is loaded)
- `css/items/categories.css` → `css/items/categories_theme.css`
- `css/core/layout.css` → `css/core/sidebar_theme.css`

When changing only the look of a page, edit its `*_theme.css` file (or `core/shared_theme.css` for the shared modules). Keep new link tags in the same order, because later files override earlier ones.
