# Evidencija provera i graničnih slučajeva

## Kako su provere izvedene

- **Početno stanje:** sveža baza napravljena komandom `python install_v25.py` iz `database/loyalty_v25_r6.sql`, sa 107 kategorija proizvoda. Administratoru `admin` je za probu postavljena lozinka (`provision_accounts.py`).
- **Način:** ručne provere su izvedene kroz Flask test klijent, istim HTTP zahtevima koje šalje forma u pregledaču. Posle svakog zahteva broj redova je pročitan direktno iz baze.
- **Datum:** 21. 12. 2026.
- **Ponavljanje:** pokrenite aplikaciju nad svežom bazom i ponovite korake kroz ekran **Items → Categories** i ekran za prijavu.

## Ručne provere

| Oznaka | Funkcionalnost | Ulaz i koraci | Očekivano | Stvarni rezultat | Stanje baze posle | Status |
|---|---|---|---|---|---|---|
| P1 | Prijava | `admin` i pogrešna lozinka | Odbijanje i poruka | „Invalid username or password.”, korisnik nije prijavljen | bez promene | ✅ |
| P2 | Prijava | prazno korisničko ime i lozinka | Odbijanje | korisnik nije prijavljen | bez promene | ✅ |
| P3 | Prijava | `admin` i ispravna lozinka | Uspešna prijava | prijavljen, otvara se aplikacija | — | ✅ |
| P4 | Nova kategorija (Create) | ime od samih razmaka | Odbijanje praznog polja | HTTP 400, „Check name and status.” | 107 kategorija, bez promene | ✅ |
| P5 | Nova kategorija | ime od 101 znaka (maksimum je 100) | Odbijanje prve vrednosti preko granice | HTTP 400, „Check name and status.” | 107, bez promene | ✅ |
| P6 | Nova kategorija | status `Deleted` (dozvoljeno: Active, Inactive) | Odbijanje nedozvoljenog statusa | HTTP 400, „Check name and status.” | 107, bez promene | ✅ |
| P7 | Nova kategorija | ime „Proba kategorija”, status Active | Uspešan upis | HTTP 200, zapis sačuvan (ID 110) | 108 | ✅ |
| P8 | Nova kategorija | „PROBA KATEGORIJA” (duplikat, druga veličina slova) | Odbijanje duplikata | HTTP 400, „Duplicate category.” | 108, bez promene | ✅ |
| P9 | Brisanje kategorije (Delete) | brisanje kategorije „Laptops & Computers” sa 12 proizvoda | Odbijanje zbog povezanih podataka | HTTP 400, „Move products before removing a category.” | 108, kategorija i proizvodi ostaju | ✅ |
| P10 | Brisanje kategorije | brisanje prazne kategorije iz P7 | Uspešno brisanje | HTTP 200 | 107 | ✅ |
| P11 | Brisanje kategorije | ponovljeno brisanje istog ID-a | Odbijanje ponovljene radnje | HTTP 400, „Category not found.” | 107, bez promene | ✅ (ispravljeno, vidi ispod) |
| P12 | Brisanje kategorije | nepostojeći ID 999999 | Odbijanje | HTTP 400, „Category not found.” | 107, bez promene | ✅ (ispravljeno, vidi ispod) |
| P13 | Detalji transakcije (Read) | `transaction_id=999999` | Nepostojeći zapis | HTTP 404 | — | ✅ |
| P14 | Detalji transakcije | `transaction_id=abc` (tekst umesto broja) | Neispravan format | HTTP 404 | — | ✅ |
| P15 | Izmena kategorije (Update) | kampanja za kategoriju „Laptops & Computers”, zatim preimenovanje kategorije u „Laptops & PCs” | Uspešna izmena, kampanja ostaje vezana za istu kategoriju | HTTP 302, kampanja C-1 prikazuje „Laptops & PCs” | 107, `campaigns.category_id` = 3 bez promene | ✅ (ranije HTTP 500, ispravljeno) |
| P16 | Brisanje kategorije | kategorija bez proizvoda koju koristi kampanja | Odbijanje zbog povezanih podataka | HTTP 400, „Remove the category from promotions and rewards first.” | kategorija i kampanja ostaju | ✅ (test `test_campaign_follows_renamed_category_and_blocks_removal`) |
| P17 | Brisanje kategorije | ID `abc` (tekst umesto broja) | Odbijanje | HTTP 400, „Category not found.” | bez promene | ✅ (test `test_missing_category_is_reported_precisely`) |

| P18 | Izmena tuđeg naloga administratora | na `/manage/Administrators` drugi administrator pokušava da postavi novu lozinku ili korisničko ime | Odbijanje; forma ne nudi ta polja | HTTP 400, polja za prijavu se ne prikazuju | korisničko ime i lozinka nepromenjeni | ✅ (test `test_other_administrator_sign_in_details_are_protected`) |
| P19 | Novi administrator sa `/manage` | unos sa korisničkim imenom i lozinkom, zatim bez njih | Odbijanje prvog; drugi nalog nastaje bez podataka za prijavu | HTTP 400, zatim HTTP 302 | novi red, `username` i `password_hash` prazni | ✅ (isti test) |
| P20 | Izmena sopstvenog naloga | administrator menja svoju lozinku | Uspešna izmena | HTTP 302, prijava radi | nova lozinka | ✅ (isti test) |
| P21 | Nagrada sa nepostojećom kategorijom | kompatibilna kategorija „No such category” | Odbijanje | „Unknown compatible category.” | nagrada nije upisana | ✅ (test `test_reward_follows_renamed_category_and_blocks_removal`) |
| P22 | Preimenovanje kategorije koju koristi nagrada | nagrada i njena arhivirana verzija vezane za kategoriju, zatim preimenovanje | Nagrada prikazuje novo ime | nova i arhivirana verzija prikazuju novo ime | `rewards.matching_category_id` i `reward_history.matching_category_id` bez promene | ✅ (isti test) |
| P23 | Brisanje kategorije koju koristi samo nagrada | proizvod premešten u drugu kategoriju, zatim brisanje | Odbijanje zbog povezanih podataka | HTTP 400, „Remove the category from promotions and rewards first.” | kategorija ostaje | ✅ (isti test) |
| P24 | Status člana | član dobija status `Suspended` | Gubi otvorenu sesiju i ne može ponovo da se prijavi | preusmeren na prijavu, nova prijava odbijena | jedna kolona `member_status` | ✅ (test `test_members_keep_one_status`) |

**Ispravke posle prve provere:**

- P11 i P12 su u prvoj proveri vraćali poruku „Move products before removing a category.”, jer je isti uslov u `catalog.py` proveravao i da kategorija postoji i da nema proizvoda. Uslovi su razdvojeni, pa nepostojeća kategorija sada daje „Category not found.”. Provera je ponovljena nad svežom bazom.
- P15 je u prvoj proveri vraćao HTTP 500. Uzrok: `campaigns` je kategoriju čuvala po imenu (`category_name`), a strani ključ nije pratio promenu imena. U šemi 7 kampanja pamti `category_id`, pa preimenovanje ne utiče na vezu. Brisanje kategorije koju koristi kampanja, ponuda ili nagrada sada se odbija porukom (P16), a glavni interfejs grešku ograničenja baze prikazuje kao HTTP 409 umesto stranice sa greškom 500.

## Automatizovani testovi

Komanda: `python -m unittest discover -s tests -t .` (uputstvo je u [README](../README.md#testovi)).

| Pokretanje | Rezultat |
|---|---|
| Bez baze | 73 testa prošla, 23 testa sa bazom preskočena |
| Sa praznom probnom bazom `rs_test_fresh` (MariaDB 10.11, šema 8) | Svih 96 testova prošlo |
| Sa probnom bazom sa početnim podacima, instaliranom u šemi 7 i nadograđenom na šemu 8 | Svih 96 testova prošlo |

Ranije, u šemi 7: bez baze 73 testa, sa bazom nadograđenom sa šeme 6 svih 93 testa.

Primeri graničnih i neuspešnih slučajeva koje testovi pokrivaju:

| Vrsta provere | Testovi |
|---|---|
| Ponovljena radnja | `test_receipt_reconnect_and_idempotent_checkout`, `test_purchase_retry_refund`, `test_retry_keeps_one_message_and_no_extra_benefits`, `test_offline_retry` |
| Istovremeni zahtevi | `test_competing_tills_same_points`, `test_competing_sale_and_reward`, `test_competing_tills` |
| Bez delimične promene | `test_atomic_rollback`, `test_form_retry_conflict_and_invalid_cart` |
| Granice vrednosti i datuma | `test_birthday_cutoff_and_february`, `test_tiers_and_rounding`, `test_return_windows_and_retry`, `test_review_boundaries_and_return` |
| Poslovno pravilo | `test_reservation_and_stock`, `test_campaign_budget`, `test_split_adjustment_requires_approval`, `test_guest_and_business_receipts_do_not_award_points` |
| Pristup i privatnost | `test_scope_and_privacy`, `test_employee_cannot_open_admin_or_member_pages`, `test_post_requires_csrf`, `test_disabled_employee_loses_access`, `test_other_administrator_sign_in_details_are_protected`, `test_members_keep_one_status` |
| Integritet baze (3NF) | `test_campaign_follows_renamed_category_and_blocks_removal`, `test_reward_follows_renamed_category_and_blocks_removal`, `test_missing_category_is_reported_precisely`, `test_scanned_quote_takes_member_from_card_scan` |

## Provera instalacije

| Korak | Rezultat |
|---|---|
| `python install_v25.py` u prazan server | Početni podaci uvezeni u šemi 7, zatim „Upgraded … to schema 8. Existing data kept.” |
| `python install_v25.py` nad bazom šeme 7 sa početnim podacima | „Upgraded … to schema 8. Existing data kept.” Sve kolone i strani ključevi isti kao kod baze napravljene iz `schema.sql`. 200 članova dobilo `member_status` = Active, 100 od 101 nagrade dobilo ID kategorije (jedna nagrada nije imala kategoriju) |
| Ponovni poziv `python install_v25.py` posle nadogradnje | „Ready”, podaci nisu menjani |
| `python install_v25.py` nad bazom šeme 6 (ranija provera, šema 7) | „Upgraded … to schema 7. Existing data kept.”, struktura `campaigns` i `checkout_quotes` ista kao kod sveže instalacije. Prelaz 6 → 8 nije posebno proveren |
| Ponovni poziv `python install_v25.py` | „Ready”, postojeći podaci nisu menjani |
| `python verify_v25.py` | Šema 7: 126 stranih ključeva provereno, 200 članova, 1.113 promena bodova, neto 334.688 bodova. Šema 8: 128 stranih ključeva, isti broj članova, promena i bodova |
| Svih 73 stavke menija i katalog nagrada nad nadograđenom bazom | HTTP 200; polje „Compatible category” nudi 107 postojećih kategorija i prikazuje kategoriju svake nagrade |
