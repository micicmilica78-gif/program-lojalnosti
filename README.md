# Program lojalnosti za maloprodaju (V2.5)

Flask aplikacija za vođenje programa lojalnosti u maloprodaji. Prati članove, kupovine, bodove, popuste, nagrade i povraćaje. Podaci se čuvaju u relacionoj bazi MariaDB (MySQL).

- Članovi tima: Božidar Radovanović i Milica Mićić.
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
| `pokreni.py` | Pravi bazu sa probnim podacima ako ne postoji ili je prazna, pa pokreće aplikaciju |
| `install_v25.py` | Instalira bazu sa početnim podacima; bazu šeme 6 ili 7 nadograđuje na šemu 8 |
| `schema_upgrade.py` | Nadogradnja sa šeme 6 ili 7 na šemu 8 (pozivaju je `install_v25.py` i `init_database.py`) |
| `init_database.py` | Pravi praznu bazu bez početnih podataka |
| `verify_v25.py` | Proverava strane ključeve i salda bodova |
| `provision_accounts.py` | Postavlja lozinku ili pravi nalog administratora ili člana |
| `run_demo.py` | macOS: pokreće privatni MariaDB iz XAMPP-a i aplikaciju |
| **Folderi** | |
| `templates/` | Jinja2 šabloni: `auth/` (prijava), `components/` (meni i zajednički delovi), `modules/<celina>/` (ekrani glavnog interfejsa), `program/` (ekrani programa lojalnosti), `course/` (dodatni interfejs) |
| `static/` | `css/<celina>/` i `js/<celina>/` po istim celinama kao šabloni, `img/` za ikonice |
| `database/` | Šema baze (`schema.sql`) i početni podaci (`loyalty_xampp.sql`, `loyalty_v25_r6.sql`) |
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

### 4. Kreiranje baze i pokretanje

U XAMPP Control Panelu mora da bude pokrenut **MySQL**. Zatim u korenu projekta:

```bash
python pokreni.py
```

Skripta uvozi [database/loyalty_xampp.sql](database/loyalty_xampp.sql) ako baza `loyalty_v25_r6` ne postoji ili je prazna, i zatim pokreće aplikaciju. Bazu koja već ima podatke ne menja, pa se ista komanda koristi i za svako sledeće pokretanje. Početni podaci su probni: 200 članova, 300 kupovina, 500 stavki i 112 povraćaja. Sve adrese e-pošte su na domenu `example.test`.

- Glavni interfejs: http://127.0.0.1:5000/
- Dodatni interfejs: http://127.0.0.1:5000/course/

Aplikacija se zaustavlja sa Ctrl+C.

### 5. Drugi načini

- **phpMyAdmin:** izaberite **Import** i fajl [database/loyalty_xampp.sql](database/loyalty_xampp.sql), koji sam pravi bazu `loyalty_v25_r6` u šemi 8. Uvoz zamenjuje postojeće tabele te baze.
- **`python install_v25.py`:** uvozi [database/loyalty_v25_r6.sql](database/loyalty_v25_r6.sql), nadograđuje ga na šemu 8 i ne prepisuje postojeću bazu. Šalje ceo fajl u jednom paketu, pa server mora da ima `max_allowed_packet` veći od veličine fajla (oko 1,3 MB). XAMPP na Windowsu podrazumevano ima 1 MB, pa tamo koristite `pokreni.py`.
- **Samo pokretanje, bez provere baze:** `python -m flask --app app run --port 5055`, adresa http://127.0.0.1:5055/.

Opciona provera veza i salda bodova u bazi:

```bash
python verify_v25.py
```

Podaci ostaju sačuvani u bazi i posle ponovnog pokretanja.

Na macOS računaru sa instaliranim XAMPP-om postoji i pomoćna skripta `python run_demo.py`. Ona pokreće zaseban, privatan MariaDB server, instalira bazu pri prvom pokretanju i pokreće aplikaciju. Ctrl+C zaustavlja i aplikaciju i bazu.

### 6. Probni nalozi

Posle koraka 4 možete se prijaviti kao administrator `admin` sa probnom lozinkom `1234`.

Početni podaci sadrže i naloge članova (npr. `milica`), ali njihove lozinke nisu navedene, pa ih za probu postavite sami. Kod uvoza preko `install_v25.py` to važi i za nalog `admin`. Sledeća komanda postavlja novu lozinku administratoru sa ID 1:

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

Plaćanje, dostava, slanje poruka i odobravanja su lokalne simulacije. Aplikacija nije povezana sa stvarnim platnim servisom ni sa servisom za slanje poruka. Zahtev za zaboravljenu lozinku je samo prikaz i ne čuva se. Lozinku zaposlenog resetuje administrator. Detalji o obimu su u [docs/PROJEKAT.md](docs/PROJEKAT.md).
