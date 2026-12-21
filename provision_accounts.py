"""Create or provision an administrator or provision a member login."""

import argparse
from getpass import getpass

from werkzeug.security import generate_password_hash
from database import transaction


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--admin-id", type=int)
    parser.add_argument("--email")
    parser.add_argument("--first", default="Program")
    parser.add_argument("--last", default="Administrator")
    parser.add_argument("--member-id", type=int)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()
    password = getpass("New password: ")
    if len(password) < 8 or password != getpass("Confirm password: "):
        raise SystemExit("Passwords must match and contain at least 8 characters.")
    with transaction() as db:
        if not args.username.strip():
            raise SystemExit("Enter a username.")
        if args.member_id:
            row = db.get("Members", args.member_id, for_update=True)
            if not row:
                raise SystemExit("Member not found.")
            values = dict(
                username=args.username, password_hash=generate_password_hash(password)
            )
            accounts = db.list("User_Accounts", {"member_id": args.member_id})
            if accounts:
                db.update("User_Accounts", accounts[0]["account_id"], values)
            else:
                db.insert(
                    "User_Accounts",
                    dict(values, member_id=args.member_id, admin_id=row["admin_id"]),
                )
            return
        if args.admin_id is None:
            if not args.email or "@" not in args.email:
                raise SystemExit("Provide --email to create a new administrator.")
            db.insert(
                "Administrators",
                dict(
                    admin_email=args.email,
                    admin_first_name=args.first,
                    admin_last_name=args.last,
                    username=args.username,
                    password_hash=generate_password_hash(password),
                ),
            )
            return
        if not db.get("Administrators", args.admin_id, for_update=True):
            raise SystemExit("Administrator not found.")
        db.update(
            "Administrators",
            args.admin_id,
            {
                "username": args.username,
                "password_hash": generate_password_hash(password),
            },
        )
    print("Administrator credentials updated.")


if __name__ == "__main__":
    main()
