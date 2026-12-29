import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging_config import configure_logging
from app.middleware.request_context import request_context_middleware

configure_logging(settings.DEBUG)

logger = logging.getLogger("nexora")


def create_application() -> FastAPI:
    application = FastAPI(
        title=f"{settings.APP_NAME} API",
        description="Backend API for the NEXORA e-commerce platform.",
        version="1.0.0",
        debug=settings.DEBUG,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.middleware("http")(request_context_middleware)

    application.include_router(
        api_router,
        prefix="/api/v1",
    )

    @application.get("/", tags=["System"])
    async def root():
        return {
            "success": True,
            "message": "Welcome to NEXORA API.",
            "data": {
                "application": settings.APP_NAME,
                "status": "running",
                "docs": "/docs",
                "health": "/api/v1/health",
            },
        }

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException,
    ):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": exc.status_code,
                    "message": str(exc.detail),
                },
                "request_id": getattr(
                    request.state,
                    "request_id",
                    None,
                ),
            },
            headers=exc.headers,
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ):
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "error": {
                    "code": 422,
                    "message": "Request validation failed.",
                    "details": jsonable_encoder(exc.errors()),
                },
                "request_id": getattr(
                    request.state,
                    "request_id",
                    None,
                ),
            },
        )

    @application.exception_handler(Exception)
    async def unexpected_exception_handler(
        request: Request,
        exc: Exception,
    ):
        logger.exception(
            "Unhandled application exception | request_id=%s",
            getattr(request.state, "request_id", None),
        )

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": {
                    "code": 500,
                    "message": "An unexpected server error occurred.",
                },
                "request_id": getattr(
                    request.state,
                    "request_id",
                    None,
                ),
            },
        )

    return application


app = create_application()
