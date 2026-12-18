"""Set credentials for an existing administrator in Administrators."""
import argparse
from getpass import getpass

from werkzeug.security import generate_password_hash
from database import transaction


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--admin-id", type=int, required=True)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()
    password = getpass("New password: ")
    if len(password) < 8 or password != getpass("Confirm password: "):
        raise SystemExit("Passwords must match and contain at least 8 characters.")
    with transaction() as db:
        if not db.get("Administrators", args.admin_id, for_update=True):
            raise SystemExit("Administrator not found.")
        db.update("Administrators", args.admin_id, {
            "username": args.username,
            "password_hash": generate_password_hash(password),
        })
    print("Administrator credentials updated.")


if __name__ == "__main__":
    main()
