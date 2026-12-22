# Baza podataka

| Fajl | Namena |
|---|---|
| `schema.sql` | Šema 8: 61 osnovna tabela, 9 pogleda, 128 stranih ključeva i 39 CHECK ograničenja |
| `../schema_upgrade.py` | Nadogradnja postojeće baze sa šeme 6 ili 7 na šemu 8, bez brisanja podataka |
| `loyalty_xampp.sql` | Probni početni podaci u šemi 8. Uvozi ih `../pokreni.py`, a može i phpMyAdmin |
| `loyalty_v25_r6.sql` | Probni početni podaci u šemi 7. `install_v25.py` ih uvozi i odmah nadograđuje na šemu 8 |

## Načini instalacije

Komande se pokreću iz korenskog foldera projekta. Podešavanja veze sa serverom opisana su u glavnom [README](../README.md).

- **Sa probnim podacima (preporučeno).** `python pokreni.py` uvozi `loyalty_xampp.sql` ako baza `loyalty_v25_r6` ne postoji ili je prazna, pa pokreće aplikaciju. Bazu koja već ima podatke ne menja. Administrator `admin` ima probnu lozinku `1234`.
- **phpMyAdmin.** Izaberite **Import** i fajl `loyalty_xampp.sql`. Uvoz zamenjuje postojeće tabele baze `loyalty_v25_r6`.
- **Skripta `install_v25.py`.** `python install_v25.py` uvozi `loyalty_v25_r6.sql` u novu bazu i nadograđuje je na šemu 8. Pre uvoza proverava SHA-256 fajla, a postojeću bazu ne prepisuje. Posle ručnog uvoza istog fajla pokrenite `python install_v25.py` da bi baza prešla na šemu 8. Skripta šalje ceo fajl u jednom paketu, pa `max_allowed_packet` na serveru mora da bude veći od veličine fajla (oko 1,3 MB). XAMPP na Windowsu podrazumevano ima 1 MB, pa tamo koristite `pokreni.py`.
- **Prazna baza.** `python init_database.py` sa novim imenom baze u `LOYALTY_DB_NAME`, zatim `python provision_accounts.py --username admin --email admin@example.test` za prvog administratora.

`python verify_v25.py` proverava reference i poklapanje salda bodova u izabranoj bazi.

## Nadogradnja sa šeme 6 na šemu 7

Ako je baza instalirana pre ove izmene, `python install_v25.py` (ili `python run_demo.py`) je sam nadograđuje i ispisuje „Upgraded … to schema 7. Existing data kept.” Nadogradnja:

- u tabeli `campaigns` zamenjuje kolonu `category_name` kolonom `category_id`, sa stranim ključem na `product_categories(category_id)`. Postojeće kampanje dobijaju ID kategorije po imenu;
- u tabeli `checkout_quotes` briše `member_code` kod ponuda koje imaju skeniranu karticu (`scan_token`), jer član tada sledi iz `card_scans`, i dodaje ograničenje `chk_quote_member`;
- upisuje verziju 7 u `loyalty_schema_version`.

## Nadogradnja sa šeme 7 na šemu 8

`python install_v25.py`, `python init_database.py` i `python run_demo.py` nadograđuju bazu šeme 6 ili 7 i ispisuju „Upgraded … to schema 8. Existing data kept.” (`init_database.py` radi bez poruke). Pored koraka za šemu 7, nadogradnja:

- u tabelama `rewards` i `reward_history` zamenjuje kolonu `matching_category` (naziv kategorije) kolonom `matching_category_id`, sa stranim ključem na `product_categories(category_id)`. Postojeće nagrade dobijaju ID kategorije po imenu. Preimenovanje kategorije sada ne prekida vezu, a kategorija koju koristi nagrada ne može da se obriše;
- u tabeli `members` spaja `account_status` i `membership_status` u jednu kolonu `member_status`. Upisuje se status koji je aplikacija i ranije koristila: `account_status` kad nije `Active`, inače `membership_status`;
- upisuje verziju 8 u `loyalty_schema_version`.

Svaki korak prvo proverava trenutnu strukturu, pa se nadogradnja može bezbedno ponoviti. Ako neka kampanja, ponuda ili nagrada ima nedosledne podatke (na primer naziv kategorije koja ne postoji), nadogradnja staje sa porukom i ništa ne briše.

## Pravila koja baza čuva

Redovni bodovi od kupovine ne ističu. Nivo članstva se računa iz potrošnje u poslednja 24 meseca, a rođendanski bonus ima sopstveni period od 30 dana. Istorijski iznosi računa, cene u trenutku kupovine i promene bodova se ne menjaju naknadno. Stanje bodova se računa iz promena po redosledu (`point_balances`).

## Testovi sa bazom

Testovi sa bazom zahtevaju da `LOYALTY_DB_NAME` i `LOYALTY_TEST_DATABASE` imaju isto ime koje počinje sa `rs_test`. Testovi upisuju podatke, pa koristite samo probnu bazu koja se može obrisati.
