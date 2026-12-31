
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.database import get_db
from app.models.user import User
from app.services.admin_dashboard import get_dashboard_overview

router = APIRouter(
    prefix="/admin",
    tags=["Admin Dashboard"],
)


@router.get("/dashboard/overview")
def dashboard_overview(
    db: Session = Depends(get_db),
    administrator: User = Depends(require_admin),
):
    return {
        "success": True,
        "data": get_dashboard_overview(db),
    }


@router.get("/profile")
def admin_profile(
    administrator: User = Depends(require_admin),
):
    return {
        "success": True,
        "user": {
            "id": str(administrator.id),
            "full_name": administrator.full_name,
            "email": administrator.email,
            "role": administrator.role,
            "is_active": administrator.is_active,
            "created_at": administrator.created_at.isoformat(),
        },
    }
