# Architecture

## MariaDB release

- app.py owns module navigation and page views. workspace.py installs shared business forms and seven legacy redirects. account_auth.py authenticates administrators and members against MariaDB and delegates employee sign-in to staff_accounts.py.
- Both interfaces use a SQLAlchemy ORM session per business transaction. `models.py` maps the tables and read-only views separately. Relationships represent the foreign keys, including composite keys for versioned offers. The original DDL remains the source of truth for schema creation and upgrades.
- `orm.py` selects mapped attributes for dictionary-based domain objects and templates. Single inserts flush ORM objects to obtain generated IDs. Bulk operations use mapped classes, including MariaDB upserts on unique keys. The schema installer and independent foreign key audit run administrative SQL on SQLAlchemy connections.
- The first program access in a request locks row 1 of `program_settings` with `FOR UPDATE`, loads a Program through loyalty_service.py, applies scheduled checks in Belgrade time and exposes the request object as demo for template compatibility.
- The dispatcher checks the workflow role, request identifier and input. It applies changes to a copy. On a business error only the allowed scan and alarm records are retained. Valid results are saved together in a single transaction. Failed requests roll back. Repeated submissions with matching identifiers reuse the original result.
- loyalty.py owns V2.5 rules. program_actions.py handles commands. program_reports.py supplies analyses. catalog.py and settings_service.py handle catalog and account forms. ProgramStore coordinates the membership, sales, offers and operations repositories in one transaction. records.py provides row helpers and relational_sections.py handles tiers and refunds. See the [schema guide](DATABASE_MODEL.md). See [database setup](../database/README.md).
- Tests use their own builder and isolated per-client state in tests/fixtures and tests/support.py. The opt-in database suite exercises real Flask authentication and MariaDB transactions. No runtime fixture loading occurs.
- Shared visual assets remain under static/css/core and static/js/core. Module-specific files live under templates/modules, static/css and static/js. Shared loyalty templates live under templates/program.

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
| `js/core/utils.js` | Escaping, RSD formatting, text updates and native dialog controls | interactive Items pages, Payments, Reports and Integrations |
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
