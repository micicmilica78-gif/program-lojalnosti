# Program lojalnosti za maloprodaju (V2.5)

Flask aplikacija za vođenje programa lojalnosti u maloprodaji. Prati članove, kupovine, bodove, popuste, nagrade i povraćaje. Podaci se čuvaju u relacionoj bazi MariaDB (MySQL).

- Tehnologije: Python, Flask, Jinja2, HTML, CSS, vanilla JavaScript, MariaDB preko biblioteke PyMySQL.
- Opis problema, korisnika, izabranog obima i veze sa modelima: [docs/PROJEKAT.md](docs/PROJEKAT.md).
- Model baze (tabele, ključevi, veze): [docs/DATABASE_MODEL.md](docs/DATABASE_MODEL.md) i [database/schema.sql](database/schema.sql).
- Evidencija provera i graničnih slučajeva: [docs/PROVERE.md](docs/PROVERE.md).
- Doprinos članova i lista zadataka: [docs/DOPRINOS.md](docs/DOPRINOS.md).

## Struktura

Python fajlovi su u korenu projekta, grupisani po nameni:

| Putanja | Sadržaj |
|---|---|
| **Aplikacija i pristup** | |
| `app.py` | Ulazna tačka: konfiguracija, navigacija modula i rute administratorskog interfejsa. Na `/course/` uključuje dodatni interfejs. |
| `workspace.py` | Zajedničke rute i forme (kasa, članovi, porudžbine) i jedna transakcija baze po zahtevu |
| `account_auth.py` | Prijava administratora i članova, CSRF zaštita i nalog člana |
| `staff_accounts.py` | Nalozi zaposlenih i dodeljeni zadaci |
| `access.py` | Uloge operatera i radnje koje svaka uloga sme da izvrši |
| `settings_service.py` | Podešavanja naloga administratora |
| `db_management.py` | Pregled tabela baze na `/manage` (izmena samo za administratore i izveštaje; korisničko ime i lozinku administrator menja samo na svom nalogu) |
| **Dodatni interfejs `/course/`** | |
| `course_app.py` | Ekrani za članove, zaposlene i administratora |
| `course_service.py`, `course_advanced.py` | Radnje, odobravanja i izveštaji dodatnog interfejsa nad istim programom |
| `course_data.py` | Veza sa bazom i pomoćne funkcije za forme dodatnog interfejsa |
| **Poslovna pravila** | |
| `loyalty.py` | Pravila V2.5: bodovi, nivoi članstva, popusti, nagrade i povraćaji |
| `program_actions.py` | Obrada formi programa lojalnosti |
| `program_reports.py` | Izveštaji i poslovne kontrole |
| `catalog.py` | Katalog proizvoda i kategorije (CRUD) |
| **Rad sa bazom** | |
| `database.py` | Povezivanje na bazu i spisak dozvoljenih tabela |
| `loyalty_service.py` | Učitava program iz baze i čuva sve izmene u jednoj transakciji |
| `membership_store.py` | Članovi, dodele bodova i knjiga bodova |
| `sales_store.py` | Kupovine, stavke i ponude na kasi |
| `offers_store.py` | Kampanje, ponude, nagrade i podešavanja programa |
| `operations_store.py` | Saglasnosti, zahtevi podrške, recenzije i operativni zapisi |
| `records.py`, `relational_sections.py`, `normalized_catalog.py` | Pomoćne funkcije za redove tabela, nivoe i povraćaje, i preslikavanje kataloga na tabele |
| **Skripte** | |
| `install_v25.py` | Instalira bazu sa početnim podacima; bazu šeme 6 ili 7 nadograđuje na šemu 8 |
| `schema_upgrade.py` | Nadogradnja sa šeme 6 ili 7 na šemu 8 (pozivaju je `install_v25.py` i `init_database.py`) |
| `init_database.py` | Pravi praznu bazu bez početnih podataka |
| `verify_v25.py` | Proverava strane ključeve i salda bodova |
| `provision_accounts.py` | Postavlja lozinku ili pravi nalog administratora ili člana |
| `run_demo.py` | macOS: pokreće privatni MariaDB iz XAMPP-a i aplikaciju |
| **Folderi** | |
| `templates/` | Jinja2 šabloni: `auth/` (prijava), `components/` (meni i zajednički delovi), `modules/<celina>/` (ekrani glavnog interfejsa), `program/` (ekrani programa lojalnosti), `course/` (dodatni interfejs) |
| `static/` | `css/<celina>/` i `js/<celina>/` po istim celinama kao šabloni, `img/` za ikonice |
| `database/` | Šema baze (`schema.sql`) i početni podaci (`loyalty_v25_r6.sql`) |
| `tests/` | Automatizovani testovi; `fixtures/` sadrži probne podatke za testove bez baze |
| `docs/` | Dokumentacija projekta |

## Pokretanje iz novog foldera

### 1. Preduslovi

- Python 3.11 ili noviji.
- MariaDB 10.6+ ili MySQL 8. Najjednostavnije je instalirati [XAMPP](https://www.apachefriends.org/) i u XAMPP Control Panelu pokrenuti modul **MySQL**. XAMPP podrazumevano koristi korisnika `root` bez lozinke na portu 3306, što su i podrazumevana podešavanja aplikacije.

### 2. Virtuelno okruženje i zavisnosti

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Konfiguracija

Ako baza radi sa XAMPP podrazumevanim podešavanjima, ovaj korak se preskače. U suprotnom postavite promenljive okruženja pre sledećih koraka:

| Promenljiva | Podrazumevano | Značenje |
|---|---|---|
| `LOYALTY_DB_HOST` | `127.0.0.1` | Adresa servera baze |
| `LOYALTY_DB_PORT` | `3306` | Port servera baze |
| `LOYALTY_DB_USER` | `root` | Korisnik baze |
| `LOYALTY_DB_PASSWORD` | prazno | Lozinka korisnika baze |
| `LOYALTY_DB_NAME` | `loyalty_v25_r6` | Ime baze |
| `LOYALTY_SESSION_SECRET` | nasumično pri svakom pokretanju | Tajni ključ za Flask sesije |

### 4. Kreiranje baze i početni podaci

```bash
python install_v25.py
```

Skripta kreira bazu `loyalty_v25_r6` iz fajla [database/loyalty_v25_r6.sql](database/loyalty_v25_r6.sql) i proverava da je šema ispravna. Pre uvoza proverava SHA-256 fajla. Postojeću bazu ne prepisuje, pa je ponovno pokretanje bezbedno. Početni podaci su sačuvani u šemi 7, pa ih skripta odmah posle uvoza nadograđuje na šemu 8. Bazu instaliranu u ranijoj šemi 6 ili 7 nadograđuje na šemu 8 bez gubitka podataka (vidi [database/README.md](database/README.md)). Početni podaci su probni: 200 članova, 300 kupovina, 500 stavki i 112 povraćaja. Sve adrese e-pošte su na domenu `example.test`.

Opciona provera veza i salda bodova u bazi:

```bash
python verify_v25.py
```

Umesto skripte, bazu možete uvesti i iz fajla [database/loyalty_xampp.sql](database/loyalty_xampp.sql): u phpMyAdmin-u (XAMPP) izaberite **Import** i taj fajl. Fajl pravi bazu `loyalty_v25_r6` u šemi 8 sa istim probnim podacima, a administrator `admin` ima lozinku `1234`.

### 5. Pokretanje

```bash
python -m flask --app app run --port 5055
```

- Glavni interfejs: http://127.0.0.1:5055/
- Dodatni interfejs: http://127.0.0.1:5055/course/

Podaci ostaju sačuvani u bazi i posle ponovnog pokretanja.

Na macOS računaru sa instaliranim XAMPP-om postoji i pomoćna skripta `python run_demo.py`. Ona pokreće zaseban, privatan MariaDB server, instalira bazu pri prvom pokretanju i pokreće aplikaciju. Ctrl+C zaustavlja i aplikaciju i bazu.

### 6. Probni nalozi

Početni podaci sadrže naloge administratora (npr. `admin`) i članova (npr. `milica`), ali lozinke nisu navedene ovde. Lozinku za probu postavite sami. Sledeća komanda postavlja novu lozinku postojećem administratoru sa ID 1 (korisničko ime `admin`):

```bash
python provision_accounts.py --admin-id 1 --username admin
```

Novi administrator se dodaje ovako:

```bash
python provision_accounts.py --username proba --email proba@example.test
```

Lozinka se unosi dva puta i mora imati bar 8 znakova. Za nalog člana koristite `--member-id <ID> --username <ime>`.

Na `/manage/Administrators` administrator menja korisničko ime i lozinku samo na svom nalogu. Administrator dodat tamo nema podatke za prijavu dok ih ne postavi `provision_accounts.py`. Tako jedna osoba ne može da se prijavi kao drugi administrator i sama prođe proveru nezavisnog odobrenja.

## Testovi

```bash
python -m unittest discover -s tests -t .
```

Bez baze se izvršava 73 testa, a 23 testa sa bazom se preskaču. Za sve testove napravite praznu probnu bazu čije ime počinje sa `rs_test` i postavite obe promenljive na isto ime. Testovi upisuju podatke, pa nikad ne koristite pravu bazu:

```bash
LOYALTY_DB_NAME=rs_test_proba LOYALTY_TEST_DATABASE=rs_test_proba python -m unittest discover -s tests -t .
```

Na Windowsu u PowerShellu prvo izvršite `$env:LOYALTY_DB_NAME="rs_test_proba"; $env:LOYALTY_TEST_DATABASE="rs_test_proba"`, pa zatim komandu za testove.

## Ograničenja

Plaćanje, dostava, slanje poruka i odobravanja su lokalne simulacije. Aplikacija nije povezana sa stvarnim platnim servisom ni sa servisom za slanje poruka. Detalji o obimu su u [docs/PROJEKAT.md](docs/PROJEKAT.md).
