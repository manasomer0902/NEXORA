
import uuid
from pydantic import BaseModel, Field, ConfigDict


class ReturnItemCreate(BaseModel):
    order_item_id: uuid.UUID
    quantity: int = Field(ge=1, le=99)


class ReturnCreate(BaseModel):
    reason: str = Field(min_length=3, max_length=100)
    customer_note: str | None = Field(default=None, max_length=1000)
    items: list[ReturnItemCreate] = Field(min_length=1, max_length=30)

    model_config = ConfigDict(extra="forbid")


class AdminOrderStatusUpdate(BaseModel):
    status: str = Field(
        pattern="^(processing|packed|shipped|out_for_delivery|delivered)$"
    )
    note: str | None = Field(default=None, max_length=500)

    model_config = ConfigDict(extra="forbid")


class ReturnDecision(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    admin_note: str | None = Field(default=None, max_length=1000)

    model_config = ConfigDict(extra="forbid")


class ReturnReceived(BaseModel):
    restock_items: bool = True
    admin_note: str | None = Field(default=None, max_length=1000)

    model_config = ConfigDict(extra="forbid")
