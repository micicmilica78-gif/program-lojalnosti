# Loyalty V2.5 data model, schema 8

The 61 base tables support both Flask interfaces. Nine views present calculated facts and historical formats. All tables have a primary key. MariaDB enforces 128 foreign keys. The source snapshot contained 83 tables. The new schema keeps audit evidence and support workflows even when their tables are empty.

## From purchase to points

1. Resolve the temporary card token and record its use in card_scans. members has a unique member code. Membership and sign-in records are distinct.
2. Bind the ordered basket to checkout_quotes and quote_items. A quote is a time-specific estimate. Recalculate it before accepting it. The same SKU can occur twice, with different allocations.
3. A confirmed purchase has one transactions row and ordered transaction_items. A guest has no member. A historical receipt retains its own commercial terms. A refund identifies the unit or a historical transaction.
4. point_changes is the ordered ledger. point_grants tracks how an issuance can be used. point_allocations explains which grant contributed how much to a change, a line or a later reversal. Compute the balance using change_id order. Derive the available amount from the balance and reservation at the time.
5. A credit redemption identifies its ledger change. The discounts view recreates the historical names and amounts for 200 point credits. Only one separate legacy offer was present. Reward claims retain their reward identity. The credit and reward workflows remain separate.

## Provera treće normalne forme (3NF)

**Pravilo.** Relacija je u 3NF ako je u 2NF i nijedan atribut koji nije deo ključa ne zavisi tranzitivno od ključa. Formalno: za svaku netrivijalnu funkcionalnu zavisnost X → A, X je superključ ili je A deo nekog kandidat-ključa. Surogat ključ (`AUTO_INCREMENT`) to sam ne dokazuje, pa su sumnjive zavisnosti proverene i upitima nad početnim podacima.

### 1NF i 2NF

- Svaka kolona čuva jednu vrednost. Uređene kolekcije imaju sopstvene tabele sa rednim brojem: `quote_items`, `order_notes`, `quote_notes`, `review_notes`, `membership_history`, `offer_targets`, `offer_channels`.
- Kod tabela sa složenim ključem nijedan atribut ne zavisi samo od dela ključa. Primeri: `membership_history (member_id, sequence_no)` čuva promenu nivoa, a podaci o članu su u `members`. `tier_history (version_code, tier_id)` čuva stopu nivoa u verziji pravila, a naziv nivoa je u `membership_tiers`. `campaigns (campaign_code, revision)` čuva naziv i uslove po reviziji, jer se oni menjaju između revizija.

### Glavni tok: ključevi i zavisnosti

| Tabela | Ključ (alternativni ključevi) | Napomena |
|---|---|---|
| `members` | `member_id` (`member_email`, `member_code`) | Svi atributi opisuju člana. Status je jedna kolona (`member_status`). Trenutni nivo je stanje, a promene su u `membership_history`. |
| `transactions` | `transaction_id` (`order_ref`, `event_ref`) | Kupac, kanal, datum i iznos računa. |
| `transaction_items` | `transaction_item_id` (`unit_ref`) | Cena, popust i naziv u trenutku prodaje (vidi „Snimci” ispod). |
| `point_changes` | `change_id` (`event_ref`, `grant_code`) | Član se upisuje samo kad promena nije vezana za kupovinu (`direct_member_id`). Inače sledi iz transakcije, a pogled `points_ledger` ga izračunava. |
| `point_grants` | `grant_code` (`member_id, sequence_no`) | Vlasnik i stanje jedne dodele bodova. |
| `point_allocations` | `allocation_id` (`change_id, sequence_no` …) | Koliko je koja dodela pokrila jednu promenu, stavku ili kasnije poništavanje. |
| `discount_claims`, `reward_claims` | `redemption_id` (`change_id`) | Korišćenje bodova vezano za tačno jednu promenu u knjizi bodova. |
| `refunds` | `refund_id` (`unit_ref`, `return_ref`) | Povraćaj jedne stavke ili, za stare račune, cele transakcije. |

### Ispravke u šemi 7

1. **`checkout_quotes`: uklonjena tranzitivna zavisnost.** Kad je ponuda otvorena skeniranjem kartice, važi `quote_code → scan_token → member_code`, jer `card_scans` za svaki token čuva tačno jednog člana. Kod to i zahteva („The card belongs to a different member”). Tabela je ipak čuvala i `member_code`, pa je isti podatak postojao dvaput. Sada se `member_code` upisuje samo kad kartica nije skenirana, što čuva ograničenje `chk_quote_member CHECK (scan_token IS NULL OR member_code IS NULL)`. Član skenirane ponude čita se spajanjem sa `card_scans` (`sales_store.py`).
2. **`campaigns`: veza sa kategorijom preko ID-a.** Kampanja je kategoriju pamtila po imenu (`category_name`). Ime jeste kandidat-ključ kategorije, pa to nije bila povreda 3NF, ali se ime menja: preimenovanje kategorije koju koristi kampanja završavalo se greškom 500. Sada `campaigns.category_id` referencira `product_categories(category_id)`, isto kao `products` i `offer_targets`.

### Ispravke u šemi 8

3. **`rewards` i `reward_history`: veza sa kategorijom preko ID-a.** Nagrada je kompatibilnu kategoriju pamtila po imenu (`matching_category`), kao kampanje pre šeme 7. Veza nije imala strani ključ, pa je nagrada mogla da imenuje kategoriju koja ne postoji ili je preimenovana. Sada `matching_category_id` referencira `product_categories(category_id)`. Program i dalje prikazuje naziv kategorije, koji čita spajanjem tabela (`offers_store.py`). Unos nepostojeće kategorije odbija se porukom „Unknown compatible category.”, a kategorija koju koristi nagrada ne može da se obriše.
4. **`members`: jedan status umesto dva.** Tabela je imala `account_status` i `membership_status`. Aplikacija je iz njih računala jedan status (prvi koji nije `Active`) i upisivala istu vrednost u obe kolone, pa je isti podatak postojao dvaput. Sada postoji samo `member_status`.

Postojeća baza šeme 6 ili 7 nadograđuje se skriptom `schema_upgrade.py` (pozivaju je `install_v25.py` i `init_database.py`).

### Kolone koje liče na tranzitivne zavisnosti, a nisu

- **Snimci u trenutku prodaje.** `transaction_items.item_name`, `list_price_rsd`, `discount_rsd` i slične kolone, kao i `quote_items.item_name` i `launch_date`, čuvaju vrednost onako kako je bila na računu ili u ponudi. Proizvod se kasnije može preimenovati ili dobiti novu cenu, a izdati račun ne sme da se promeni. Zato `variant_id → item_name` ne važi kroz vreme i nije funkcionalna zavisnost. U početnim podacima se naziv poklapa sa trenutnim nazivom proizvoda samo zato što nijedan proizvod još nije preimenovan.
- **`point_grants.member_id`.** Vlasnik dodele nije uvek kupac. Kad se odobri spajanje duplih naloga, dodele prelaze na nalog koji ostaje (`program_actions.py`), a kupovina ostaje na starom nalogu. Zato `unit_ref → member_id` ne važi.
- **`point_changes.tier_id` i `rule_id`.** `tier_id` je nivo člana u trenutku promene, a `rule_id` pravilo po kom su bodovi prvobitno obračunati. Kod poništavanja se razlikuju (38 redova u početnim podacima), pa `rule_id → tier_id` ne važi.

### Namerno sačuvani izračunati podaci

Sledeće kolone zavise samo od ključa svoje tabele, pa ne krše 3NF. Isti podatak se ipak može dobiti i iz drugih tabela, pa je njihovo čuvanje svesna odluka:

| Kolona | Može se dobiti iz | Zašto se čuva |
|---|---|---|
| `transactions.amount` | zbira stavki (pogled `item_amounts`) | Iznos izdatog računa je istorijski dokument i ne sme da se promeni ako se kasnije promeni obračun. |
| `refunds.refund_amount` | cene stavke | Isplaćeni iznos je činjenica u trenutku povraćaja. |
| `members.membership_tier_id` | najnovijeg reda `membership_history` | Trenutni nivo se čita pri svakoj kupovini; istorija je dnevnik promena. Red sa `sequence_no = 0` je najnoviji. |
| `point_grants.issued_points`, `available_points`, `held_points`, `expired_points` | `point_changes` i `point_allocations` | Stanje dodele se koristi pri svakom trošenju bodova, po redosledu isteka. `verify_v25.py` proverava da se salda poklapaju sa knjigom bodova. |
| `rewards.reward_name` | naziva proizvoda sa istim `sku` | Naziv pod kojim je nagrada objavljena (`program_actions.py` ga preuzima iz proizvoda). Posle preimenovanja proizvoda nagrada zadržava objavljeni naziv do sledeće revizije. U `rewards` je `sku` alternativni ključ, pa `sku → reward_name` ne krši 3NF. |

Sve ostale izračunate vrednosti daju pogledi: `item_amounts` (plaćeni iznos i osnovica za bodove), `point_balances` (tekuće stanje bodova), `refund_details`, `points_ledger`, `redeemed_rewards`, `redeemed_discounts`, `event_details`, `discounts` i `tier_details`.

### Pretpostavke

Provera pretpostavlja jedan program lojalnosti, jednu simulaciju po predlogu pravila, fiksnu vrednost boda iz V2.5 i postojeći kalendar prava na bodove. Drugačija poslovna pravila mogu uvesti nove zavisnosti i traže novu proveru. Upiti nad podacima potvrđuju da posmatrane zavisnosti važe, ali sami ne mogu dokazati da neka zavisnost važi uvek; zato je uz svaku kolonu navedeno poslovno pravilo.

## Relation inventory

Counts below describe the migrated snapshot before any new transactions. The DDL lists all unique indexes, nullable columns, foreign-key columns and checks.

### People, permissions and stores

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `administrators` | admin_id | — | 4 |
| `user_accounts` | account_id | administrators, members | 200 |
| `members` | member_id | administrators, members, membership_tiers, program_rules | 200 |
| `membership_cards` | card_number | members | 200 |
| `staff` | staff_id | sales_channels, staff_roles | 108 |
| `staff_roles` | role_id | — | 6 |
| `staff_shifts` | shift_id | staff | 108 |
| `staff_tasks` | task_id | staff | 108 |
| `sales_channels` | sales_channel_id | — | 4 |

### Catalog and stock

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `brands` | brand_id | — | 108 |
| `product_categories` | category_id | — | 107 |
| `products` | product_id | brands, product_categories | 160 |
| `product_variants` | variant_id | products | 170 |
| `product_inventory` | inventory_id | products, sales_channels | 320 |
| `stock_movements` | movement_id | products, sales_channels | 0 |

### Rules and membership

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `program_settings` | id | program_rules | 1 |
| `program_rules` | version_code | — | 1 |
| `membership_tiers` | membership_tier_id | — | 3 |
| `calculation_rules` | rule_id | membership_tiers | 3 |
| `tier_history` | version_code, tier_id | membership_tiers, program_rules | 0 |
| `membership_history` | member_id, sequence_no | members, membership_tiers, program_rules | 115 |
| `student_verifications` | member_id, sequence_no | members | 0 |
| `opening_purchases` | member_id, receipt_reference | members | 0 |
| `birthday_checks` | member_code, check_year | members | 0 |
| `rule_proposals` | proposal_code | administrators, membership_tiers, program_rules | 0 |

### Commercial terms

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `campaigns` | campaign_code, revision | administrators, membership_tiers, products, product_categories | 0 |
| `price_offers` | offer_code, revision | administrators | 0 |
| `offer_targets` | offer_code, revision, sequence_no | price_offers, products, product_categories | 0 |
| `offer_channels` | offer_code, revision, sequence_no | price_offers | 0 |
| `rewards` | reward_id | membership_tiers, products, product_categories | 101 |
| `reward_history` | sku, revision | membership_tiers, products, product_categories | 0 |
| `discount_offers` | discount_id | membership_tiers | 1 |

### Checkout and fulfillment

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `card_scans` | scan_token | members | 0 |
| `checkout_quotes` | quote_code | administrators, card_scans, members, membership_tiers, program_rules, rewards, sales_channels, transaction_items | 0 |
| `quote_items` | quote_code, line_no | campaigns, checkout_quotes, price_offers, products | 0 |
| `quote_notes` | quote_code, sequence_no | checkout_quotes | 0 |
| `transactions` | transaction_id | members, membership_tiers, program_rules, rewards, sales_channels, transaction_items | 300 |
| `transaction_items` | transaction_item_id | campaigns, price_offers, product_variants, transactions | 500 |
| `order_notes` | transaction_id, sequence_no | transactions | 0 |
| `order_revisions` | revision_id | transactions | 0 |
| `revision_items` | revision_id, unit_ref | order_revisions, transaction_items | 0 |
| `refunds` | refund_id | transactions, transaction_items | 112 |

### Points and claims

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `point_changes` | change_id | calculation_rules, members, membership_tiers, point_grants, program_rules, service_requests, transactions, transaction_items | 1113 |
| `point_grants` | grant_code | members, service_requests, transactions, transaction_items | 499 |
| `point_allocations` | allocation_id | point_changes, point_grants, transaction_items | 700 |
| `discount_claims` | redemption_id | discount_offers, point_changes, transactions | 201 |
| `reward_claims` | redemption_id | members, point_changes, rewards, sales_channels | 101 |

### Service and communication

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `service_requests` | request_code | members | 0 |
| `reviews` | review_code | members, program_rules, transaction_items | 0 |
| `review_notes` | review_code, sequence_no | reviews | 0 |
| `communication_consents` | decision_id | members, program_rules | 0 |
| `messages` | message_code | members | 1910 |
| `member_access` | access_id | members | 0 |

### Controls and reporting

| Base table | Primary key | References | Rows |
|---|---|---|---:|
| `activity_log` | record_no | administrators, program_rules | 2415 |
| `alerts` | alert_id | — | 0 |
| `daily_reconciliations` | business_day | — | 1 |
| `budget_warnings` | budget_name, threshold_percent | — | 0 |
| `reports` | report_id | administrators | 101 |
| `form_submissions` | submission_code | checkout_quotes | 0 |
| `workflow_events` | event_id | administrators, members, reviews, rule_proposals, transactions | 0 |
| `loyalty_schema_version` | version_no | — | 7 |

## Migration map

Each row identifies the main destination of the v5 data. An unused generated collection had zero source records and has no independent representation. The migration will stop on a different dataset. Business times use Belgrade local time. UTC timers for reservations and QR validity use DATETIME(6), with source sub-microsecond fractions rounded once.

| Original | Destination |
|---|---|
| `administrators` | `administrators` |
| `brands` | `brands` |
| `calculation_rules` | `calculation_rules` |
| `discount_claims` | `discount_claims` |
| `discounts` | `discount_offers`, `discount_claims`, `discounts` |
| `loy_access` | `member_access` |
| `loy_alarms` | `alerts` |
| `loy_audit` | `activity_log` |
| `loy_birthday_checks` | `birthday_checks` |
| `loy_budget_warnings` | `budget_warnings` |
| `loy_closed` | `service_requests` |
| `loy_consent_log` | `communication_consents` |
| `loy_decisions` | `alerts` |
| `loy_discounts` | `price_offers` |
| `loy_discounts_channels` | `offer_channels` |
| `loy_discounts_targets` | `offer_targets` |
| `loy_drafts` | `checkout_quotes` |
| `loy_drafts_params_items` | `quote_items` |
| `loy_drafts_quote_params_items` | `quote_items` |
| `loy_drafts_quote_reasons` | `quote_notes` |
| `loy_drafts_quote_recheck_items` | Unused empty collection |
| `loy_drafts_quote_revisions` | Unused empty collection |
| `loy_drafts_quote_revisions_units` | Unused empty collection |
| `loy_drafts_quote_units` | `quote_items` |
| `loy_drafts_quote_units_alloc` | Unused empty collection |
| `loy_history` | Unused empty collection |
| `loy_members_choices` | `communication_consents` |
| `loy_members_grants` | `point_grants` |
| `loy_members_grants_coverage` | `point_allocations` |
| `loy_members_history` | `membership_history` |
| `loy_members_linked` | `members` |
| `loy_members_opening_spend` | `opening_purchases` |
| `loy_members_student_history` | `student_verifications` |
| `loy_messages` | `messages` |
| `loy_pending_sync` | `transaction_items` |
| `loy_points_ledger_allocations` | `point_allocations` |
| `loy_preferences_accounts` | `administrators` |
| `loy_preferences_accounts_notifications` | `administrators` |
| `loy_preferences_checkout_owners` | `checkout_quotes` |
| `loy_promos` | `campaigns` |
| `loy_rate_history` | `program_rules` |
| `loy_rate_history_levels` | `tier_history` |
| `loy_reconciliations` | `daily_reconciliations` |
| `loy_requests` | `service_requests` |
| `loy_reviews` | `reviews` |
| `loy_reviews_history` | `review_notes` |
| `loy_rule_changes` | `rule_proposals` |
| `loy_scans` | `card_scans` |
| `loy_simulations` | `rule_proposals` |
| `loy_stock_history` | `stock_movements` |
| `loy_transaction_items_alloc` | `point_allocations` |
| `loy_transactions_params_items` | `transaction_items` |
| `loy_transactions_reasons` | `order_notes` |
| `loy_transactions_recheck_items` | `transaction_items` |
| `loy_transactions_revisions` | `order_revisions` |
| `loy_transactions_revisions_units` | `revision_items` |
| `loy_used_forms` | `form_submissions` |
| `loy_versions` | `campaigns`, `price_offers`, `reward_history` |
| `loy_versions_channels` | `offer_channels` |
| `loy_versions_targets` | `offer_targets` |
| `loyalty_runtime_state` | `program_settings`, `program_rules` |
| `loyalty_schema_version` | `loyalty_schema_version` |
| `members` | `members` |
| `membership_cards` | `membership_cards` |
| `membership_tiers` | `membership_tiers` |
| `point_changes` | `point_changes` |
| `product_categories` | `product_categories` |
| `product_inventory` | `product_inventory` |
| `product_variants` | `product_variants` |
| `products` | `products` |
| `refunds` | `refunds` |
| `reports` | `reports` |
| `reward_claims` | `reward_claims` |
| `rewards` | `rewards` |
| `sales_channels` | `sales_channels` |
| `staff` | `staff` |
| `staff_roles` | `staff_roles` |
| `staff_shifts` | `staff_shifts` |
| `staff_tasks` | `staff_tasks` |
| `transaction_items` | `transaction_items` |
| `transactions` | `transactions` |
| `user_accounts` | `user_accounts` |
| `workflow_events` | `workflow_events` |
