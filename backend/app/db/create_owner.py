"""CLI utility to create an initial Owner account in production (`python -m app.db.create_owner`)."""

import argparse
from getpass import getpass
import sys
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.models.user import User, UserRole
from app.db.session import SessionLocal
from app.models.user import UserCreateRequest
from app.services.user_service import UserService


def create_owner_account(
    db: Session,
    *,
    full_name: str,
    phone: str,
    password: str,
    email: str | None = None,
) -> User:
    """Create a production Owner user via UserService."""
    payload = UserCreateRequest(
        full_name=full_name,
        phone=phone,
        email=email,
        role=UserRole.OWNER,
        password=password,
        assigned_project_ids=[],
        is_active=True,
    )
    return UserService(db).create_user(payload)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create an Owner staff user for SPR Infra Homes ERP."
    )
    parser.add_argument("--name", required=True, help="Full name of the Owner")
    parser.add_argument("--phone", required=True, help="Mobile number used for login")
    parser.add_argument("--email", default=None, help="Optional email address")
    parser.add_argument(
        "--password",
        default=None,
        help="Account password (min 6 chars). Prompted interactively if omitted.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    password = args.password
    if password is None:
        password = getpass("Owner password (min 6 chars): ")
        confirm = getpass("Confirm password: ")
        if password != confirm:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    db = SessionLocal()
    try:
        user = create_owner_account(
            db,
            full_name=args.name,
            phone=args.phone,
            password=password,
            email=args.email,
        )
        print(
            f"Owner account created: id={user.id}, name={user.full_name}, phone={user.phone}"
        )
        return 0
    except ValidationError as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 1
    except HTTPException as exc:
        print(f"Error ({exc.status_code}): {exc.detail}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
