
import uuid
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(
        min_length=2,
        max_length=140,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    description: str | None = None
    image_url: HttpUrl | None = None
    parent_id: uuid.UUID | None = None
    sort_order: int = Field(default=0, ge=0)


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    slug: str | None = Field(
        default=None,
        min_length=2,
        max_length=140,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    description: str | None = None
    image_url: HttpUrl | None = None
    parent_id: uuid.UUID | None = None
    sort_order: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class VariantCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=100)
    name: str | None = Field(default=None, max_length=120)
    attributes: dict = Field(default_factory=dict)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    compare_at_price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    stock_quantity: int = Field(default=0, ge=0)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_compare_price(self):
        if (
            self.compare_at_price is not None
            and self.compare_at_price < self.price
        ):
            raise ValueError(
                "Compare-at price must be greater than or equal to price."
            )
        return self


class VariantUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str | None = Field(default=None, min_length=2, max_length=100)
    name: str | None = Field(default=None, max_length=120)
    attributes: dict | None = None
    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    compare_at_price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )
    is_active: bool | None = None


class ProductImageCreate(BaseModel):
    image_url: HttpUrl
    alt_text: str | None = Field(default=None, max_length=255)
    sort_order: int = Field(default=0, ge=0)
    is_primary: bool = False


class ProductCreate(BaseModel):
    category_id: uuid.UUID
    name: str = Field(min_length=2, max_length=180)
    slug: str = Field(
        min_length=2,
        max_length=200,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    description: str | None = None
    brand: str | None = Field(default=None, max_length=120)
    badge: str | None = Field(default=None, max_length=80)
    is_featured: bool = False
    is_active: bool = False
    variants: list[VariantCreate] = Field(min_length=1)
    images: list[ProductImageCreate] = Field(default_factory=list)

    @field_validator("variants")
    @classmethod
    def unique_skus(cls, variants):
        skus = [variant.sku.strip().lower() for variant in variants]

        if len(skus) != len(set(skus)):
            raise ValueError(
                "Variant SKUs must be unique within the product."
            )

        return variants


class ProductUpdate(BaseModel):
    category_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=2, max_length=180)
    slug: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    description: str | None = None
    brand: str | None = Field(default=None, max_length=120)
    badge: str | None = Field(default=None, max_length=80)
    is_featured: bool | None = None
    is_active: bool | None = None


class ProductResponse(BaseModel):
    id: uuid.UUID
    category_id: uuid.UUID
    name: str
    slug: str
    description: str | None
    brand: str | None
    badge: str | None
    is_featured: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
