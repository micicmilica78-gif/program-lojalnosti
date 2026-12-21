"""Pravi bazu sa probnim podacima ako ne postoji ili je prazna, pa pokrece aplikaciju."""

import os
import shutil
import subprocess
from pathlib import Path

import pymysql

from database import connect, database_name

SQL = Path(__file__).resolve().parent / "database" / "loyalty_xampp.sql"
BAZA_IZ_FAJLA = "loyalty_v25_r6"
KLIJENTI = (
    Path(r"C:\xampp\mysql\bin\mysql.exe"),
    Path("/Applications/XAMPP/xamppfiles/bin/mysql"),
)
TABELE = ("administrators", "members", "transactions", "products")


def broj_redova():
    """Vraca broj redova po tabeli; tabela koja ne postoji ima 0 redova."""
    rezultat = {}
    with connect("information_schema") as db, db.cursor() as c:
        for tabela in TABELE:
            c.execute(
                "SELECT 1 FROM TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                (BAZA_IZ_FAJLA, tabela),
            )
            rezultat[tabela] = 0
            if c.fetchone():
                c.execute(f"SELECT COUNT(*) AS n FROM `{BAZA_IZ_FAJLA}`.`{tabela}`")
                rezultat[tabela] = c.fetchone()["n"]
    return rezultat


def uvezi():
    klijent = next((str(p) for p in KLIJENTI if p.exists()), None) or shutil.which("mysql")
    if not klijent:
        raise SystemExit(
            "Nije pronadjen program mysql. Uvezite database/loyalty_xampp.sql kroz phpMyAdmin."
        )
    with SQL.open("rb") as fajl:
        subprocess.run(
            [
                klijent,
                "--host=" + os.getenv("LOYALTY_DB_HOST", "127.0.0.1"),
                "--port=" + os.getenv("LOYALTY_DB_PORT", "3306"),
                "--user=" + os.getenv("LOYALTY_DB_USER", "root"),
                "--default-character-set=utf8mb4",
            ],
            stdin=fajl,
            env={**os.environ, "MYSQL_PWD": os.getenv("LOYALTY_DB_PASSWORD", "")},
            check=True,
        )


def pripremi_bazu():
    if database_name() != BAZA_IZ_FAJLA:
        raise SystemExit(f"Ocekivana baza je {BAZA_IZ_FAJLA}, a ne {database_name()}.")
    try:
        redovi = broj_redova()
    except pymysql.err.OperationalError as greska:
        raise SystemExit(
            f"Povezivanje sa bazom nije uspelo. Proverite da li je MySQL pokrenut u XAMPP-u.\n{greska}"
        )
    # Uvoz zamenjuje tabele, pa se radi samo kad nema nikakvih podataka.
    if not any(redovi.values()):
        print("Baza ne postoji ili je prazna, uvozim podatke...", flush=True)
        uvezi()
        redovi = broj_redova()
    print(
        f"Administratori: {redovi['administrators']}, clanovi: {redovi['members']}, "
        f"kupovine: {redovi['transactions']}",
        flush=True,
    )


if __name__ == "__main__":
    pripremi_bazu()

    from app import app

    app.run(host="127.0.0.1", port=5000, debug=False)
