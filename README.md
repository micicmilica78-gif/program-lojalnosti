# Program lojalnosti za maloprodaju

Flask aplikacija povezuje članove, katalog, kupovine, povraćaje i bodove. Na osnovu stavki računa može se pratiti koliko je bodova član dobio, koliko je iskoristio i zašto se stanje promenilo. Glavni i dodatni interfejs koriste istu MariaDB bazu i isti skup poslovnih pravila V2.5.

Članovi tima: Božidar Radovanović i Milica Mićić.

- [Opis projekta](docs/PROJEKAT.md) objašnjava korisnike, obim, poslovne tokove, ekrane i tehnologije.
- [Doprinos članova](docs/DOPRINOS.md) navodi podelu rada.
- [Evidencija provera](docs/PROVERE.md) sadrži ulaze, očekivane i stvarne rezultate, promene u bazi i ponovljene provere.
- [Instalacija i nadogradnja baze](database/README.md) i [opis tabela i ključeva](docs/DATABASE_MODEL.md) dopunjuju uputstvo za pokretanje.
- [Arhitektura](docs/ARCHITECTURE.md) i [stilovi interfejsa](docs/DESIGN_SYSTEM.md) opisuju organizaciju koda.

## Pokretanje iz svežeg klona

Za lokalnu proveru potrebni su Git, Python sa modulom `venv` i pokrenut MariaDB server. Preporučuje se Python 3.11 ili noviji. Proverena kombinacija je Python 3.14.6 i MariaDB 10.11.19 na macOS-u. Uz XAMPP pokrenite servis **MySQL** ako je to vaša instalacija MariaDB. Aplikacija koristi serverske šablone i običan JavaScript pa nema posebnog koraka za pravljenje interfejsa.

### 1. Preuzmite radnu kopiju

Pokrenite sledeće komande u folderu u kom želite projekat. Ako već imate svež klon, otvorite terminal u folderu sa `app.py` i nastavite od koraka 2.

```sh
git clone https://github.com/micicmilica78-gif/program-lojalnosti.git
cd program-lojalnosti
git status --short
```

### 2. Instalirajte zavisnosti

Na macOS-u i Linuxu koristite sledeće komande.

```sh
python3 -m venv .venv
source .venv/bin/activate
```

U Windows PowerShell-u koristite sledeće komande.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Ako PowerShell javi da je pokretanje skripti onemogućeno, preskočite aktivaciju i u narednim komandama umesto `python` pišite `.\.venv\Scripts\python.exe`.

Posle aktivacije okruženja na oba sistema proverite verziju Pythona i instalirajte pakete iz [requirements.txt](requirements.txt).

```sh
python --version
python -m pip install -r requirements.txt
python -m pip check
```

### 3. Izaberite zasebnu bazu

**Za prvu probu izaberite novo ime baze.** Instalaciona skripta sama pravi bazu. Korisnik MariaDB mora imati dozvole za kreiranje baze, tabela, pogleda i upis podataka. Ako `loyalty_demo` već postoji, izaberite drugo slobodno ime. Koristite isti terminal do kraja pokretanja.

Na macOS-u i Linuxu postavite ime ovako.

```sh
export LOYALTY_DB_NAME=loyalty_demo
```

U PowerShell-u postavite ime ovako.

```powershell
$env:LOYALTY_DB_NAME = "loyalty_demo"
```

Ostale promenljive postavite na isti način ako se lokalna podešavanja razlikuju od podrazumevanih. Promenljive čita Python iz okruženja procesa. Lozinka za MariaDB i lozinka za prijavu u aplikaciju imaju različite namene.

| Promenljiva | Podrazumevana vrednost | Namena |
|---|---|---|
| `LOYALTY_DB_NAME` | `loyalty_v25_r6` | Baza koju koriste aplikacija i skripte |
| `LOYALTY_DB_HOST` | `127.0.0.1` | Adresa MariaDB servera |
| `LOYALTY_DB_PORT` | `3306` | TCP port |
| `LOYALTY_DB_USER` | `root` | Lokalni korisnik MariaDB |
| `LOYALTY_DB_PASSWORD` | prazna | Lozinka za MariaDB ako je postavljena |
| `LOYALTY_DB_SOCKET` | bez vrednosti | Putanja do Unix soketa za vezu bez TCP-a |
| `LOYALTY_SESSION_SECRET` | nasumičan pri pokretanju | Ključ sesije. Bez stalnog ključa prijavite se ponovo posle restarta. |

### 4. Instalirajte probne podatke i aktivirajte naloge

```sh
python install_v25.py
python verify_v25.py
python provision_accounts.py --admin-id 1 --username admin
```

Prva komanda proverava kontrolnu sumu [probnih podataka](database/loyalty_v25_r6.sql), uvozi šemu 7 i nadograđuje je na šemu 8. U početnom skupu je 107 kategorija, 200 članova, 300 kupovina, 500 stavki i 112 povraćaja. Provera prolazi kroz 128 stranih ključeva i poredi salda sa promenama bodova. Ponovni poziv instalacije zadržava podatke. Za postojeću bazu prethodno pročitajte [uputstvo o nadogradnji](database/README.md).

Probni nalozi nemaju aktivne lozinke u repozitorijumu. Za korisnika `admin` unesite istu lozinku dva puta, najmanje osam znakova. Unos se ne prikazuje u terminalu. Za pristup u ulozi člana postavite zasebnu lozinku sledećom komandom.

```sh
python provision_accounts.py --member-id 1 --username milica
```

Ove komande menjaju pristup izabranom nalogu u trenutno odabranoj bazi. Potrebne su samo za prvo podešavanje ili namernu promenu lozinke. Za proveru zaposlenog administrator može da napravi nalog na `/staff-accounts`. Za instalaciju bez probnih članova i kupovina postoji [poseban postupak](database/README.md#prazna-baza).

### 5. Pokrenite aplikaciju

```sh
python -m flask --app app run --host 127.0.0.1 --port 5055
```

Otvorite [glavnu prijavu](http://127.0.0.1:5055/) ili [dodatni interfejs](http://127.0.0.1:5055/course/). Prijave su odvojene. Ako je port zauzet, izaberite slobodan port u komandi i u adresi. Zaustavite server pomoću `Ctrl+C`. Kada otvorite novi terminal, ponovo aktivirajte okruženje i postavite promenljive za istu bazu pre pokretanja.

### 6. Proverite ispravan i neispravan unos

1. Probajte pogrešnu lozinku za `admin`. Posle odbijanja prijavite se ispravnom lozinkom.
2. Otvorite **Items → Categories → Create Category**. Upišite `Kontrola klona`, ostavite status `Active` i sačuvajte. Pronađite kategoriju preko **Search categories**.
3. Pokušajte da dodate `KONTROLA KLONA`. Aplikacija odbija duplikat. Broj kategorija na svežoj bazi ostaje 108.
4. Zaustavite Flask, ponovite komandu iz koraka 5 i prijavite se. Proverite da je kategorija sačuvana. Izaberite **Edit Category**, promenite ime, zatim obrišite praznu kategoriju preko **Delete Category**. Broj se vraća na 107.
5. Za primer kupovine i povraćaja pogledajte [proveru poslovnog toka](docs/PROVERE.md#kupovina-i-povraćaj).

## Testovi

Iz korena projekta sa aktivnim virtuelnim okruženjem, bez podešene promenljive `LOYALTY_TEST_DATABASE`, pokrenite sledeću komandu.

```sh
python -m unittest discover -s tests -t .
```

Od 104 otkrivena testa 74 rade bez servera baze, a 30 se preskače. Za svih 104 testa potrebna je MariaDB. **Testovi upisuju podatke.** Izaberite posebno, nekorišćeno ime koje počinje sa `rs_test`. Obe promenljive moraju imati istu vrednost. Testovi pripremaju šemu. Ne koristite radnu bazu.

Na macOS-u i Linuxu sledeća komanda menja ime baze samo za trajanje testa.

```sh
LOYALTY_DB_NAME=rs_test_proba LOYALTY_TEST_DATABASE=rs_test_proba python -m unittest discover -s tests -t .
```

U PowerShell-u sačuvajte prethodne vrednosti i vratite ih posle provere.

```powershell
$oldDb = $env:LOYALTY_DB_NAME
$oldTest = $env:LOYALTY_TEST_DATABASE
try {
    $env:LOYALTY_DB_NAME = "rs_test_proba"
    $env:LOYALTY_TEST_DATABASE = "rs_test_proba"
    python -m unittest discover -s tests -t .
} finally {
    $env:LOYALTY_DB_NAME = $oldDb
    $env:LOYALTY_TEST_DATABASE = $oldTest
}
```

## Organizacija projekta

| Putanja | Odgovornost |
|---|---|
| [app.py](app.py), [workspace.py](workspace.py) | Flask aplikacija, navigacija, rute, transakcija po poslovnom zahtevu |
| [account_auth.py](account_auth.py), [access.py](access.py), [staff_accounts.py](staff_accounts.py) | Prijava, ovlašćenja, zaposleni i zadaci |
| [course_app.py](course_app.py), `course_service.py`, `course_data.py`, `course_advanced.py` | Interfejs `/course/` i njegovi poslovni postupci |
| [loyalty.py](loyalty.py), `catalog.py`, `program_actions.py`, `program_reports.py`, `settings_service.py` | Obračun bodova, katalog, komande, izveštaji i podešavanja |
| [models.py](models.py), [database.py](database.py), [orm.py](orm.py), `sql_access.py` | SQLAlchemy klase za 61 tabelu i 9 pogleda, sesije i veza sa MariaDB |
| [loyalty_service.py](loyalty_service.py), `*_store.py`, `normalized_catalog.py`, `records.py`, `relational_sections.py` | Učitavanje i čuvanje članstva, prodaje, kataloga i ponuda |
| [db_management.py](db_management.py) | Administratorski pregled dozvoljenih tabela |
| [templates/](templates/), [static/](static/) | Jinja2 šabloni, CSS, JavaScript i slike, organizovani po modulima |
| [database/](database/), `install_v25.py`, `init_database.py`, `schema_upgrade.py`, `verify_v25.py` | Šema, početni podaci, instalacija, migracije i kontrola baze |
| [provision_accounts.py](provision_accounts.py), [run_demo.py](run_demo.py) | Postavljanje naloga i opciono lokalno pokretanje uz XAMPP na macOS-u |
| [tests/](tests/), [docs/](docs/) | Testovi, probni podaci za testove i dokumentacija |
