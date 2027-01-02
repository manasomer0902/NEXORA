import sys

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User


def main():
    name = settings.ADMIN_BOOTSTRAP_NAME.strip()
    email = settings.ADMIN_BOOTSTRAP_EMAIL.strip().lower()
    password = settings.ADMIN_BOOTSTRAP_PASSWORD

    if not name or not email or not password:
        print(
            "ERROR: Set ADMIN_BOOTSTRAP_NAME, "
            "ADMIN_BOOTSTRAP_EMAIL and ADMIN_BOOTSTRAP_PASSWORD "
            "in backend/.env."
        )
        sys.exit(1)

    if len(password) < settings.PASSWORD_MIN_LENGTH:
        print(
            f"ERROR: Administrator password must contain at least "
            f"{settings.PASSWORD_MIN_LENGTH} characters."
        )
        sys.exit(1)

    if len(password) > settings.PASSWORD_MAX_LENGTH:
        print("ERROR: Administrator password is too long.")
        sys.exit(1)

    with SessionLocal() as db:
        existing_admin = db.scalar(
            select(User).where(User.role == "admin").limit(1)
        )

        if existing_admin:
            print(
                "An administrator account already exists. "
                "Bootstrap stopped without changing it."
            )
            sys.exit(1)

        existing_email = db.scalar(
            select(User).where(User.email == email)
        )

        if existing_email:
            print(
                "This email already belongs to another account. "
                "Choose a different administrator email."
            )
            sys.exit(1)

        admin = User(
            full_name=name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
            is_verified=True,
        )

        db.add(admin)
        db.commit()

        print("Administrator account created successfully.")
        print(f"Administrator email: {email}")
        print("Password: not displayed.")
        print("Remove the bootstrap credentials from backend/.env now.")


if __name__ == "__main__":
    main()
