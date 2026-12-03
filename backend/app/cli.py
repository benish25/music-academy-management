from datetime import date
import argparse
import getpass
import sys

from sqlalchemy import func

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.core.timezone import today_ist
from app.models.instrument import Instrument
from app.models.staff import StaffProfile, StaffStatus
from app.models.user import User, UserRole

DEFAULT_INSTRUMENTS = [
    ("Keyboard", "Electronic keyboard and synthesizer training"),
    ("Piano", "Classical and contemporary acoustic/digital piano"),
    ("Guitar", "Acoustic, classical, and electric guitar"),
    ("Violin", "Classical and contemporary violin techniques"),
    ("Drums", "Acoustic drum kit and percussion rhythm training"),
    ("Flute", "Bansuri and Western concert flute"),
    ("Vocal", "Classical, contemporary, and playback vocal training"),
    ("Other", "Other musical instruments and specialized ensembles"),
]


def seed_instruments() -> None:
    db = SessionLocal()
    try:
        added = 0
        for name, desc in DEFAULT_INSTRUMENTS:
            exists = db.query(Instrument).filter(func.lower(Instrument.name) == name.lower()).first()
            if not exists:
                db.add(Instrument(name=name, description=desc, is_active=True))
                added += 1
        db.commit()
        print(f"Instruments seeded ({added} new).")
    finally:
        db.close()


def create_main_admin(username: str | None = None, email: str | None = None, password: str | None = None) -> None:
    db = SessionLocal()
    try:
        existing_admin = (
            db.query(User)
            .filter(User.role == UserRole.MAIN_ADMIN.value, User.is_active.is_(True))
            .first()
        )
        if existing_admin:
            print(
                f"Active Main Admin already exists (username={existing_admin.username}, email={existing_admin.email})."
            )
            return

        uname = (username or settings.INITIAL_ADMIN_USERNAME or "").strip()
        uemail = (email or settings.INITIAL_ADMIN_EMAIL or "").strip()
        upass = password or settings.INITIAL_ADMIN_PASSWORD or ""

        if not uname:
            uname = input("Enter Main Admin username: ").strip()
        if not uemail:
            uemail = input("Enter Main Admin email: ").strip()
        if not upass:
            upass = getpass.getpass("Enter Main Admin password (min 8 chars): ")

        if len(upass) < 8:
            print("Error: Password must be at least 8 characters.", file=sys.stderr)
            sys.exit(1)

        user = User(
            username=uname,
            email=uemail,
            password_hash=hash_password(upass),
            role=UserRole.MAIN_ADMIN.value,
            is_active=True,
        )
        db.add(user)
        db.commit()
        print(f"Main Admin account '{uname}' created successfully.")
    finally:
        db.close()


def create_manager(
    username: str | None = None,
    email: str | None = None,
    password: str | None = None,
    full_name: str | None = None,
    phone: str | None = None,
) -> None:
    db = SessionLocal()
    try:
        uname = (username or "").strip() or input("Enter Manager username: ").strip()
        uemail = (email or "").strip().lower() or input("Enter Manager email: ").strip().lower()
        upass = password or getpass.getpass("Enter Manager password (min 8 chars): ")
        fname = (full_name or "").strip() or "Academy Manager"
        uphone = (phone or "").strip() or "9000000000"

        if len(upass) < 8:
            print("Error: Password must be at least 8 characters.", file=sys.stderr)
            sys.exit(1)

        existing = db.query(User).filter(
            (func.lower(User.username) == uname.lower()) | (func.lower(User.email) == uemail.lower())
        ).first()
        if existing:
            print(f"Manager user '{existing.username}' already exists.")
            return

        user = User(
            username=uname,
            email=uemail,
            password_hash=hash_password(upass),
            role=UserRole.MANAGER.value,
            is_active=True,
        )
        db.add(user)
        db.flush()

        max_id = db.query(func.coalesce(func.max(StaffProfile.id), 0)).scalar() or 0
        code = f"MGR-{max_id + 1:04d}"
        db.add(
            StaffProfile(
                user_id=user.id,
                staff_code=code,
                full_name=fname,
                phone=uphone,
                address="Music Academy HQ",
                specializations=[],
                joining_date=today_ist(),
                status=StaffStatus.ACTIVE.value,
            )
        )
        db.commit()
        print(f"Manager account '{uname}' ({code}) created successfully.")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Music Academy Management System CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    admin_cmd = sub.add_parser("create-admin", help="Create the single initial Main Admin account")
    admin_cmd.add_argument("--username", help="Admin username (or use INITIAL_ADMIN_USERNAME env)")
    admin_cmd.add_argument("--email", help="Admin email (or use INITIAL_ADMIN_EMAIL env)")
    admin_cmd.add_argument("--password", help="Admin password (or use INITIAL_ADMIN_PASSWORD env)")

    mgr_cmd = sub.add_parser("create-manager", help="Create a Manager account with full admin access")
    mgr_cmd.add_argument("--username", help="Manager username")
    mgr_cmd.add_argument("--email", help="Manager email")
    mgr_cmd.add_argument("--password", help="Manager password")
    mgr_cmd.add_argument("--full-name", help="Manager full name")
    mgr_cmd.add_argument("--phone", help="Manager phone number")

    sub.add_parser("seed-instruments", help="Seed default musical instruments")

    args = parser.parse_args()
    if args.command == "create-admin":
        seed_instruments()
        create_main_admin(args.username, args.email, args.password)
    elif args.command == "create-manager":
        seed_instruments()
        create_manager(args.username, args.email, args.password, args.full_name, args.phone)
    elif args.command == "seed-instruments":
        seed_instruments()


if __name__ == "__main__":
    main()
