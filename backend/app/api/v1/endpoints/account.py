from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.account import ProfileUpdate
from app.services import account


router = APIRouter(tags=["Customer Account"])


@router.patch("/users/me")
def update_my_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        profile = account.update_profile(
            db=db,
            user_id=user.id,
            full_name=payload.full_name,
            phone=payload.phone,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))

    return {
        "success": True,
        "message": "Profile updated successfully.",
        "user": profile,
    }
