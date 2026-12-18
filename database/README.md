# MariaDB / XAMPP

1. Start **MySQL** in the XAMPP Control Panel. XAMPP commonly labels its MariaDB service MySQL.
2. From the project folder install dependencies with `python -m pip install -r requirements.txt`.
3. Run `python init_database.py`. This creates the empty `loyalty_rs` database and its 15 tables. It does not insert demo records or drop existing tables.
4. Inspect the tables at http://localhost/phpmyadmin.

The default connection is 127.0.0.1:3306, user root, empty password. Set `LOYALTY_DB_HOST`, `LOYALTY_DB_PORT`, `LOYALTY_DB_USER` and `LOYALTY_DB_PASSWORD` in your environment if your XAMPP settings differ. Use a dedicated restricted user for application access. The initializer needs permission to create the database and tables. `LOYALTY_DB_NAME` can override the application connection database name, but the initializer creates `loyalty_rs`.

## Model

The English table and column names follow the supplied ER model. The Serbian equivalents are as follows.

| Table | Serbian name |
| --- | --- |
| Reports | Izvestaji |
| Administrators | Administratori |
| Members | Clanovi |
| Membership_Cards | Clanske_kartice |
| User_Accounts | Korisnicki_nalozi |
| Points_Ledger | Evidencija_bodova |
| Transactions | Transakcije |
| Redeemed_Rewards | Iskoriscene_nagrade |
| Redeemed_Discounts | Iskorisceni_popusti |
| Refunds | Povracaji |
| Sales_Channels | Prodajni_kanali |
| Calculation_Rules | Pravila_obracuna |
| Discounts | Popusti |
| Membership_Tiers | Nivoi_clanstva |
| Rewards | Nagrade |

All tables use InnoDB and utf8mb4. Monetary values use DECIMAL. Dates and percentages are checked. Points are signed to support deductions. Ledger transaction and rule references are nullable for adjustments and non-purchase awards. The model requires an administrator and tier before creating a member.

## Python access

`database.transaction()` opens a connection and commits on success or rolls back on failure. Its repository provides allowlisted list, get, insert and update operations, plus points balance calculation. Use `get(..., for_update=True)` to lock a member while processing concurrent changes in a transaction. Store only password hashes, generated with a password hashing library such as Werkzeug.

The existing Flask program screens still use their in-memory workspace. Connecting every screen and its additional retail workflows to this model requires mapping the existing fields and operations; the supplied model does not include products, inventory, order lines, staff schedules or the other retail settings. No production data has been migrated.

## Sign-in and account access

Administrator credentials are stored directly in Administrators. To set credentials for an existing administrator, run `python provision_accounts.py --admin-id 1 --username admin`. The script prompts for the password without displaying it. Existing member passwords are unchanged. For an older installation with Administrator_Accounts, run `python merge_administrators.py` to migrate the credentials.

Run `python -m flask --app app run --debug` for local development and open http://127.0.0.1:5000. Administrators can view the member directory and open individual records. Members can view only their own profile, cards, transactions and points history. The older retail workflows still use the in-memory workspace and require further integration before production use.

Set `LOYALTY_SESSION_SECRET` to a long random value for a stable session signing key across application processes. Use HTTPS and secure cookies for deployments beyond local development.
