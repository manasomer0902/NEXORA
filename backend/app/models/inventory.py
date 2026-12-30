import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    event,
    insert,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.product import ProductVariant


def utc_now():
    return datetime.now(timezone.utc)


class Inventory(Base):
    __tablename__ = "inventory"
    __table_args__ = (
        CheckConstraint(
            "quantity_on_hand >= 0",
            name="ck_inventory_on_hand_nonnegative",
        ),
        CheckConstraint(
            "reserved_quantity >= 0",
            name="ck_inventory_reserved_nonnegative",
        ),
        CheckConstraint(
            "reserved_quantity <= quantity_on_hand",
            name="ck_inventory_reserved_lte_on_hand",
        ),
        CheckConstraint(
            "low_stock_threshold >= 0",
            name="ck_inventory_threshold_nonnegative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    variant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    quantity_on_hand: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    reserved_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    low_stock_threshold: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    variant = relationship("ProductVariant", back_populates="inventory")

    @property
    def available_quantity(self) -> int:
        return self.quantity_on_hand - self.reserved_quantity


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        CheckConstraint(
            "quantity >= 0",
            name="ck_inventory_movement_quantity_nonnegative",
        ),
        CheckConstraint(
            "quantity_before >= 0",
            name="ck_inventory_movement_before_nonnegative",
        ),
        CheckConstraint(
            "quantity_after >= 0",
            name="ck_inventory_movement_after_nonnegative",
        ),
        Index(
            "ix_inventory_movements_variant_created",
            "variant_id",
            "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    variant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    movement_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )
    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    quantity_before: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    quantity_after: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    reference: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )
    performed_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    variant = relationship("ProductVariant")
    administrator = relationship("User")


@event.listens_for(ProductVariant, "after_insert")
def create_inventory_for_new_variant(mapper, connection, target):
    connection.execute(
        insert(Inventory).values(
            id=uuid.uuid4(),
            variant_id=target.id,
            quantity_on_hand=target.stock_quantity,
            reserved_quantity=0,
            low_stock_threshold=5,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
