# ISPL V2.5 implementation

Current checkpoint is at the end. See [scenario coverage and walkthroughs](ACCEPTANCE_V2_5.md). The earlier handoff and remaining-work lists below are historical.

Approved scope: continuous work across the existing Flask demo. No persistence or live services. Reference: output/pdf/ISPL_V2.5_pregled.pdf and ISPL_V2.5_mapa_ekrana.md. Existing worktree includes pre-existing uncommitted changes.

## Checkpoints
- Baseline reviewed. Next: shared rules, member ledger and sales simulation, then settings, members, checkout, orders, catalog, benefits, support, reporting, validation.
- Runtime: /opt/anaconda3/bin/python (Flask 3.1.3). Use the original demo sign-in.

## Account usage
UTC | 5h used | Weekly used | Milestone
---|---|---|---
2026-12-15 22:15:31 UTC | 63% | 12%
2026-12-15 22:22:16 UTC | 76% | 14% | Shared rule engine, sample members and transaction reconstruction in place. Integrating server-rendered screens and forms.
2026-12-15 22:26:03 UTC | 82% | 15% | Settings and member workflows added. Initial render checks passed through Notifications. Next: checkout, orders and program administration.
2026-12-15 22:29:54 UTC | 90% | 17% | Checkout, orders and administration added. Initial GET route checks passed. Next: reporting, workflow tests and UI verification.
2026-12-15 22:31:52 UTC | 94% | 17% | Signed QR cards and package installed. Ledger metrics, grant ages, audit events, report links and mobile checkout integrated. Testing workflows.
2026-12-15 22:33:36 UTC | 97% | 18% | 9 unittest methods passed including 104 GET routes, POS payment, QR retry, stock and point holds, returns, debt, early access. Chrome POS reached Settled. Mobile dashboard overflow under review.

## Historical handoff before the 16 December continuation

- Work on the existing files directly. No destructive git operations. The owner approved all V2.5 demo adaptations without per-page approval. Preserve demo login, English UI and Serbian Latin replies, no database or web storage. Original source is /Users/boza/Downloads/Informacioni_sistem_programa_lojalnosti_Retail_elektronike_V2.5.pdf. Earlier screen map under output/pdf documents the **pre-change** state. Temporary extracted pages in /private/tmp/loyalty-v25.uWHl78, if still available.
- Run /opt/anaconda3/bin/python -m unittest discover -s tests and /opt/anaconda3/bin/python app.py. Dependencies in requirements.txt including qrcode 8.2 installed locally. Entry after login /module/reports/dashboard. Fixed start date 2026-12-15. Use LM-018 for POS demo, LM-035 for Special Tier, LM-040 temporary, LM-042 for staff block. Dashboard can advance or reset the demo. State lives in a bounded process-local workspace per login. Demo identity and approval labels simulate roles only.
- Main files app.py, loyalty.py (calculation, allocations, order state, QR, alerts, reviews, reports), demo_data.py (seed), workspace.py (routes, isolated form processing), templates/program/{base,members,rules,checkout,orders,admin}.html, static/css/program.css, static/js/program.js, welcome, sidebar, existing payment, report, discount and kiosk files, requirements.txt, tests/test_program.py. Earlier untracked files and edits predate this work and must be preserved.
- Confirmed Chrome POS using simulated scan, consent, payment, order ORD-D0011 settled at RSD 5,000. Desktop sampled dashboard, portal, profiles, loyalty overview, outstanding points, activity log and POS. Mobile 390 px cart, portal, dashboard and directory now all have zero horizontal page overflow. Temporary verification server stopped. Node syntax checked six scripts. Nine tests passing after formatting. These do not certify all 41 PDF scenarios.

### Next work in priority order
1. Build an acceptance matrix from PDF pages 24–25, extend tests for the remaining cases and compare business clauses 2–13. Check temporary activation, review approval timing, expiry while held, COD and split orders, consent changes, gift and shipping recalculation, debt recovery on verified re-registration, account merge, spending alerts and all timing boundaries. Verify rate and rule versioning, campaign caps/alerts, approval authority and finance assumptions. Exercise forms in browser beyond POS, check retained page features and links.
2. Integrate remaining legacy displays, especially inventory edits vs Stock Reservations, promotion previews vs Promotions, staff permission matrix, fiscal records and reconciliation, integrations and reports (acquisition, growth, active members, chart filters, refunds and net sales). Inspect dormant templates and scripts for obsolete rules. Keep external systems simulated. Finish documentation and update this file. No production services, auth or storage.
3. Check account usage before continuing and after milestones. Baseline 63% 5h and 12% weekly. Do not assume all account usage is from this task.
2026-12-15 22:34:16 UTC | 98% | 18% | Mobile fix verified on all four sampled pages. Test suite and JS checks passed. Resume instructions saved above.
2026-12-15 22:34:41 UTC | 98% | 18% | 14 tests passing, including additional expiry during holds, activation of delivered units only, service vs promotional consent, partial cancellation and birthday idempotency. README updated. Continue with uncovered acceptance cases and legacy screen integration.

## V2.5 continuation

UTC | 5h used | Weekly used | Milestone
---|---|---|---
2026-12-16 07:16:18 UTC | 8% | 19% | Resumed from 14 passing tests. Re-read owner PDF and checked the current workspace.
2026-12-16 07:18:49 UTC | 14% | 20% | Fixed allocation, held grant expiry, review timing and cancellation totals. Added finance and sync checks. Original 14 regression tests pass.
2026-12-16 07:23:11 UTC | 22% | 22% | Linked Inventory to the shared stock ledger and wired operator, approval, consent, incident, budget and recovery forms. Regression suite passes. Next: analytics, acceptance tests and browser review.
2026-12-16 07:26:25 UTC | 30% | 23% | Customer growth charts, member distribution, per-unit refunds, reconciliation, shared retail prices and integration links added. Next verify acceptance cases and live forms.
2026-12-16 07:29:05 UTC | 36% | 24% | 34 tests pass including concurrent checkouts. Chrome passed tablet + case, approval, stock, discount and finance flows. Mobile overflow on three legacy report screens requires corrections.
2026-12-16 07:34:01 UTC | 46% | 25% | Restored module titles, suppressed repeat checkout mutations, added linked replacements and receipt reconnection. 34 tests pass.
2026-12-16 07:37:38 UTC | 53% | 26% | 12 mobile samples have no horizontal overflow at 390px. Added member KPIs, retained original grants on merges, and added aggregate exports. 41 test methods including recovery, budget, student, replacement, role and merge cases.
2026-12-16 07:41:44 UTC | 62% | 28% | Expanded catalog and campaign eligibility. Added a single explicit, unselected spending choice at payment. Running Chrome checks across all static module pages.
2026-12-16 07:46:01 UTC | 74% | 30% | All 100 module pages opened with navigation and content at 1350px and 390px. Found and corrected overflow in legacy table wrappers. Threshold and birthday simulations now require independent approval. Retesting after formatting.
2026-12-16 07:47:56 UTC | 79% | 31% | 46 tests passed. Chrome verified all 100 module routes at 1350 and 390 pixels, no blank content, missing program titles, horizontal page overflow or uncaught page errors. POS and linked replacement, mobile navigation and search, export, cart, review, retail and budget flows passed.
2026-12-16 07:49:31 UTC | 82% | 31% | Added the acceptance index. Verified all 41 rows reference existing checks. JavaScript syntax checks and git diff --check passed. Temporary verification server stopped.

## Current checkpoint · 16 December 2026

The V2.5 demo is ready for owner review. Start with [the acceptance guide](ACCEPTANCE_V2_5.md) and the current README. No database, external APIs, real payment processing, durable storage or production authentication. Existing demo login retained. No commit or publication.

- The two test modules contain 46 passing test methods. The static route smoke test covers 104 paths, excluding logout and parameterized rules. All 41 acceptance rows have corresponding checks. The named method list in the guide was checked against the test sources.
- Local Chrome visited 100 module routes at widths 1,350 and 390. No missing program titles, blank main areas, horizontal page overflow or uncaught page errors in that run. Wide tables keep their own scroll area. Tested mobile menu and search, guest and member checkout, POS spending, linked replacement, tablet and compatible reward, review approval, inventory adjustment, discount draft and approval, finance simulation and approval, aggregate download. Local test scripts and screenshots were kept outside the project. Servers were stopped.
- Main changes span app.py, loyalty.py, workspace.py, demo_data.py, program_reports.py, demo_access.py, tests/, templates/program/, static/css/program.css, static/js/program.js and shared navigation. Integration changes touch the existing inventory, discounts, payment, customer, staff, account settings, integration and reporting templates, scripts and styles. See ARCHITECTURE.md. Existing unrelated workspace changes have been retained.
- Demo limitations are documented in the guide. Production-only targets remain out of scope. Additional review should use the owner's real costs and policy decisions before starting a separately approved production phase. Account percentages are snapshots for the account, not per-task billing.

2026-12-16 12:44 UTC | Six-phase review approved. Baseline 46 tests passed. Source snapshot outside the project: /Users/boza/.codex/visualizations/2026/12/10/01a2619f-8052-7b92-a0f6-ad46ea753c04/ispl-before-six-phases-20261216.tar.gz. Preserve demo login, in-memory data and Welcome. Next: hold review, member privacy, corrections, decisions and delivery log.

2026-12-16 12:46 UTC | Phase 1 complete. Protected covered holds and enabled a fresh quote with consent. Split correction flows, independent employees, support decisions, merged-account verification, private level history and simulated delivery outcomes. 52 tests passed. Next: location-specific stock and a separate shipping base.

2026-12-16 12:48 UTC | Phase 2 complete. 55 tests passed. Main and West share sale/reward units within each branch. Store-bound cashiers, holds, returns, added rewards, history and exports. Paid warranty counts only for shipping by default, configurable in financial simulations. Next: menu, aliases and audit consolidation.

2026-12-16 12:52 UTC | Phase 3 complete. 73 navigation entries for 6 modules, 7 legacy GET redirects and 20 screens outside the main menu. Shared route mapping, QR controls in Profiles, level and status filters, consolidated audit, focused payment and rule views, filtered report drill-through. 57 tests passed. Next: shared styling.

2026-12-16 12:57 UTC | Phase 4 | Standardized shared program layouts, buttons, KPI cards, search, tables, responsive spacing, page descriptions and display formatting. 57 tests passed. Chrome sample checks compared Item Library with the program screens, including matching 45px table headers, 70px rows and 42px primary buttons.

2026-12-16 13:02 UTC | Phase 5 complete. Portal and registration forms, point details, student history, checkout, reward-only pickup, catalog roles, realistic demo prices, launch presets, discount approval, demo clock and budget layout updated. 59 tests passed. Chrome redeemed ACC-PAD from West Branch for 500 points at 0 RSD, checked checkout visibility and launch presets. Next: archive unused views, documentation and full QA.

2026-12-16 13:13 UTC | Phase 6 complete. Moved 24 unused templates (23 legacy views and the retired Activity Log) and 7 assets to /Users/boza/.codex/visualizations/2026/12/10/01a2619f-8052-7b92-a0f6-ad46ea753c04/ispl-retired-20261216. Verified every moved file byte-for-byte against the pre-change snapshot. No other source files missing. Updated README, ARCHITECTURE, ROADMAP, DESIGN_SYSTEM, CHANGELOG and ACCEPTANCE_V2_5. Wrote tests/test_revision.py and updated acceptance fixtures. No changes to requirements or the demo sign-in flow.

2026-12-16 13:13 UTC | Final checks | 65 Python tests passed. 31 JS files passed node --check. git diff --check passed. Checked 157 unique rendered local links, static resources and form targets. All 73 visible destinations have a matching current-page link. Headless Chrome opened 104 fixed routes plus 6 module entry points at 1440 and 390 px (220 loads). No HTTP/JS errors, blank module content or page-level horizontal overflow. Exercised all six sidebar searches, member and order filters, profile switching, registration, simulated POS receipt, pickup, branch adjustment, correction review, launch presets and financial drill-through. Wide tables scroll within their panels. Full regression tests cover both hold orders, uncertain and confirmed payments, retries, approvals and shipping policy changes.

2026-12-16 13:13 UTC | Handoff | All six approved phases complete. Start with Welcome. For the demo clock use Reports > Program Overview > Dashboard. Policy to verify before real use: paid extended warranty contributes to the shipping threshold by default. West Branch, its cashier, support agents, sample prices and costs are illustrative. Replay of a released quote restores one reward type. Validate any extra rewards before packing. The app remains in-memory, with simulated role checks, no live payments or messages and no database. No account usage figures were inferred.

## 2026-12-16 22:21 UTC | Glass controls and form feedback

- Fixed the five reviewed issues. Reveal the first invalid field, mirror disabled and hidden options, keep dropdowns inside the available space, restore dialog scrolling and transfer focus to visible controls. Preserved the current theme, in-memory demo, routes, validation rules and business calculations.
- Updated static/js/{glass_select,field_feedback,auth_feedback,inventory,channel_listings}.js, static/css/{core/items_theme,item_library,brands}.css and templates/modules/{item_library,categories}.html. Related narrow-screen fixes cover Brands, Modifiers and Units filters and scrollable catalog forms.
- Passed 65 Python tests, 36 JavaScript syntax checks, parsing of all three edited stylesheets and git diff --check. Local Chrome checked 110 URLs at five widths and opened 154 dropdowns at each of six widths. No extra page width from opening dropdowns. Checked invalid feedback on ten forms at three sizes, keyboard and emulated touch, channel switching, six settings dialogs including 640 × 300, profile changes, demo checkout, report controls and login. A typing test initially expected a disabled listing to be selectable. Retested with an available product and confirmed disabled choices are skipped.
- Separate observations outside the five fixes: at 851px the existing Repeat Purchase Rate and Membership Distribution donut legends extend 25px beyond the viewport, confirmed against the previous assets. Chrome also requested a missing /favicon.ico. No Safari or physical device checks.

2026-12-16 22:25 UTC | Resolved both follow-ups. In static/css/reports_customer_analytics.css the Repeat Purchase Rate and Membership Distribution legends move below the chart when the panel is too narrow. Added a blue loyalty card icon in static/favicon.ico, served through Flask's static endpoint at /favicon.ico in app.py and linked from templates/login.html. Updated tests/test_program.py to close file responses and verify the icon before sign-in. All 66 tests and git diff --check passed. Chrome decoded the icon and verified both charts at 31 widths from 320 to 1440px including 851px. No page overflow, clipped legends or console errors in those checks. Demo behavior unchanged. Local verification server stopped.

2026-12-17 18:48 UTC | Pre-database refactor 1/9 | Saved the working tree outside Git at /Users/boza/.codex/visualizations/2026/12/10/01a2619f-8052-7b92-a0f6-ad46ea753c04/ispl-refactor.YBQE0v/source.tar.gz (excluding caches and Git metadata). Baseline: 66 tests passed. Local Chrome captured 110 entry and page URLs at 1440 and 390px, with no page or response errors. Preserve the current module folders, theme order, login, routes and simulated state.

2026-12-17 18:52 UTC | 2/9 | Split sample records into demo_fixtures.py and form handling into program_actions.py. Shared module rendering, module homes, tier selection and transaction calculations. Kept Flask endpoints and original helper imports. Ruff and 66 tests passed. Compared 234 guest and signed-in GET responses, the URL map and all fixture values against an isolated baseline with deterministic test IDs. No differences after ignoring inter-tag whitespace and fixture declaration order.

2026-12-17 18:55 UTC | 3/9 | Introduced shared Reports and Settings layouts for nine template families, plus three shared asset includes. Preserved module markup and load order. All 66 tests passed. The 234 baseline responses match after normalizing inter-tag whitespace and line breaks in stylesheet tags.

2026-12-17 18:56 UTC | 4/9 | Reused ten shared CSS values in 64 declarations and merged two adjacent rules for the sidebar divider. Substituting the original values back reproduces the same shared theme declarations. Parsed all 43 stylesheets and their declarations using tinycss2.

2026-12-17 18:57 UTC | 5/9 | Reused RSD formatting, text updates and native dialog bindings. Broke down select and feedback scopes and checkout preview code. Syntax checked 37 scripts. All 66 tests passed. The only HTML differences beyond whitespace are seven expected utils.js tags before Device Management and Integrations scripts.

2026-12-17 18:58 UTC | 6/9 | Verified all 37 JavaScript files and 42 live stylesheets are referenced by the rendered pages. Kept the two original _unused files for reference. Ignored local R history and lint/test caches. Added tests for HTML template compilation, local asset existence, duplicates and dependency order. Limited compilation to HTML after finding Finder metadata in templates/. All 68 tests passed.

2026-12-17 18:58 UTC | 7/9 | Kept the in-memory workspace lifecycle in workspace.py including logout disposal and failed-form alarms and scans. Selected the existing online price overrides by fixture ID. Added a two-client isolation, logout and fresh-login test. No storage or API added. All 69 tests passed, Ruff clean and HTTP comparison unchanged.

2026-12-17 19:00 UTC | 8/9 | Updated README, architecture, roadmap, historical refactor notes and changelog with the module ownership, form lifecycle, shared front-end dependencies and current file paths. Compared all 26 dispatch branches to the backup by syntax tree after inlining the extracted handlers. Differences were limited to local names and the deliberately ignored amount lookup.

2026-12-17 19:04 UTC | 9/9 | Complete. 69 tests passed, including all 66 original tests with unchanged test bodies. Ruff lint and formatting, git diff --check, 37 JS syntax checks and parsing of 43 stylesheets passed. All 234 HTTP comparisons and fixture checks passed with the expected shared script additions and whitespace normalization. In headless Chrome, repeated screenshots with fixed time, controlled demo QR data and a fresh login per page eliminated time and Audit Log visit differences. All 110 URLs at 1440 and 390px matched on visible text, geometry, control counts and sampled computed styles. No HTTP or page errors. Of 220 pairs, 71 had pixel differences initially, 27 on recapture and 11 after a second recapture of those 27. Maximum channel difference was 8/255 on the last pass, also observed on repeat captures of the unmodified project. No layout regression identified. 13 interaction checks passed, including six Settings dialogs at 640 × 300, profile switching, guest/member controls and a 500-point, 0 RSD pickup, Categories, Inventory, validation, financial filtering and a channel listing. No Safari or physical device run. Both test servers stopped. No database, new dependency, commit or external publish.
