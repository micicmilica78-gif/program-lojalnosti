# Retail loyalty program · V2.5 demo

This Flask application simulates an electronics retailer's loyalty program. A purchase, a reward and a return share the same in-memory member account, receipt history and location-specific stock.

## Run locally

Use the project's Python environment and run the following from the project directory.

```sh
python -m pip install -r requirements.txt
python -m flask --app app run --debug
```

Open [the local app](http://127.0.0.1:5000). The demo accepts a username without validating a password. Use fictional details and keep the development server local.

## Where to start

Sign-in opens **Welcome**. Six modules lead to the following pages.

| Module | Opens | Examples |
| --- | --- | --- |
| Items | Item Library | Inventory, Stock Reservations, Discounts, Promotions, Early Access |
| Payments | All Transactions | POS Checkout, Online Cart, All Orders, Payment Incidents |
| Customers | Customer Directory | Customer Profiles, Member Portal, Points Management, Reward Catalog |
| Reports | Sales Summary | Dashboard, program budgets, financial and loyalty reports, Audit Log |
| Staff | Team Members | Roles & Permissions, Store Assignments, Staff Activity |
| Settings | Personal Information | Membership Levels, Points Rules, Redemption Rules, Store Locations |

Use **Reports → Program Overview → Dashboard** to advance the simulated Belgrade clock or reset the workspace. Start a purchase at **Payments → POS Checkout**. With LM-018, the Bluetooth speaker and a simulated scan, calculate the point discount and confirm verbal consent. The resulting order supports a simulated return.

To redeem a reward without buying a product, open **Customers → Customer Profiles**, choose LM-035 and follow **Member view → Reward offers**. Pick **West Branch**, then **Store pickup** on the mouse pad. Review the 500-point redemption and confirm consent. The receipt shows 0 RSD.

## Scope and checks

Flask and Jinja render HTML with CSS and vanilla JavaScript. The demo workspace is held in memory separately for each login in a single Flask process and clears on reset, sign-out, eviction or restart. Some independent editors keep changes only on the current page. No database, production authorization, live payments, fiscal documents, messages, external integrations or browser storage for business records are used.

Run `python -m unittest discover -s tests`. See the [acceptance guide](docs/ACCEPTANCE_V2_5.md), [architecture](docs/ARCHITECTURE.md), [roadmap](docs/ROADMAP.md), [implementation log](docs/IMPLEMENTATION_PROGRESS.md) and [changelog](docs/CHANGELOG.md).

## Project layout

The Flask entry point is `app.py`. Sample records live in `demo_fixtures.py` and `demo_data.py` builds a fresh workspace for each login. `workspace.py` owns the session lifecycle, `program_actions.py` dispatches form actions and `loyalty.py` contains the program rules. Report calculations are in `program_reports.py`.

Python modules are at the project root. Templates, styles and scripts are grouped by sidebar module (`auth`, `items`, `payments`, `reports`, `settings`, `staff`, `program`), with shared Jinja fragments in `templates/components/` and shared assets in `static/css/core/` and `static/js/core/`. Redesign styles live in separate `*_theme.css` files loaded right after the base stylesheet. Documentation is in `docs/`. See [the folder layout](docs/ARCHITECTURE.md#folder-layout).
