# Opis projekta, obim i veza sa modelima

> Delove označene sa **[POPUNITI]** dopunjuje tim. Samo tim zna sadržaj ranijih etapa analize i modelovanja.

## Poslovni problem

Maloprodajna radnja nagrađuje kupce kroz program lojalnosti. Kupac skuplja bodove pri kupovini i troši ih na popuste i nagrade. Uslovi zavise od nivoa članstva. Bez aplikacije radnja ne može pouzdano da prati stanje bodova i istoriju kupovina, povraćaje koji poništavaju bodove ni potrošnju koja određuje nivo člana.

Aplikacija povezuje kupovinu, stavke računa, promene bodova i njihovo korišćenje. Svako stanje bodova može da se objasni nizom zapisa u bazi.

## Korisnici

| Korisnik | Šta radi u aplikaciji |
|---|---|
| Administrator | Vodi katalog, kategorije, zalihe, popuste, članove i zaposlene. Pregleda transakcije i izveštaje i menja podešavanja radnje. |
| Zaposleni (staff) | Na dodatnom interfejsu `/course/` radi sa zadacima i smenama koje su mu dodeljene. |
| Član (kupac) | Pregleda svoj nalog, kupovine, bodove i aktivnost. |

## Izabrani glavni tok

**Kupovina → dodela bodova → korišćenje bodova → povraćaj**

1. Administrator ili kasa evidentira kupovinu člana sa stavkama (`transactions`, `transaction_items`) i smanjuje zalihu (`product_inventory`).
2. Prema pravilu obračuna za nivo člana (`calculation_rules`, `membership_tiers`) nastaje promena bodova (`point_changes`, `point_grants`).
3. Član koristi bodove za popust ili nagradu (`discount_claims`, `reward_claims`, `point_allocations`).
4. Pri povraćaju stavke (`refunds`) bodovi dodeljeni za tu stavku se poništavaju, a stanje se ponovo računa iz istorije promena (`point_balances`).

## Obim: šta je uključeno, a šta pojednostavljeno

| Deo | Status | Obrazloženje |
|---|---|---|
| Članovi, nivoi članstva, nalozi | Uključeno | Osnova programa lojalnosti |
| Katalog, kategorije, zalihe po prodajnom mestu | Uključeno | Potrebno za kupovinu i pravila popusta |
| Kupovina, stavke, povraćaji | Uključeno | Glavni poslovni tok |
| Bodovi, popusti, nagrade | Uključeno | Glavni poslovni tok |
| Zaposleni, uloge, smene i zadaci | Uključeno | Kontrola pristupa i dodatni interfejs |
| Izveštaji o prodaji, bodovima i članovima | Uključeno (samo čitanje) | Pregled poslovanja |
| Plaćanje karticom, dostava, slanje e-pošte | Simulirano | Nema spoljnog servisa. Rezultat se upisuje lokalno. |
| **[POPUNITI]** Delovi ER modela koji nisu realizovani | Izostavljeno | **[POPUNITI]** razlog |

## Modeli

**[POPUNITI]** Dodajte dijagrame iz ranijih etapa u folder `docs/modeli/` i povežite ih ovde:

- Dijagram konteksta: `docs/modeli/kontekst.png`
- Dijagram tokova podataka, prvi nivo: `docs/modeli/dtp_nivo1.png`
- Dijagram tokova podataka, drugi nivo: `docs/modeli/dtp_nivo2.png`
- ER model: `docs/modeli/er_model.png`

### Deo ER modela koji baza koristi

Baza je u trećoj normalnoj formi (šema 8), sa 61 osnovnom tabelom i 9 pogleda. Svaka tabela ima primarni ključ, a baza sprovodi 128 stranih ključeva. Raspored tabela po celinama i obrazloženje normalnih formi su u [DATABASE_MODEL.md](DATABASE_MODEL.md#provera-treće-normalne-forme-3nf). Za odbranu je dovoljno pratiti glavni tok: `members` → `transactions` → `transaction_items` → `point_changes` → `point_allocations` → `discount_claims` / `reward_claims`, uz `refunds`.

**[POPUNITI]** Navedite razlike u odnosu na prvobitni ER model, na primer nove tabele nastale normalizacijom (`point_grants`, `point_allocations`) ili razdvajanje `user_accounts` od `members`.

## Funkcionalnosti, procesi i podaci

| Funkcionalnost | Proces iz modela | Ekran / ruta | Glavne tabele |
|---|---|---|---|
| Prijava | Provera identiteta | `/`, `/course/` | `administrators`, `user_accounts`, `staff` |
| Katalog proizvoda | Održavanje kataloga | `/module/items/item-library` | `products`, `brands`, `product_categories` |
| Kategorije | Održavanje kataloga | `/module/items/categories` | `product_categories` |
| Zalihe | Praćenje zaliha | `/module/items/inventory`, `/course/manage/stock` | `product_inventory`, `sales_channels` |
| Popusti | Upravljanje ponudom | `/module/items/discounts` | `discount_offers`, `discount_claims` |
| Kupovina | Evidencija prodaje i dodela bodova | `/course/manage/purchase`, ekran kase | `transactions`, `transaction_items`, `point_changes`, `point_grants` |
| Povraćaj | Povraćaj i poništavanje bodova | `/course/manage/refund` | `refunds`, `point_changes` |
| Članovi | Upis i održavanje članstva | `/course/manage/members` | `members`, `user_accounts`, `membership_history` |
| Zaposleni, zadaci, smene | Organizacija rada | `/course/manage/staff`, `tasks`, `shifts` | `staff`, `staff_roles`, `staff_tasks`, `staff_shifts` |
| Transakcije | Pregled prodaje | `/module/payments/transactions` | `transactions`, `refunds` |
| Izveštaji | Izveštavanje | `/module/reports/...` | pogledi `point_balances`, `item_amounts`, `refund_details` |

**[POPUNITI]** Uskladite nazive procesa sa nazivima sa vaših dijagrama tokova podataka.

## CRUD operacije

| Operacija | Primer u aplikaciji | Poslovno pravilo |
|---|---|---|
| Create | Nova kategorija, proizvod, član, kupovina, smena | Ime je obavezno, a duplikat kategorije se odbija. Smene se ne smeju preklapati. |
| Read | Spiskovi proizvoda, članova, transakcija i izveštaji | Član vidi samo svoje podatke |
| Update | Izmena kategorije, proizvoda, zaliha i podešavanja | Unos se proverava u Flask obradi pre upisa |
| Delete | Brisanje kategorije (`catalog.py`) | Kategorija se može obrisati samo ako postoji, ako nijedan proizvod nije u njoj („Move products before removing a category.”) i ako je ne koriste kampanje, ponude ni nagrade („Remove the category from promotions and rewards first.”). Proizvod povezan sa nagradom se ne briše, nego arhivira. |

## Pretraga i filtriranje

Pretraga i filteri postoje u katalogu, kategorijama, zalihama, popustima, transakcijama, zaposlenima i izveštajima. Na ekranu transakcija detalji se otvaraju preko broja transakcije (`transaction_id`). Zalihe se filtriraju po prodajnom mestu (`?store=`).

## Dodatne tehnologije

| Tehnologija | Svrha | Gde se koristi |
|---|---|---|
| `qrcode` | QR kod članske kartice | `workspace.py`, funkcija za QR sliku |
| `unittest` | Automatizovane provere poslovnih pravila i graničnih slučajeva | `tests/` |

## Ograničenja

- Plaćanje, dostava, poruke i odobravanja su lokalne simulacije.
- Zahtev za zaboravljenu lozinku je samo prikaz i ne čuva se. Lozinku zaposlenog resetuje administrator.
- Jedan program lojalnosti i fiksna vrednost boda prema pravilima V2.5.
- Početni podaci su probni i ne predstavljaju stvarne osobe.
