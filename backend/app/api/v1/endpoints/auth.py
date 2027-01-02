from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    password_needs_rehash,
)
from app.models.auth_session import AuthSession
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)
from app.services.auth import (
    authenticate_user,
    create_auth_session,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def set_auth_cookies(
    response: Response,
    user: User,
    session: AuthSession,
    refresh_token: str,
):
    access_token = create_access_token(
        str(user.id),
        str(session.id),
    )

    response.set_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )

    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/api/v1/auth",
    )


def clear_auth_cookies(response: Response):
    response.delete_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )

    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def verify_request_origin(request: Request):
    origin = request.headers.get("origin")

    if origin and origin not in settings.cors_origins:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is not allowed.",
        )


def authenticate_for_role(
    db: Session,
    email: str,
    password: str,
    expected_role: str,
) -> User | None:
    user = authenticate_user(db, email, password)

    if not user or user.role != expected_role:
        return None

    return user


def establish_session(
    db: Session,
    response: Response,
    user: User,
):
    if password_needs_rehash(user.password_hash):
        # Password rehashing is handled during successful authentication.
        # The original password is not available here, so no rehash is done.
        pass

    session, refresh_token = create_auth_session(db, user)
    db.commit()
    db.refresh(user)

    set_auth_cookies(response, user, session, refresh_token)

    return {
        "success": True,
        "message": "Signed in successfully.",
        "user": user,
    }


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        user = register_user(
            db=db,
            full_name=payload.full_name,
            email=str(payload.email),
            password=payload.password,
        )

        session, refresh_token = create_auth_session(db, user)

        db.commit()
        db.refresh(user)

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    set_auth_cookies(response, user, session, refresh_token)

    return {
        "success": True,
        "message": "Customer account created successfully.",
        "user": user,
    }


@router.post("/login", response_model=AuthResponse)
def customer_login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = authenticate_for_role(
        db,
        str(payload.email),
        payload.password,
        "customer",
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid customer email or password.",
        )

    session, refresh_token = create_auth_session(db, user)
    db.commit()

    set_auth_cookies(response, user, session, refresh_token)

    return {
        "success": True,
        "message": "Customer signed in successfully.",
        "user": user,
    }


@router.post("/admin/login", response_model=AuthResponse)
def administrator_login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = authenticate_for_role(
        db,
        str(payload.email),
        payload.password,
        "admin",
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator email or password.",
        )

    session, refresh_token = create_auth_session(db, user)
    db.commit()

    set_auth_cookies(response, user, session, refresh_token)

    return {
        "success": True,
        "message": "Administrator signed in successfully.",
        "user": user,
    }


@router.post("/refresh")
def refresh_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    verify_request_origin(request)

    raw_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is missing.",
        )

    token_hash = hash_refresh_token(raw_token)

    session = db.scalar(
        select(AuthSession)
        .where(AuthSession.refresh_token_hash == token_hash)
        .with_for_update()
    )

    now = datetime.now(timezone.utc)

    if not session or session.revoked_at is not None or session.expires_at <= now:
        db.rollback()
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh session is invalid or expired.",
        )

    user = db.scalar(select(User).where(User.id == session.user_id))

    if not user or not user.is_active:
        session.revoked_at = now
        db.commit()
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is unavailable.",
        )

    new_refresh_token = create_refresh_token()

    session.refresh_token_hash = hash_refresh_token(new_refresh_token)
    session.expires_at = now + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    session.last_used_at = now

    db.commit()

    set_auth_cookies(response, user, session, new_refresh_token)

    return {
        "success": True,
        "message": "Session refreshed successfully.",
    }


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    verify_request_origin(request)

    raw_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)

    if raw_token:
        session = db.scalar(
            select(AuthSession).where(
                AuthSession.refresh_token_hash == hash_refresh_token(raw_token)
            )
        )

        if session and session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()

    clear_auth_cookies(response)

    return {
        "success": True,
        "message": "Signed out successfully.",
    }


@router.get("/me")
def get_me(
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "user": UserResponse.model_validate(user),
    }
