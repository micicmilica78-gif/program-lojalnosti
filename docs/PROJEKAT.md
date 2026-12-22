# Informacioni sistem za program lojalnosti

## Problem i cilj

Maloprodajna radnja prodaje robu u prodavnici i preko digitalnih kanala. Član pri kupovini dobija bodove koje kasnije može da iskoristi za popust ili nagradu. Ako vrati samo jednu stavku računa, radnja mora da utvrdi koliko je bodova donela upravo ta stavka. Isti račun poslat dva puta ne sme da donese dvostruke bodove.

Sistem čuva stavke računa, promene bodova, iskorišćene pogodnosti i povraćaje. Administrator može da proveri promet i veze između zapisa, zaposleni vidi dodeljeni posao, a član može da proveri poreklo svog salda.

## Korisnici i pristup

| Korisnik | Radnje | Primer ograničenja |
|---|---|---|
| Administrator | Vodi katalog, članove, zalihe i zaposlene. Evidentira kupovine, bira pravila programa i prati izveštaje. | Na `/manage/Administrators` pristupne podatke menja samo za svoj nalog. Postupci koji traže nezavisno odobrenje zahtevaju drugog ovlašćenog korisnika. |
| Zaposleni | Na `/employee` i `/course/home` pregleda dodeljene smene i zadatke i označava završene zadatke. | Zaposleni ne dobija pristup administratorskim ekranima niti tuđim članskim podacima. |
| Član | Na `/account` pregleda karticu, kupovine i bodove. Na dodatnom interfejsu vidi svoju aktivnost i može da zatraži nagradu. | Pristupa svojim podacima. Suspenzija člana prekida pristup i preko već otvorene sesije. |
| Kupac bez članstva | Učestvuje u kupovini koju evidentira operater. | Račun gosta ne donosi članske bodove. Gostu za tu kupovinu nije potreban nalog. |

Glavna prijava je na `/`, a prijava za dodatni interfejs na `/course/`. Interfejsi imaju zasebne kolačiće sesije. Oba koriste istu bazu, pa se kupovina iz jednog vidi u drugom. Poslovne uloge na obrascima za rad operatera određuju raspoložive radnje u programu. Nalozi zaposlenih sa sopstvenom prijavom služe za dodeljene zadatke i smene.

## Obim realizacije

| Oblast | Obim | Razlog |
|---|---|---|
| Članstvo i kartice | Registracija, status, nivoi, saglasnosti, članska kartica i istorija | Pravila obračuna i dostupnost pogodnosti zavise od identiteta i članstva. |
| Katalog i zalihe | Proizvodi, kategorije, cene, prodajni kanali, količine i rezervacije | Pre zaključenja kupovine proverava se da li roba može da se proda. |
| Prodaja i lojalnost | Ponuda, račun, povraćaj, bodovi, kampanje, popusti i nagrade | Svaka promena salda mora biti objašnjiva, uključujući delimičan povraćaj. |
| Organizacija rada i kontrole | Zaposleni, smene, zadaci, odobravanja, evidencija aktivnosti i izveštaji | Za poslovne odluke i proveru grešaka potrebni su odgovornost i istorija. |
| Plaćanje i isporuka | Simuliraju se uspešno, odbijeno i neizvesno plaćanje i statusi isporuke. | Tok zaliha i bodova može da se proveri lokalno, bez prenosa novca i stvarne pošiljke. |
| Poruke i obaveštenja | Sadržaj, saglasnosti i status slanja čuvaju se lokalno. | Provera pravila komunikacije ne zahteva slanje poruka stvarnim primaocima. |
| Zaboravljena lozinka | Zahtev na ekranu za prijavu je samo prikaz i ne čuva se. | Lozinku zaposlenog resetuje administrator na `/staff-accounts`. |
| Organizacija prodavca | Jedan program lojalnosti, više prodajnih kanala, iznosi u RSD. | Pravila članstva, budžet i zajednički saldo pripadaju istom prodavcu. |
| Nabavka od dobavljača i finansijsko knjigovodstvo | Izvan obima. Evidentiraju se raspoložive zalihe i prodaja. | Naručivanje robe od dobavljača i knjiženje u glavnoj knjizi pripadaju drugim poslovnim procesima. |

## Modeli

- Dijagram konteksta: [kontekst.jpg](modeli/kontekst.jpg)
- Dijagram tokova podataka, prvi nivo: [dtp_nivo1.jpg](modeli/dtp_nivo1.jpg)
- Drugi nivo: obrada članova: [dtp_nivo2_obrada_clanova.jpg](modeli/dtp_nivo2_obrada_clanova.jpg)
- Drugi nivo: upravljanje benefitima i nagradama programa: [dtp_nivo2_benefiti_i_nagrade.jpg](modeli/dtp_nivo2_benefiti_i_nagrade.jpg)
- Drugi nivo: obrada transakcija, popusta i nagrada: [dtp_nivo2_transakcije_i_bodovi.jpg](modeli/dtp_nivo2_transakcije_i_bodovi.jpg)
- Drugi nivo: izveštavanje: [dtp_nivo2_izvestavanje.jpg](modeli/dtp_nivo2_izvestavanje.jpg)
- ER model: [er_model.jpg](modeli/er_model.jpg)

### Od ER modela do baze

| Entitet u ER modelu | U bazi | Prilagođavanje |
|---|---|---|
| Članovi | `members` | `status_naloga` i `status_clanstva` spojeni su u `member_status`. |
| Članske kartice | `membership_cards` | Bez izmene |
| Korisnički nalozi | `user_accounts` | Nalozi članova. Podaci za prijavu administratora su u `administrators`. |
| Administratori | `administrators` | Dodati korisničko ime i hash lozinke |
| Nivoi članstva | `membership_tiers` | `uslov` je `minimum_spend`; dodat rođendanski bonus |
| Pravila obračuna | `calculation_rules` | Bez izmene |
| Prodajni kanali | `sales_channels` | Bez izmene |
| Transakcije | `transactions` | Dodate stavke računa u `transaction_items` |
| Evidencija bodova | pogled `points_ledger` | Podaci su u `point_changes`, a dodele i trošenje u `point_grants` i `point_allocations` |
| Popusti | pogled `discounts` | Podaci su u `discount_offers` |
| Iskorišćeni popusti | pogled `redeemed_discounts` | Podaci su u `discount_claims` |
| Nagrade | `rewards` | Dodat proizvod koji se dodeljuje (`sku`) |
| Iskorišćene nagrade | pogled `redeemed_rewards` | Podaci su u `reward_claims` |
| Povraćaji | `refunds` | Povraćaj se vezuje i za pojedinačnu stavku |
| Izveštaji | `reports` | Bez izmene |

Baza je šira od ER modela. Dodate su tabele za katalog i zalihe (`products`, `product_categories`, `product_inventory`), jer obračun bodova i povraćaj rade po stavkama računa, i tabele za zaposlene (`staff`, `staff_roles`, `staff_tasks`, `staff_shifts`), zbog kontrole pristupa. Tabele dodela i trošenja bodova nastale su da bi svako stanje bodova moglo da se objasni.

### Procesi sa dijagrama i realizacija

| Proces (prvi nivo) | Postupci u aplikaciji |
|---|---|
| Obrada članova | Registracija i pregled člana, članska kartica |
| Upravljanje benefitima i nagradama programa | Ponude i kampanje, nagrade i popusti, pravila obračuna |
| Obrada transakcija, popusta i nagrada | Obračun na kasi, kupovina i dodela bodova, korišćenje pogodnosti, povraćaj |
| Izveštavanje | Analiza i kontrola, evidencija izveštaja |

Prijava, održavanje kataloga i zaliha i raspored rada zaposlenih nisu na dijagramima. Dodati su jer su potrebni za kupovinu i kontrolu pristupa.

## Kupovina, bodovi i povraćaj

1. Operater identifikuje aktivnog člana, bira proizvod i količinu. Program proverava karticu kada se koristi skeniranje, cenu, primenljive ponude i raspoloživu količinu.
2. Program priprema obračun. Pre potvrde ponovo proverava uslove. Rezervacija štiti robu i izabrane bodove dok se plaćanje ne razreši.
3. Posle uspešne kupovine čuvaju se račun, njegove stavke i promene zaliha. Bodovi se obračunavaju za odgovarajuće stavke prema pravilima i nivou člana. Ponovna potvrda istog zahteva ne stvara drugi račun.
4. Član može iskoristiti raspoložive bodove. Dodele i njihovo korišćenje ostaju povezani sa promenama u knjizi bodova.
5. Kod povraćaja operater bira stavku i unosi razlog. Sistem koriguje bodove te stavke i po izboru vraća proizvod na zalihu. Čuva se veza povraćaja sa originalnom prodajom. Ponovni povraćaj iste stavke se odbija.

**Primer iz testa.** Član prvog nivoa bez početnih bodova kupuje dva proizvoda po 60.000 RSD. Uz početnu stopu od 2% dobija 2.400 bodova. Posle povraćaja jedne stavke ostaje 1.200 bodova. Ako je pre prodaje bilo 12 komada i vraćeni komad je ponovo na stanju, konačna zaliha je 11. [Evidencija provere](PROVERE.md#kupovina-i-povraćaj) opisuje i neuspešne pokušaje.

## Veza poslovnih postupaka, ekrana i baze

| Postupak | Primer Flask rute | Glavni podaci |
|---|---|---|
| Prijava i provera statusa | `/`, `/course/` | `administrators`, `staff`, `members`, `user_accounts` |
| Registracija i pregled člana | `/module/customers/register`, `/course/manage/members`, `/account` | `members`, `membership_tiers`, `membership_history`, `user_accounts` |
| Održavanje kataloga | `/module/items/categories`, `/module/items/item-library` | `product_categories`, `products`, `brands` |
| Pregled i promena zaliha | `/module/items/inventory`, `/course/manage/stock` | `product_inventory`, `sales_channels`, `products` |
| Ponude i kampanje | `/module/items/discounts`, `/module/items/promotions` | `price_offers`, `offer_targets`, `offer_channels`, `campaigns` |
| Obračun na kasi | `/module/payments/pos` | `card_scans`, `checkout_quotes`, `quote_items`, `calculation_rules` |
| Kupovina i dodela bodova | `/course/manage/purchase`, `/module/payments/pos` | `transactions`, `transaction_items`, `point_changes`, `point_grants` |
| Korišćenje pogodnosti | `/module/payments/cart`, `/course/rewards/<offer_id>/redeem` | `point_allocations`, `discount_claims`, `reward_claims`, `rewards` |
| Pregled prometa i povraćaj | `/module/payments/transactions`, `/module/payments/orders/all`, `/course/manage/refund` | `transactions`, `transaction_items`, `refunds`, `point_changes` |
| Raspored rada | `/course/manage/staff`, `/course/manage/tasks`, `/course/manage/shifts` | `staff`, `staff_roles`, `staff_tasks`, `staff_shifts` |
| Analiza i kontrola | `/module/reports/sales-summary`, `/module/reports/reconciliation` | Podaci o računima, povraćajima i promenama bodova. Za kontrolu služe i pogledi `points_ledger` i `point_balances`. |
| Evidencija izveštaja | `/manage/Reports` | Zapisi u `reports` mogu se uređivati. Analitički ekrani gore prikazuju izračunate rezultate. |

## Primer održavanja podataka

Kategorije prikazuju sve četiri CRUD operacije na istom ekranu.

| Operacija | Radnja | Provera i rezultat |
|---|---|---|
| Kreiranje | **Create Category** | Naziv posle uklanjanja okolnih razmaka mora imati od 1 do 100 znakova. Status je `Active` ili `Inactive`. Isti naziv sa drugim rasporedom velikih i malih slova se odbija. |
| Čitanje | **Search categories** i detalji | Pretraga po nazivu, identifikatoru ili opisu može da se kombinuje sa filterom statusa i sortiranjem po nazivu ili broju proizvoda. |
| Izmena | **Edit Category → Save Changes** | Pri preimenovanju ostaje isti `category_id`. Proizvodi, kampanje i nagrade ostaju povezani sa kategorijom. |
| Brisanje | **Delete Category** | Brisanje zahteva postojeću kategoriju bez proizvoda i veza sa kampanjama, ponudama ili nagradama. Ponavljanje brisanja prijavljuje nepostojeću kategoriju. |

### Od obrasca do baze

[app.py](../app.py) za GET zahteve prikazuje [šablon kategorija](../templates/modules/items/categories.html) i podatke iz `workspace.current()`. [JavaScript](../static/js/items/categories.js) filtrira već učitane podatke i proverava unos u formi. Server zasebno proverava prijavu, CSRF token i vrednosti iz POST zahteva.

[save_catalog](../catalog.py) proverava poslovna pravila. [Repository](../database.py) i [normalized_catalog.py](../normalized_catalog.py) koriste klasu `ProductCategory` iz [models.py](../models.py). Posle uspešnog upisa server preusmerava na spisak. [workspace.py](../workspace.py) završava transakciju i čuva povezane promene. Za neuspešan zahtev koji ostavi otvorenu transakciju sledi poništavanje izmena. U drugim poslovnim postupcima, na primer pri sumnjivom skeniranju, može ostati evidencija odbijenog pokušaja.

## Tehnologije i način čuvanja podataka

| Tehnologija | Primena |
|---|---|
| Python, Flask i Jinja2 | Poslovna logika, HTTP rute, sesije i generisanje HTML stranica na serveru |
| HTML, CSS i JavaScript | Obrasci, tabele, dijalozi, pretraga, filteri i prikaz izveštaja |
| MariaDB, SQLAlchemy ORM 2 i PyMySQL | Trajno čuvanje, ključevi, ograničenja, transakcije i mapiranje tabela u Python klase |
| Werkzeug i itsdangerous | Provera lozinki, povezivanje aplikacija preko WSGI i potpisivanje tokena kartice |
| qrcode | Prikaz QR koda kartice kao SVG slike na `/card/<mid>` |
| zoneinfo i tzdata | Obračun poslovnog dana u zoni `Europe/Belgrade` i podaci o vremenskim zonama |
| unittest i Flask test klijent | Ponovljive provere poslovnih pravila, HTTP odgovora i stanja probne baze |

Šema 8 ima 61 tabelu i 9 pogleda. Svaka tabela i svaki pogled imaju zasebnu klasu. Pogledi služe za čitanje. SQL skripte održavaju strukturu baze, a administrativne provere čitaju stvarne ključeve iz MariaDB. `ProgramStore.load()` zaključava red podešavanja programa dok traje poslovna transakcija. Time se sprečava da dve kase istovremeno potroše iste bodove. Posledica je da druga takva operacija čeka završetak prve.

Detaljniji opis nalazi se u [arhitekturi](ARCHITECTURE.md) i [popisu tabela i ključeva](DATABASE_MODEL.md). Za pokretanje pogledati [README](../README.md).
