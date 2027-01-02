import uuid

from pydantic import BaseModel, ConfigDict, Field


class CartItemCreate(BaseModel):
    variant_id: uuid.UUID
    quantity: int = Field(default=1, ge=1, le=99)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=99)


class GuestCartItem(BaseModel):
    variant_id: uuid.UUID
    quantity: int = Field(ge=1, le=99)


class GuestCartMergeRequest(BaseModel):
    items: list[GuestCartItem] = Field(max_length=100)


class GuestWishlistMergeRequest(BaseModel):
    product_ids: list[uuid.UUID] = Field(max_length=200)


class CartItemResponse(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    product_slug: str
    variant_id: uuid.UUID
    variant_name: str | None
    sku: str
    attributes: dict
    image_url: str | None
    unit_price: float
    compare_at_price: float | None
    quantity: int
    available_quantity: int
    line_total: float

    model_config = ConfigDict(from_attributes=True)


class WishlistItemResponse(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    product_slug: str
    price: float | None
    image_url: str | None
    is_available: bool

    model_config = ConfigDict(from_attributes=True)
