import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def serialize_profile(user: User) -> dict:
    return {
        "id": str(user.id),
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at.isoformat(),
        "updated_at": user.updated_at.isoformat(),
    }


def update_profile(
    db: Session,
    user_id: uuid.UUID,
    full_name: str,
    phone: str | None,
) -> dict:
    user = db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if not user or not user.is_active:
        raise ValueError("Customer account was not found.")

    user.full_name = full_name.strip()
    user.phone = phone.strip() if phone else None

    db.commit()
    db.refresh(user)

    return serialize_profile(user)
