from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "NEXORA"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str

    JWT_SECRET_KEY: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"

    ACCESS_COOKIE_NAME: str = "nexora_access"
    REFRESH_COOKIE_NAME: str = "nexora_refresh"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"

    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_MAX_LENGTH: int = 128

    FRONTEND_URL: str = "http://localhost:5173"

    # Private one-time administrator bootstrap configuration.
    ADMIN_BOOTSTRAP_NAME: str = ""
    ADMIN_BOOTSTRAP_EMAIL: str = ""
    ADMIN_BOOTSTRAP_PASSWORD: str = ""

    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_ENABLED: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters.")
        if value == "development-only-change-this-secret":
            raise ValueError("Replace the default JWT secret with a secure secret.")
        return value

    @field_validator("PASSWORD_MIN_LENGTH")
    @classmethod
    def validate_password_min_length(cls, value: int) -> int:
        if value < 8:
            raise ValueError("Minimum password length cannot be below 8.")
        return value

    @model_validator(mode="after")
    def validate_settings(self):
        if self.COOKIE_SAMESITE == "none" and not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SECURE must be true when COOKIE_SAMESITE is none.")

        if self.PASSWORD_MAX_LENGTH < self.PASSWORD_MIN_LENGTH:
            raise ValueError(
                "PASSWORD_MAX_LENGTH cannot be smaller than PASSWORD_MIN_LENGTH."
            )

        if self.RAZORPAY_ENABLED and not (
            self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET
        ):
            raise ValueError(
                "Razorpay credentials are required when RAZORPAY_ENABLED is true."
            )

        return self

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip() for origin in self.FRONTEND_URL.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
