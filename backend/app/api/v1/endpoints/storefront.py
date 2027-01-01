from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.storefront import (
    NewsletterSubscribeRequest,
    StorefrontConfigUpdate,
)
from app.services.storefront import (
    get_storefront_config,
    save_storefront_config,
    serialize_storefront,
    subscribe_newsletter,
)

router = APIRouter()


@router.get("/storefront/homepage", tags=["Storefront"])
def get_homepage(db: Session = Depends(get_db)):
    return serialize_storefront(db)


@router.post("/newsletter/subscribe", tags=["Newsletter"])
def newsletter_subscribe(
    payload: NewsletterSubscribeRequest,
    db: Session = Depends(get_db),
):
    try:
        return subscribe_newsletter(db, str(payload.email))
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Unable to process subscription.")


@router.get("/admin/storefront/config", tags=["Admin Storefront"])
def admin_get_storefront_config(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    config = get_storefront_config(db)

    if config is None:
        return {
            "announcement": None,
            "hero_banners": [],
            "sections": [],
            "promotion": None,
            "testimonials": [],
        }

    return {
        "announcement": config.announcement,
        "hero_banners": config.hero_banners or [],
        "sections": config.sections or [],
        "promotion": config.promotion,
        "testimonials": config.testimonials or [],
        "updated_at": config.updated_at,
    }


@router.put("/admin/storefront/config", tags=["Admin Storefront"])
def admin_save_storefront_config(
    payload: StorefrontConfigUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    data = payload.model_dump(mode="json")

    # Prevent repeated IDs within each independently managed collection.
    for field in ("hero_banners", "sections", "testimonials"):
        ids = [item["id"] for item in data[field]]
        if len(ids) != len(set(ids)):
            raise HTTPException(
                422,
                f"Duplicate IDs are not allowed in {field}.",
            )

    try:
        config = save_storefront_config(db, data)
        return {
            "success": True,
            "message": "Storefront configuration saved.",
            "data": {
                "announcement": config.announcement,
                "hero_banners": config.hero_banners,
                "sections": config.sections,
                "promotion": config.promotion,
                "testimonials": config.testimonials,
                "updated_at": config.updated_at,
            },
        }
    except Exception:
        db.rollback()
        raise
