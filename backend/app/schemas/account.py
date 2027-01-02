import re

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        if value is None or not value.strip():
            return None

        normalized = value.strip()

        if not re.fullmatch(r"[+0-9() -]{10,20}", normalized):
            raise ValueError("Enter a valid phone number.")

        digits = re.sub(r"\D", "", normalized)
        if not 10 <= len(digits) <= 15:
            raise ValueError("Phone number must contain 10 to 15 digits.")

        return normalized

    model_config = ConfigDict(extra="forbid")
