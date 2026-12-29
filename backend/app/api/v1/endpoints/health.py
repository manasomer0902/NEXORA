from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get(
    "/health",
    summary="Check API health",
    tags=["System"],
)
async def health_check():
    return {
        "success": True,
        "message": "NEXORA API is running.",
        "data": {
            "application": settings.APP_NAME,
            "environment": settings.APP_ENV,
            "status": "healthy",
        },
    }
