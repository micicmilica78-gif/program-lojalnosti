"""Upgrade an installed schema 6 or 7 database to schema 8 in place. Existing rows are kept.

Schema 7 removes two dependencies that broke 3NF or the stability of a foreign key:

- campaigns referenced a category by its name. A renamed category broke the link,
  so campaigns now reference product_categories by category_id.
- checkout_quotes stored member_code next to scan_token, although card_scans
  already determines the member of a scanned card (transitive dependency).
  A quote now stores member_code only when no card was scanned.

Schema 8 removes two more:

- rewards and reward_history named their compatible category as text
  (matching_category), like campaigns before schema 7. They now reference
  product_categories by matching_category_id.
- members kept the same status twice (account_status and membership_status).
  One column, member_status, now holds the status the application uses.

Every step checks the current structure first, so the upgrade can be repeated.
"""

TARGET_VERSION = 8

# Versions this module can bring to TARGET_VERSION.
UPGRADABLE = (6, 7)


def _column_exists(c, name, table, column):
    c.execute(
        "SELECT 1 FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s",
        (name, table, column),
    )
    return c.fetchone() is not None


def _check_exists(c, name, table, constraint):
    c.execute(
        "SELECT 1 FROM information_schema.TABLE_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=%s "
        "AND TABLE_NAME=%s AND CONSTRAINT_NAME=%s AND CONSTRAINT_TYPE='CHECK'",
        (name, table, constraint),
    )
    return c.fetchone() is not None


def _campaign_categories(c, name):
    if not _column_exists(c, name, "campaigns", "category_name"):
        return
    if not _column_exists(c, name, "campaigns", "category_id"):
        c.execute(
            f"ALTER TABLE `{name}`.campaigns "
            "ADD COLUMN category_id BIGINT UNSIGNED NULL AFTER author"
        )
    c.execute(
        f"UPDATE `{name}`.campaigns c JOIN `{name}`.product_categories k "
        "ON k.category_name=c.category_name SET c.category_id=k.category_id"
    )
    c.execute(
        f"SELECT COUNT(*) AS n FROM `{name}`.campaigns "
        "WHERE category_name IS NOT NULL AND category_id IS NULL"
    )
    if c.fetchone()["n"]:
        raise RuntimeError("A campaign names an unknown category. Nothing was removed.")
    c.execute(
        "SELECT CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE "
        "WHERE TABLE_SCHEMA=%s AND TABLE_NAME='campaigns' AND COLUMN_NAME='category_name' "
        "AND REFERENCED_TABLE_NAME IS NOT NULL",
        (name,),
    )
    for row in c.fetchall():
        c.execute(
            f"ALTER TABLE `{name}`.campaigns DROP FOREIGN KEY `{row['CONSTRAINT_NAME']}`"
        )
    c.execute(
        f"ALTER TABLE `{name}`.campaigns DROP COLUMN category_name, "
        f"ADD FOREIGN KEY (category_id) REFERENCES `{name}`.product_categories(category_id)"
    )


def _quote_members(c, name):
    if _check_exists(c, name, "checkout_quotes", "chk_quote_member"):
        return
    c.execute(
        f"SELECT COUNT(*) AS n FROM `{name}`.checkout_quotes q "
        f"JOIN `{name}`.card_scans s ON s.scan_token=q.scan_token "
        "WHERE q.member_code IS NOT NULL AND q.member_code<>s.member_code"
    )
    if c.fetchone()["n"]:
        raise RuntimeError(
            "A quote names a different member than its scanned card. Review it first."
        )
    c.execute(
        f"UPDATE `{name}`.checkout_quotes SET member_code=NULL WHERE scan_token IS NOT NULL"
    )
    c.execute(
        f"ALTER TABLE `{name}`.checkout_quotes ADD CONSTRAINT chk_quote_member "
        "CHECK (scan_token IS NULL OR member_code IS NULL)"
    )


def _reward_categories(c, name, table):
    if not _column_exists(c, name, table, "matching_category"):
        return
    if not _column_exists(c, name, table, "matching_category_id"):
        c.execute(
            f"ALTER TABLE `{name}`.`{table}` "
            "ADD COLUMN matching_category_id BIGINT UNSIGNED NULL AFTER matching_category"
        )
    c.execute(
        f"UPDATE `{name}`.`{table}` r JOIN `{name}`.product_categories k "
        "ON k.category_name=r.matching_category SET r.matching_category_id=k.category_id"
    )
    c.execute(
        f"SELECT COUNT(*) AS n FROM `{name}`.`{table}` "
        "WHERE matching_category IS NOT NULL AND matching_category<>'' "
        "AND matching_category_id IS NULL"
    )
    if c.fetchone()["n"]:
        raise RuntimeError(
            f"A row in {table} names an unknown category. Nothing was removed."
        )
    c.execute(
        f"ALTER TABLE `{name}`.`{table}` DROP COLUMN matching_category, "
        "ADD FOREIGN KEY (matching_category_id) "
        f"REFERENCES `{name}`.product_categories(category_id)"
    )


def _member_status(c, name):
    if not _column_exists(c, name, "members", "account_status"):
        return
    if not _column_exists(c, name, "members", "member_status"):
        c.execute(
            f"ALTER TABLE `{name}`.members "
            "ADD COLUMN member_status VARCHAR(40) NULL AFTER join_date"
        )
    # The application has always used the account status when it is not Active,
    # and the membership status otherwise.
    c.execute(
        f"UPDATE `{name}`.members SET member_status=CASE "
        "WHEN account_status<>'Active' THEN account_status ELSE membership_status END"
    )
    c.execute(
        f"ALTER TABLE `{name}`.members MODIFY member_status VARCHAR(40) NOT NULL, "
        "DROP COLUMN account_status, DROP COLUMN membership_status"
    )


def upgrade(c, name):
    """Bring schema `name` from version 6 or 7 to 8. `name` must already be validated."""
    _campaign_categories(c, name)
    _quote_members(c, name)
    c.execute(
        f"INSERT IGNORE INTO `{name}`.loyalty_schema_version(version_no) VALUES (7)"
    )
    _reward_categories(c, name, "rewards")
    _reward_categories(c, name, "reward_history")
    _member_status(c, name)
    c.execute(
        f"INSERT IGNORE INTO `{name}`.loyalty_schema_version(version_no) VALUES (%s)",
        (TARGET_VERSION,),
    )
