
from decimal import Decimal
import uuid

from pydantic import BaseModel, Field, model_validator


class InventoryAdjustmentRequest(BaseModel):
    variant_id: uuid.UUID
    movement_type: str = Field(
        pattern="^(stock_in|stock_out|correction)$"
    )
    quantity: int = Field(ge=0, le=1000000)
    reason: str = Field(min_length=3, max_length=255)
    reference: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def validate_adjustment(self):
        if self.movement_type in {"stock_in", "stock_out"} and self.quantity < 1:
            raise ValueError("Stock in and stock out quantities must be greater than zero.")
        return self


class InventoryThresholdUpdate(BaseModel):
    low_stock_threshold: int = Field(ge=0, le=1000000)


class InventoryItemResponse(BaseModel):
    variant_id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    sku: str
    quantity_on_hand: int
    reserved_quantity: int
    available_quantity: int
    low_stock_threshold: int
    is_low_stock: bool


class InventoryMovementResponse(BaseModel):
    id: uuid.UUID
    variant_id: uuid.UUID
    movement_type: str
    quantity: int
    quantity_before: int
    quantity_after: int
    reason: str
    reference: str | None
    performed_by: uuid.UUID | None
