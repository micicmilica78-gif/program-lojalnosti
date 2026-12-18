"""Initialize the XAMPP MariaDB schema without inserting sample records."""

import os
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT


def initialize():
    # The schema explicitly creates and selects loyalty_rs.
    connection = pymysql.connect(
        host=os.getenv("LOYALTY_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("LOYALTY_DB_PORT", "3306")),
        user=os.getenv("LOYALTY_DB_USER", "root"),
        password=os.getenv("LOYALTY_DB_PASSWORD", ""),
        charset="utf8mb4",
        client_flag=CLIENT.MULTI_STATEMENTS,
        connect_timeout=5,
    )
    try:
        sql = (Path(__file__).parent / "database" / "schema.sql").read_text(encoding="utf-8-sig")
        with connection.cursor() as cursor:
            cursor.execute(sql)
            while cursor.nextset():
                pass
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    initialize()
    print("loyalty_rs schema is ready.")
