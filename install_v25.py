"""Install the verified private snapshot once. Existing schemas are never overwritten.

The snapshot is stored in schema 7 and is upgraded to the current schema right after
import. An existing schema 6 or 7 database is upgraded in place; its rows are kept.
"""

from hashlib import sha256
from pathlib import Path
import re

from database import connect, database_name
from schema_upgrade import TARGET_VERSION, UPGRADABLE, upgrade

SNAPSHOT = Path(__file__).resolve().parent / "database" / "loyalty_v25_r6.sql"
SNAPSHOT_HASH = "f3781bce5f838b14670e099d257f4b8722089276d743690e6db946e37c29d65d"


def ensure_installed():
    name = database_name()
    if not re.fullmatch(r"[a-zA-Z0-9_]{1,64}", name):
        raise ValueError("Invalid database name.")
    with connect("information_schema", multi=True) as db:
        with db.cursor() as c:
            c.execute(
                "SELECT GET_LOCK(%s, 30) AS acquired",
                ("install_" + sha256(name.encode()).hexdigest()[:48],),
            )
            if not c.fetchone()["acquired"]:
                raise RuntimeError("Another installation is in progress.")
            c.execute("SELECT 1 FROM SCHEMATA WHERE SCHEMA_NAME=%s", (name,))
            if not c.fetchone():
                raw = SNAPSHOT.read_bytes()
                if sha256(raw).hexdigest() != SNAPSHOT_HASH:
                    raise RuntimeError(
                        "The project snapshot has changed. Installation stopped."
                    )
                sql = (
                    raw.decode("utf-8")
                    .replace(
                        "CREATE DATABASE loyalty_v25_r6 ", f"CREATE DATABASE `{name}` ", 1
                    )
                    .replace("USE loyalty_v25_r6;", f"USE `{name}`;", 1)
                )
                c.execute(sql)
                while c.nextset():
                    pass
                db.commit()
                print(f"Installed the project snapshot in {name}.")
            c.execute(
                "SELECT COUNT(*) AS n FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME='loyalty_schema_version'",
                (name,),
            )
            if not c.fetchone()["n"]:
                raise RuntimeError("Existing database is unrelated. Select a new name.")
            c.execute(
                f"SELECT MAX(version_no) AS version FROM `{name}`.loyalty_schema_version"
            )
            version = c.fetchone()["version"]
            if version in UPGRADABLE:
                upgrade(c, name)
                db.commit()
                print(f"Upgraded {name} to schema {TARGET_VERSION}. Existing data kept.")
            elif version != TARGET_VERSION:
                raise RuntimeError(
                    "Incomplete installation or different schema version. Existing data unchanged."
                )
            c.execute(f"SELECT COUNT(*) AS n FROM `{name}`.membership_tiers")
            if c.fetchone()["n"] != 3:
                raise RuntimeError(
                    "Review the membership tiers. Existing data unchanged."
                )


if __name__ == "__main__":
    ensure_installed()
    print(f"Ready: {database_name()}")
