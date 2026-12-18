"""Merge legacy administrator credentials into Administrators safely."""
from database import connect


def main():
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES LIKE %s", ("Administrator_Accounts",))
            legacy_exists = bool(cursor.fetchone())
            cursor.execute("SHOW COLUMNS FROM Administrators")
            existing = {row["Field"] for row in cursor.fetchall()}
            if "username" not in existing:
                cursor.execute("ALTER TABLE Administrators ADD COLUMN username VARCHAR(150) NULL")
            if "password_hash" not in existing:
                cursor.execute("ALTER TABLE Administrators ADD COLUMN password_hash VARCHAR(255) NULL")
            cursor.execute("SHOW INDEX FROM Administrators")
            indexes = cursor.fetchall()
            if not any(row["Column_name"] == "username" and row["Non_unique"] == 0 for row in indexes):
                cursor.execute("ALTER TABLE Administrators ADD UNIQUE KEY uq_administrators_username (username)")
            if legacy_exists:
                cursor.execute("""
                    SELECT old.admin_id FROM Administrator_Accounts old
                    JOIN Administrators a ON a.admin_id=old.admin_id
                    WHERE (a.username IS NOT NULL AND a.username <> old.username)
                       OR (a.password_hash IS NOT NULL AND a.password_hash <> old.password_hash)
                """)
                if cursor.fetchone():
                    raise RuntimeError("Conflicting administrator credentials; migration stopped.")
                cursor.execute("""
                    UPDATE Administrators a JOIN Administrator_Accounts old ON old.admin_id=a.admin_id
                    SET a.username=old.username, a.password_hash=old.password_hash
                """)
                connection.commit()
                cursor.execute("""
                    SELECT COUNT(*) AS missing FROM Administrator_Accounts old
                    LEFT JOIN Administrators a ON a.admin_id=old.admin_id
                    WHERE a.admin_id IS NULL OR NOT (a.username <=> old.username)
                       OR NOT (a.password_hash <=> old.password_hash)
                """)
                if cursor.fetchone()["missing"]:
                    raise RuntimeError("Credential verification failed; legacy table retained.")
                cursor.execute("""
                    SELECT TABLE_NAME FROM information_schema.KEY_COLUMN_USAGE
                    WHERE REFERENCED_TABLE_SCHEMA=DATABASE()
                      AND REFERENCED_TABLE_NAME='Administrator_Accounts'
                """)
                if cursor.fetchone():
                    raise RuntimeError("Other tables reference legacy accounts; migration stopped.")
                cursor.execute("DROP TABLE Administrator_Accounts")
        connection.commit()
        print("Administrator credentials are stored in Administrators.")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
