from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.database import check_database_connection

router = APIRouter()


@router.get("/health", summary="Check API and database health", tags=["System"])
def health_check():
    try:
        check_database_connection()

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection is unavailable.",
        )

    return {
        "success": True,
        "message": "NEXORA API is running.",
        "data": {
            "application": settings.APP_NAME,
            "environment": settings.APP_ENV,
            "status": "healthy",
            "database": "connected",
        },
    }
