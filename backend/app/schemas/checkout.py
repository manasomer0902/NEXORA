
import uuid
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class AddressCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    address_line1: str = Field(min_length=5, max_length=255)
    address_line2: str | None = Field(default=None, max_length=255)
    landmark: str | None = Field(default=None, max_length=180)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    postal_code: str = Field(min_length=5, max_length=12)
    country: str = Field(default="India", min_length=2, max_length=80)
    is_default: bool = False


class AddressUpdate(AddressCreate):
    pass


class CheckoutQuoteRequest(BaseModel):
    address_id: uuid.UUID
    shipping_method_id: str = Field(min_length=1, max_length=80)
    payment_method: str = Field(pattern="^(razorpay|cod)$")
    coupon_code: str | None = Field(default=None, max_length=50)


class CheckoutOrderRequest(BaseModel):
    quote_id: uuid.UUID


class RazorpayVerificationRequest(BaseModel):
    order_id: uuid.UUID
    razorpay_payment_id: str = Field(min_length=5, max_length=120)
    razorpay_order_id: str = Field(min_length=5, max_length=120)
    razorpay_signature: str = Field(min_length=20, max_length=256)


class CheckoutSettingsUpdate(BaseModel):
    minimum_order_amount: Decimal | None = Field(default=None, ge=0)
    standard_shipping_fee: Decimal | None = Field(default=None, ge=0)
    free_shipping_threshold: Decimal | None = Field(default=None, ge=0)
    tax_rate_percent: Decimal | None = Field(default=None, ge=0, le=100)
    quote_expiry_minutes: int | None = Field(default=None, ge=1, le=60)
    return_window_days: int | None = Field(default=None, ge=0, le=60)
    shipping_methods: list[dict] | None = None
    payment_methods: list[dict] | None = None

    model_config = ConfigDict(extra="forbid")
