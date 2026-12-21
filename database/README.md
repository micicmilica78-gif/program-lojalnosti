# Baza podataka

Skripte se pokreću iz korena projekta sa aktivnim virtuelnim okruženjem. [Glavno uputstvo](../README.md) objašnjava kako se postavljaju parametri veze. Proverite `LOYALTY_DB_NAME` pre svake instalacije ili promene naloga. Klon sadrži šemu i probne podatke. MariaDB čuva radne izmene u bazi koju izaberete.

| Fajl | Namena |
|---|---|
| [schema.sql](schema.sql) | Šema 8 sa 61 tabelom, 9 pogleda i 128 stranih ključeva |
| [loyalty_v25_r6.sql](loyalty_v25_r6.sql) | Početni skup za demonstraciju, sačuvan u šemi 7 |
| [install_v25.py](../install_v25.py) | Provera kontrolne sume, uvoz podataka u novu bazu i nadogradnja |
| [schema_upgrade.py](../schema_upgrade.py) | Prelazi sa šeme 6 i 7 na šemu 8 |
| [models.py](../models.py) | Deklarativne SQLAlchemy klase za tabele i poglede |
| [verify_v25.py](../verify_v25.py) | Kontrola referenci, promena i salda bodova |

## Baza sa probnim podacima

Izaberite ime baze koja još ne postoji. Nije potrebno prethodno kreirati praznu bazu u phpMyAdmin-u. Pokrenite redom sledeće komande.

```sh
python install_v25.py
python verify_v25.py
python provision_accounts.py --admin-id 1 --username admin
```

Pri prvom uvozu instalaciona skripta proverava SHA-256 fajla, uvozi ga pod izabranim imenom i prelazi na šemu 8. Git zadržava LF završetke redova SQL fajla da bi kontrolna suma ostala ista na različitim sistemima. Kod greške kontrolne sume uporedite fajl sa verzijom iz Git-a pre ponovnog pokušaja.

Početni skup sadrži 200 članova. Lozinke administratora i zaposlenih su uklonjene. Polje za lozinku u `user_accounts` je obavezno, pa je upisana oznaka `!` koja ne važi kao sažetak lozinke. Za probu člana pokrenite `python provision_accounts.py --member-id 1 --username milica`. Skripta traži da unesete lozinku dva puta. Aktivni tokeni članskih kartica i ključ za njihovo potpisivanje nisu preneti u početni skup. Program generiše ključ i čuva ga u podešavanjima prilikom upisa.

## Prazna baza

Za rad bez probnih članova i kupovina izaberite drugo slobodno ime baze. Ovaj postupak priprema šemu 8, tri nivoa članstva, pravila obračuna i prodajne kanale.

```sh
python init_database.py
python provision_accounts.py --username admin --email admin@example.test
python verify_v25.py
```

Kada već postoji šema 8, `install_v25.py` ne učitava naknadno probne podatke preko nje. Za probni skup izaberite novu bazu.

## Postojeća instalacija

Pre nadogradnje radne baze napravite rezervnu kopiju. `install_v25.py` prepoznaje verziju preko `loyalty_schema_version`. Ako pronađe nepovezanu bazu ili nepodržanu verziju, zaustavlja se. Za podržane starije verzije menja strukturu postojeće baze. Ponovni poziv nad šemom 8 proverava instalaciju bez ponovnog uvoza.

1. Prelaz **6 → 7** povezuje kampanju preko `campaigns.category_id`. Kod ponude sa skeniranom karticom član se dobija preko `card_scans`. Ograničenje `chk_quote_member` sprečava upis oba izvora istog podatka.
2. Prelaz **7 → 8** povezuje `rewards` i `reward_history` sa kategorijom preko `matching_category_id`. Pri spajanju statusa članova prioritet ima `account_status` ako se razlikuje od `Active`. U ostalim slučajevima koristi se `membership_status`. Rezultat je `members.member_status`.

Posle nadogradnje pokrenite `python verify_v25.py`. Skripta čita veze iz MariaDB, proverava postoje li zapisi bez roditelja i poredi zbir promena sa stanjem članova. Proveru izvršava u konzistentnom snimku podataka, bez trajnog upisa. Broj bodova i promena zavisi od aktivnosti i poslovnog datuma. [Evidencija](../docs/PROVERE.md) sadrži rezultate proverenog početnog skupa.

## Poseban način pokretanja na macOS-u

Ako je XAMPP u `/Applications/XAMPP/xamppfiles`, `python run_demo.py` može sam pokrenuti posebnu instancu MariaDB preko lokalnog soketa i Flask na portu 5055. Podaci se čuvaju u `~/Library/Application Support/RS-Loyalty-pr2/data`. Sve radne kopije na istom korisničkom nalogu dele taj direktorijum. Za nezavisnu probu izaberite novo ime i prvo proverite da ova instanca već nije pokrenuta.

```sh
LOYALTY_DB_NAME=loyalty_demo python run_demo.py
```

Dok server radi, za prvi pristup novoj probnoj bazi otvorite drugi terminal u istom projektu, aktivirajte virtuelno okruženje i koristite isto ime baze i njegov soket.

```sh
source .venv/bin/activate
export LOYALTY_DB_NAME=loyalty_demo
export LOYALTY_DB_SOCKET="$HOME/Library/Application Support/RS-Loyalty-pr2/db.sock"
export LOYALTY_DB_USER=root
export LOYALTY_DB_PASSWORD=""
python provision_accounts.py --admin-id 1 --username admin
```

U prvom terminalu `Ctrl+C` zaustavlja oba procesa. Za običan MariaDB servis i odvojeno pokretanje Flask-a sledite [glavno uputstvo](../README.md).
