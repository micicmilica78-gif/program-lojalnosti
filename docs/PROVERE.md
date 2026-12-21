# Evidencija provera i graničnih slučajeva

Provere su izvedene 21. 12. 2026. na macOS-u u novom virtuelnom okruženju sa Pythonom 3.14.6 i MariaDB 10.11.19. Server baze je koristio privremeni direktorijum i lokalni Unix soket. Radna baza nije korišćena.

| Provera | Rezultat |
|---|---|
| Instalacija zavisnosti iz `requirements.txt` i `python -m pip check` | Nema neusaglašenih zavisnosti |
| Bez MariaDB | Otkrivena 104 testa, 74 prošla i 30 preskočeno prema uslovu za uključivanje baze |
| Nova šema 8 iz `schema.sql` | 104 od 104 testa prošla |
| Probni podaci u šemi 7, nadogradnja na 8 | 104 od 104 testa prošla |
| ORM modeli i stvarna struktura | Proverene klase za 61 tabelu i 9 pogleda, kolone, primarni i strani ključevi tabela |
| Kontrola podataka posle uvoza i ponovne instalacije | U oba prolaza 128 stranih ključeva, 200 članova, 1.113 promena i neto 334.688 bodova |

## Kako ponoviti proveru

Pratite [uputstvo za instalaciju i naloge](../README.md) i [komande za oba režima testiranja](../README.md#testovi). Za proveru na početnom skupu prvo napravite odvojenu bazu komandom `python install_v25.py` sa novim imenom koje počinje sa `rs_test`. Potom za testove postavite i `LOYALTY_TEST_DATABASE` na to isto ime. Koristite zasebnu bazu za svaki prolaz jer integracioni testovi dodaju podatke.

Za izdvojenu proveru kupovine, pošto su obe promenljive postavljene na istu test bazu, pokrenite sledeće komande.

```sh
python -m unittest -v tests.test_mariadb.DatabaseTests.test_purchase_retry_refund
python -m unittest -v tests.test_mariadb.DatabaseTests.test_supplementary_checkout_and_main_refund
```

U nastavku oznaka **Prošlo** znači da se stvarni rezultat poklopio sa očekivanim. Za uspešan POST sa preusmeravanjem prvi odgovor je HTTP 302, a naredni GET vraća HTTP 200. Za neispravan unos dodatni interfejs može vratiti HTTP 200 sa objašnjenjem na obrascu. U tim slučajevima proveravaju se i poruka i stanje baze.

## Instalacija, prijava i trajnost podataka

Za K1 se koristi prazna instalacija. K2–K7 su izvršeni redom na odvojenom početnom skupu. Poslati su HTTP zahtevi lokalno pokrenutoj aplikaciji sa kolačićima i CSRF tokenima. Između K5 i K6 ugašen je proces aplikacije i pokrenut novi nad istom bazom. Brojevi redova i identifikatori su očitani iz MariaDB. Provere HTTP zahteva ne izvršavaju JavaScript u pregledaču.

| ID | Početno stanje i postupak | Očekivano | Stvarni rezultat | Stanje baze posle | Status |
|---|---|---|---|---|---|
| K1 | Slobodno ime baze. Pokrenuti `init_database.py`, napraviti administratora i pokrenuti `verify_v25.py`. | Važeća šema bez prodaje i članova | Provereno 128 stranih ključeva | 0 članova, 0 promena i 0 bodova | Prošlo |
| K2 | Drugo slobodno ime. Pokrenuti `install_v25.py` i `verify_v25.py` dva puta. | Jedan uvoz i prelazak na šemu 8 | Prvi poziv je uvezao i nadogradio podatke. Drugi je prijavio spremnu bazu. | Oba puta isti zbir bodova i broj članova. Početni skup ima 300 računa, 500 stavki i 112 povraćaja. | Prošlo |
| K3 | Posle uvoza proveriti pristupne podatke pa postaviti lokalne lozinke za `admin` i `milica`. | Nema aktivnih lozinki iz izvoza ni prenetog ključa za kartice. | Pre podešavanja 4 administratora i 108 zaposlenih imaju NULL u polju za sažetak lozinke, a svih 200 naloga članova oznaku `!`. Ključ i aktivni tokeni su prazni. | Postavljene lozinke za dva probna naloga | Prošlo |
| K4 | Prijaviti `admin` prvo pogrešnom, zatim ispravnom lozinkom. Proveriti i `/course/` i člana `milica`. | Pogrešna lozinka se odbija. Svaki korisnik stiže na svoj ekran. | „Invalid username or password.”, zatim `/welcome-page`, `/course/home` i `/account` | Pre kreiranja ima 107 kategorija | Prošlo |
| K5 | Dodati `Kontrola klona`, zatim pokušati ponovo sa `KONTROLA KLONA`. | Uspešan upis i odbijanje duplikata | HTTP 302, zatim 400 uz „Duplicate category.” | 107 → 108 → 108, isti ID | Prošlo |
| K6 | Ponovo pokrenuti aplikaciju, prijaviti se i otvoriti kategorije. | Sačuvan zapis | Novi proces je prikazao `Kontrola klona` | Istih 108 redova i isti ID kategorije | Prošlo |
| K7 | Preimenovati u `Kontrola klona 2` i obrisati praznu kategoriju. | Izmena zadržava ID. Brisanje uklanja tačno jedan red. | Dva uspešna preusmeravanja | Pri izmeni sačuvan ID, nakon brisanja nema tog ID-a i ostaje 107 redova | Prošlo |

## Granice unosa i povezanost podataka

[Integracioni testovi](../tests/test_mariadb.py) za svaki test pripreme posebnu kategoriju, proizvod sa 12 komada i aktivnog člana. `N` je broj kategorija neposredno pre konkretnog testa. Neispravne vrednosti se šalju direktno serveru, uključujući vrednosti koje HTML ograničava pri unosu.

| ID | Funkcija i preduslov | Ulaz i koraci | Očekivano | Stvarni rezultat | Stanje baze posle | Status |
|---|---|---|---|---|---|---|
| G1 | Nova kategorija | Prazan naziv, tri razmaka, zatim 101 znak | Odbiti sve tri vrednosti | Tri odgovora 400 uz poruku „Check name and status.” | `N` posle svakog pokušaja | Prošlo |
| G2 | Nova kategorija | Pregledati polje i poslati tačno 100 znakova | Forma i server dopuštaju 100 | `maxlength="100"` i HTTP 302 | Upisan ceo naziv od 100 znakova | Prošlo posle ispravke |
| G3 | Kategorija iz G2 | Promeniti veličinu slova i ponovo poslati | Odbiti duplikat | HTTP 400, „Duplicate category.” | `N + 1` | Prošlo |
| G4 | Prazna kategorija iz G2 | Dva puta poslati isti ID za brisanje | Samo prvo brisanje uspeva | HTTP 302 pa 400, „Category not found.” | Posle oba zahteva `N` | Prošlo |
| G5 | Kategorija sa proizvodom | Poslati njen ID za brisanje | Očuvati vezu | HTTP 400, „Move products before removing a category.” | Isti ID i naziv kategorije, isti ID povezanog proizvoda | Prošlo |
| G6 | Nov proizvod u Item Library | Cena `abc`, `0` ili `1000000001` uz zalihu 1. Potom cena 1 uz zalihu `-1` ili `100000001`. | Odbiti neispravan format i prekoračenja | Svih pet zahteva vratilo 400 | Nijedan proizvod sa probnom šifrom | Prošlo |
| G7 | Dve nove šifre u Item Library | Cena 1 RSD i zaliha 0, zatim cena 1.000.000.000 RSD i zaliha 100.000.000 | Prihvatiti obe krajnje vrednosti | Oba odgovora 302 | Ponovnim čitanjem potvrđene tačne cene i količine | Prošlo |

**Ponovljena provera G2.** Šablon je ograničavao ime na 60 znakova dok je poslovno pravilo dopuštalo 100. Sada obrazac i validacija koriste `CATEGORY_NAME_LIMIT` iz [catalog.py](../catalog.py). Test `test_category_name_limits_and_retry` proverava prikazano ograničenje i slučajeve G1–G4. G5 proverava `test_category_with_existing_product_cannot_be_removed`, a G6 i G7 `test_product_price_and_stock_limits`.

## Kupovina i povraćaj

Za svaki nezavisni test kupac počinje bez bodova, na prvom nivou. Aktivni proizvod donosi bodove, početna zaliha je 12 komada. B1 i B2 čine jedan postupak, a B3 i B4 drugi. U preostalim primerima svaki test priprema svoju prodaju.

| ID | Početno stanje i ulaz | Koraci i očekivanje | Stvarni rezultat | Stanje baze posle | Status |
|---|---|---|---|---|---|
| B1 | Kasa, cena 60.000 RSD | Kupiti 2 komada, ponoviti potvrdu sa istim ključem. Očekuje se jedan račun i 2.400 bodova. | Druga potvrda nije ponovila obračun. | 1 transakcija za člana, 2.400 bodova, drugi nivo | Prošlo |
| B2 | Račun B1 | Vratiti prvu stavku na zalihu, zatim ponoviti povraćaj. Očekuje se jedna korekcija. | Prvi povraćaj prihvaćen, ponovljeni odbijen u poslovnoj logici | 1.200 bodova, prvi nivo, 11 komada, neto prodaja 60.000 RSD | Prošlo |
| B3 | `/course/manage/purchase`, cena 1.049 RSD | Poslati redom količine `abc`, `0` i `101`. Očekuje se odbijanje bez prodaje. | Obrazac vraća 200 i odgovarajuću poruku o formatu, opsegu ili maksimumu od 100 komada. | Posle svake greške 0 računa člana, 0 bodova i 12 komada | Prošlo |
| B4 | Ista forma posle B3 | Izabrati 2 komada i `Successful`. Vratiti prvu stavku kroz glavni interfejs. Očekuje se 41 pa 20 bodova. | Kupovina vraća 302. Drugi interfejs uspešno obrađuje povraćaj. | Saldo je bio 41 pa 20. Dodela za kupovinu nema datum isteka. | Prošlo |
| B5 | Jedan proizvod od 60.000 RSD | Izazvati grešku posle čuvanja, pre potvrde transakcije. Ponoviti kupovinu. Očekuje se samo jedna dodela. | Izuzetak je poništio prvi obračun. Ponovljena kupovina je uspela. | Posle greške 0 bodova, posle ponavljanja 1.200 | Prošlo |
| B6 | Dve kase i istih 1.200 bodova | Istovremeno rezervisati bodove na obe kase. Dozvoljena je samo jedna rezervacija. | Jedna od dve operacije uspela | Ukupno iskorišćeni kredit u porudžbinama 1.200 | Prošlo |
| B7 | Simuliran prekid sinhronizacije | Završiti prodaju bez sinhronizacije pa je naknadno pokrenuti. Očekuje se jedna dodela. | Stavka je prvo čekala obradu, a zatim je označena kao obrađena. | Saldo 0 pre obrade, 1.200 posle nje | Prošlo |
| B8 | Transakcija sa novim brendom | Upisati ORM objekat, izvršiti `flush()` i prekinuti transakciju izuzetkom. Očekuje se poništenje. | Objekat je imao ID u prvoj sesiji. Druga sesija ga nije pronašla. | Probni brend nije sačuvan | Prošlo |

B1–B7 proveravaju metode `test_purchase_retry_refund`, `test_supplementary_checkout_and_main_refund`, `test_atomic_rollback`, `test_competing_tills` i `test_offline_retry` u [test_mariadb.py](../tests/test_mariadb.py). B8 proverava `test_session_rolls_back_flushed_entity` u [test_orm.py](../tests/test_orm.py).

Za ručnu probu B4 prijavite se kao administrator na `/course/`, izaberite **New purchase**, aktivnog člana, proizvod sa dovoljnom zalihom i odgovarajuće prodajno mesto. Izaberite **Successful**, količinu 2 i sačuvajte. Potražite račun u glavnom interfejsu na `/module/payments/transactions`. Povraćaj se može pokrenuti na `/module/payments/orders/all` ili preko `/course/manage/refund`. Kod drugog artikla ili člana obračun zavisi od cene, prava na bodove, nivoa i popusta.

## Ranije zabeležene provere P1–P24

Sledeća tabela čuva rezultate prethodnih provera od 21. 12. 2026. Njihova početna baza imala je 107 kategorija. Za P1–P12 korišćen je Flask test klijent i nalog `admin` sa lokalno postavljenom lozinkom. Pojedine provere beleže odgovor posle preusmeravanja. Identifikatori iz ovih provera važe za tadašnju probnu bazu. Imenovani testovi ponavljaju navedene slučajeve sa sopstvenim podacima.

| Oznaka | Funkcionalnost | Ulaz i koraci | Očekivano | Stvarni rezultat | Stanje baze posle | Status |
|---|---|---|---|---|---|---|
| P1 | Prijava | `admin` i pogrešna lozinka | Odbijanje i poruka | „Invalid username or password.”, korisnik nije prijavljen | bez promene | ✅ |
| P2 | Prijava | prazno korisničko ime i lozinka | Odbijanje | korisnik nije prijavljen | bez promene | ✅ |
| P3 | Prijava | `admin` i ispravna lozinka | Uspešna prijava | prijavljen, otvara se aplikacija | bez promene kataloga | ✅ |
| P4 | Nova kategorija (Create) | ime od samih razmaka | Odbijanje praznog polja | HTTP 400, „Check name and status.” | 107 kategorija, bez promene | ✅ |
| P5 | Nova kategorija | ime od 101 znaka (maksimum je 100) | Odbijanje prve vrednosti preko granice | HTTP 400, „Check name and status.” | 107, bez promene | ✅ |
| P6 | Nova kategorija | status `Deleted` (dozvoljeni su Active i Inactive) | Odbijanje nedozvoljenog statusa | HTTP 400, „Check name and status.” | 107, bez promene | ✅ |
| P7 | Nova kategorija | ime „Proba kategorija”, status Active | Uspešan upis | HTTP 200, zapis sačuvan (ID 110) | 108 | ✅ |
| P8 | Nova kategorija | „PROBA KATEGORIJA” (duplikat, druga veličina slova) | Odbijanje duplikata | HTTP 400, „Duplicate category.” | 108, bez promene | ✅ |
| P9 | Brisanje kategorije (Delete) | brisanje kategorije „Laptops & Computers” sa 12 proizvoda | Odbijanje zbog povezanih podataka | HTTP 400, „Move products before removing a category.” | 108, kategorija i proizvodi ostaju | ✅ |
| P10 | Brisanje kategorije | brisanje prazne kategorije iz P7 | Uspešno brisanje | HTTP 200 | 107 | ✅ |
| P11 | Brisanje kategorije | ponovljeno brisanje istog ID-a | Odbijanje ponovljene radnje | HTTP 400, „Category not found.” | 107, bez promene | ✅ (ispravljeno, vidi ispod) |
| P12 | Brisanje kategorije | nepostojeći ID 999999 | Odbijanje | HTTP 400, „Category not found.” | 107, bez promene | ✅ (ispravljeno, vidi ispod) |
| P13 | Detalji transakcije (Read) | `transaction_id=999999` | Nepostojeći zapis | HTTP 404 | čitanje bez izmene zapisa | ✅ |
| P14 | Detalji transakcije | `transaction_id=abc` (tekst umesto broja) | Neispravan format | HTTP 404 | čitanje bez izmene zapisa | ✅ |
| P15 | Izmena kategorije (Update) | kampanja za kategoriju „Laptops & Computers”, zatim preimenovanje kategorije u „Laptops & PCs” | Uspešna izmena, kampanja ostaje vezana za istu kategoriju | HTTP 302, kampanja C-1 prikazuje „Laptops & PCs” | 107, `campaigns.category_id` = 3 bez promene | ✅ (ranije HTTP 500, ispravljeno) |
| P16 | Brisanje kategorije | kategorija bez proizvoda koju koristi kampanja | Odbijanje zbog povezanih podataka | HTTP 400, „Remove the category from promotions and rewards first.” | kategorija i kampanja ostaju | ✅ (test `test_campaign_follows_renamed_category_and_blocks_removal`) |
| P17 | Brisanje kategorije | ID `abc` (tekst umesto broja) | Odbijanje | HTTP 400, „Category not found.” | bez promene | ✅ (test `test_missing_category_is_reported_precisely`) |
| P18 | Izmena tuđeg naloga administratora | na `/manage/Administrators` drugi administrator pokušava da postavi novu lozinku ili korisničko ime | Odbijanje. Forma ne nudi ta polja | HTTP 400, polja za prijavu se ne prikazuju | korisničko ime i lozinka nepromenjeni | ✅ (test `test_other_administrator_sign_in_details_are_protected`) |
| P19 | Novi administrator sa `/manage` | unos sa korisničkim imenom i lozinkom, zatim bez njih | Prvi unos se odbija, a drugi nalog nastaje bez podataka za prijavu | HTTP 400, zatim HTTP 302 | novi red, `username` i `password_hash` prazni | ✅ (isti test) |
| P20 | Izmena sopstvenog naloga | administrator menja svoju lozinku | Uspešna izmena | HTTP 302, prijava radi | nova lozinka | ✅ (isti test) |
| P21 | Nagrada sa nepostojećom kategorijom | kompatibilna kategorija „No such category” | Odbijanje | „Unknown compatible category.” | nagrada nije upisana | ✅ (test `test_reward_follows_renamed_category_and_blocks_removal`) |
| P22 | Preimenovanje kategorije koju koristi nagrada | nagrada i njena arhivirana verzija vezane za kategoriju, zatim preimenovanje | Nagrada prikazuje novo ime | nova i arhivirana verzija prikazuju novo ime | `rewards.matching_category_id` i `reward_history.matching_category_id` bez promene | ✅ (isti test) |
| P23 | Brisanje kategorije koju koristi samo nagrada | proizvod premešten u drugu kategoriju, zatim brisanje | Odbijanje zbog povezanih podataka | HTTP 400, „Remove the category from promotions and rewards first.” | kategorija ostaje | ✅ (isti test) |
| P24 | Status člana | član dobija status `Suspended` | Gubi otvorenu sesiju i ne može ponovo da se prijavi | preusmeren na prijavu, nova prijava odbijena | jedna kolona `member_status` | ✅ (test `test_members_keep_one_status`) |

### Ranije ispravke i ponovljene provere

- P11 i P12 su u prvoj proveri vraćali poruku „Move products before removing a category.”, jer je isti uslov u `catalog.py` proveravao i da kategorija postoji i da nema proizvoda. Uslovi su razdvojeni, pa nepostojeća kategorija sada daje „Category not found.”. Provera je ponovljena nad svežom bazom.
- P15 je u prvoj proveri vraćao HTTP 500. Tabela `campaigns` je kategoriju čuvala po imenu (`category_name`), a strani ključ nije pratio promenu imena. U šemi 7 kampanja pamti `category_id`, pa preimenovanje ne utiče na vezu. Brisanje kategorije koju koristi kampanja, ponuda ili nagrada sada se odbija porukom (P16), a glavni interfejs grešku ograničenja baze prikazuje kao HTTP 409 umesto stranice sa greškom 500.

## Dodatne automatizovane provere

| Vrsta provere | Testovi |
|---|---|
| Ponovljena radnja | `test_receipt_reconnect_and_idempotent_checkout`, `test_purchase_retry_refund`, `test_retry_keeps_one_message_and_no_extra_benefits`, `test_offline_retry` |
| Istovremeni zahtevi | `test_competing_tills_same_points`, `test_competing_sale_and_reward`, `test_competing_tills` |
| Bez delimične promene | `test_atomic_rollback`, `test_form_retry_conflict_and_invalid_cart` |
| Granice vrednosti i datuma | `test_birthday_cutoff_and_february`, `test_tiers_and_rounding`, `test_return_windows_and_retry`, `test_review_boundaries_and_return` |
| Poslovno pravilo | `test_reservation_and_stock`, `test_campaign_budget`, `test_split_adjustment_requires_approval`, `test_guest_and_business_receipts_do_not_award_points` |
| Pristup i privatnost | `test_scope_and_privacy`, `test_employee_cannot_open_admin_or_member_pages`, `test_post_requires_csrf`, `test_disabled_employee_loses_access`, `test_other_administrator_sign_in_details_are_protected`, `test_members_keep_one_status` |
| Integritet baze (3NF) | `test_campaign_follows_renamed_category_and_blocks_removal`, `test_reward_follows_renamed_category_and_blocks_removal`, `test_missing_category_is_reported_precisely`, `test_scanned_quote_takes_member_from_card_scan` |

Test `test_tiers_and_rounding` u [test_program.py](../tests/test_program.py) proverava i iznose odmah ispod i tačno na pragovima nivoa. Za 99.999, 100.000, 349.999 i 350.000 RSD dobijeni su redom prvi, drugi, drugi i posebni nivo. Provera se izvršava u memoriji i ne piše u bazu.

## Ranije provere nadogradnje

- Pri ranijem prelasku sa šeme 7 na 8 proverene su kolone i strani ključevi u odnosu na `schema.sql`. Svih 200 članova imalo je status `Active`. Od 101 nagrade 100 je dobilo identifikator kategorije, a jedna nije imala kategoriju.
- Pri ranijem prelasku sa šeme 6 na 7 proverene su strukture tabela `campaigns` i `checkout_quotes`. Ceo prelaz 6 → 8 u jednom pokretanju nije posebno proveren.
- Nad prethodno nadograđenom bazom svih 73 stavke menija i katalog nagrada vratili su HTTP 200. Katalog je nudio 107 kategorija.
