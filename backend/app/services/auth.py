from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.user import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_user(
    db: Session,
    full_name: str,
    email: str,
    password: str,
) -> User:
    normalized_email = normalize_email(email)

    existing_user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if existing_user:
        raise ValueError("An account with this email already exists.")

    user = User(
        full_name=full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role="customer",
    )

    db.add(user)
    db.flush()

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    normalized_email = normalize_email(email)

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if not user:
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        return None

    return user


def create_auth_session(
    db: Session,
    user: User,
) -> tuple[AuthSession, str]:
    raw_token = create_refresh_token()

    session = AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(raw_token),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        ),
    )

    db.add(session)

    return session, raw_token
