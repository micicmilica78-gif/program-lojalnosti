"""Uvozi probne podatke ako je baza prazna, pa pokrece aplikaciju."""

import os
import shutil
import subprocess
from pathlib import Path

from database import connect, database_name

SQL = Path(__file__).resolve().parent / "database" / "loyalty_xampp.sql"
MYSQL = Path(r"C:\xampp\mysql\bin\mysql.exe")
BAZA_IZ_FAJLA = "loyalty_v25_r6"


def broj(tabela):
    with connect() as db, db.cursor() as c:
        c.execute(f"SELECT COUNT(*) AS n FROM `{tabela}`")
        return c.fetchone()["n"]


def uvezi():
    klijent = str(MYSQL) if MYSQL.exists() else shutil.which("mysql")
    if not klijent:
        raise SystemExit("Nije pronadjen mysql.exe.")
    with SQL.open("rb") as f:
        subprocess.run(
            [
                klijent,
                "--host=" + os.getenv("LOYALTY_DB_HOST", "127.0.0.1"),
                "--port=" + os.getenv("LOYALTY_DB_PORT", "3306"),
                "--user=" + os.getenv("LOYALTY_DB_USER", "root"),
                "--default-character-set=utf8mb4",
            ],
            stdin=f,
            env={**os.environ, "MYSQL_PWD": os.getenv("LOYALTY_DB_PASSWORD", "")},
            check=True,
        )


if __name__ == "__main__":
    if database_name() != BAZA_IZ_FAJLA:
        raise SystemExit(f"Ocekivana baza je {BAZA_IZ_FAJLA}, a ne {database_name()}.")
    # Uvoz zamenjuje tabele, pa se radi samo kad nema nikakvih podataka.
    if not any(broj(t) for t in ("administrators", "members", "transactions", "products")):
        print("Baza je prazna, uvozim podatke...", flush=True)
        uvezi()
    print(f"Administratori: {broj('administrators')}, clanovi: {broj('members')}, kupovine: {broj('transactions')}", flush=True)

    from app import app

    app.run(host="127.0.0.1", port=5000, debug=False)
