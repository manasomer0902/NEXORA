
import uuid

from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Inventory, InventoryMovement
from app.models.product import ProductVariant, Product


def ensure_inventory_record(
    db: Session,
    variant: ProductVariant,
) -> Inventory:
    inventory = db.scalar(
        select(Inventory).where(Inventory.variant_id == variant.id)
    )

    if inventory:
        return inventory

    inventory = Inventory(
        variant_id=variant.id,
        quantity_on_hand=variant.stock_quantity,
        reserved_quantity=0,
        low_stock_threshold=5,
    )
    db.add(inventory)
    db.flush()
    return inventory


def serialize_inventory(inventory: Inventory) -> dict:
    variant = inventory.variant
    product = variant.product

    return {
        "variant_id": str(variant.id),
        "product_id": str(product.id),
        "product_name": product.name,
        "sku": variant.sku,
        "quantity_on_hand": inventory.quantity_on_hand,
        "reserved_quantity": inventory.reserved_quantity,
        "available_quantity": inventory.available_quantity,
        "low_stock_threshold": inventory.low_stock_threshold,
        "is_low_stock": (
            inventory.available_quantity <= inventory.low_stock_threshold
        ),
    }


def list_inventory(
    db: Session,
    page: int = 1,
    page_size: int = 25,
    search: str | None = None,
    low_stock_only: bool = False,
):
    query = (
        select(Inventory)
        .join(Inventory.variant)
        .join(ProductVariant.product)
        .options(
            joinedload(Inventory.variant).joinedload(ProductVariant.product)
        )
    )

    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            Product.name.ilike(pattern)
            | ProductVariant.sku.ilike(pattern)
        )

    if low_stock_only:
        query = query.where(
            (Inventory.quantity_on_hand - Inventory.reserved_quantity)
            <= Inventory.low_stock_threshold
        )

    total = db.scalar(
        select(func.count()).select_from(
            query.order_by(None).subquery()
        )
    ) or 0

    items = db.scalars(
        query.order_by(Product.name, ProductVariant.sku)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).unique().all()

    return {
        "items": [serialize_inventory(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


def get_inventory_summary(db: Session):
    total_variants = db.scalar(
        select(func.count(Inventory.id))
    ) or 0

    total_on_hand = db.scalar(
        select(func.coalesce(func.sum(Inventory.quantity_on_hand), 0))
    ) or 0

    total_reserved = db.scalar(
        select(func.coalesce(func.sum(Inventory.reserved_quantity), 0))
    ) or 0

    low_stock_count = db.scalar(
        select(func.count(Inventory.id)).where(
            (Inventory.quantity_on_hand - Inventory.reserved_quantity)
            <= Inventory.low_stock_threshold
        )
    ) or 0

    out_of_stock_count = db.scalar(
        select(func.count(Inventory.id)).where(
            (Inventory.quantity_on_hand - Inventory.reserved_quantity) <= 0
        )
    ) or 0

    return {
        "total_variants": total_variants,
        "total_quantity_on_hand": total_on_hand,
        "total_reserved_quantity": total_reserved,
        "total_available_quantity": total_on_hand - total_reserved,
        "low_stock_variants": low_stock_count,
        "out_of_stock_variants": out_of_stock_count,
    }


def adjust_inventory(
    db: Session,
    *,
    variant_id: uuid.UUID,
    movement_type: str,
    quantity: int,
    reason: str,
    reference: str | None,
    administrator_id: uuid.UUID,
):
    variant = db.scalar(
        select(ProductVariant)
        .where(ProductVariant.id == variant_id)
        .with_for_update()
    )

    if not variant:
        raise HTTPException(404, "Product variant not found.")

    inventory = ensure_inventory_record(db, variant)

    inventory = db.scalar(
        select(Inventory)
        .where(Inventory.id == inventory.id)
        .with_for_update()
    )

    before = inventory.quantity_on_hand

    if movement_type == "stock_in":
        after = before + quantity

    elif movement_type == "stock_out":
        after = before - quantity

        if after < inventory.reserved_quantity:
            raise HTTPException(
                409,
                "Cannot remove stock that is already reserved.",
            )

    elif movement_type == "correction":
        after = quantity

        if after < inventory.reserved_quantity:
            raise HTTPException(
                409,
                "Corrected stock cannot be lower than reserved stock.",
            )

    else:
        raise HTTPException(422, "Unsupported inventory movement type.")

    inventory.quantity_on_hand = after

    # Keep the existing catalogue stock field synchronized.
    variant.stock_quantity = after

    movement = InventoryMovement(
        variant_id=variant.id,
        movement_type=movement_type,
        quantity=abs(after - before),
        quantity_before=before,
        quantity_after=after,
        reason=reason.strip(),
        reference=reference,
        performed_by=administrator_id,
    )

    db.add(movement)

    try:
        db.commit()
        db.refresh(inventory)
        db.refresh(movement)
    except Exception:
        db.rollback()
        raise

    return {
        "inventory": serialize_inventory(inventory),
        "movement": {
            "id": str(movement.id),
            "movement_type": movement.movement_type,
            "quantity": movement.quantity,
            "quantity_before": movement.quantity_before,
            "quantity_after": movement.quantity_after,
            "reason": movement.reason,
            "reference": movement.reference,
        },
    }


def update_inventory_threshold(
    db: Session,
    variant_id: uuid.UUID,
    low_stock_threshold: int,
):
    inventory = db.scalar(
        select(Inventory)
        .where(Inventory.variant_id == variant_id)
        .with_for_update()
    )

    if not inventory:
        variant = db.get(ProductVariant, variant_id)

        if not variant:
            raise HTTPException(404, "Product variant not found.")

        inventory = ensure_inventory_record(db, variant)

    inventory.low_stock_threshold = low_stock_threshold
    db.commit()
    db.refresh(inventory)

    return serialize_inventory(inventory)


def list_inventory_movements(
    db: Session,
    variant_id: uuid.UUID | None = None,
    page: int = 1,
    page_size: int = 25,
):
    query = select(InventoryMovement)

    if variant_id:
        query = query.where(InventoryMovement.variant_id == variant_id)

    total = db.scalar(
        select(func.count()).select_from(
            query.order_by(None).subquery()
        )
    ) or 0

    movements = db.scalars(
        query.order_by(InventoryMovement.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "id": str(item.id),
                "variant_id": str(item.variant_id),
                "movement_type": item.movement_type,
                "quantity": item.quantity,
                "quantity_before": item.quantity_before,
                "quantity_after": item.quantity_after,
                "reason": item.reason,
                "reference": item.reference,
                "performed_by": (
                    str(item.performed_by) if item.performed_by else None
                ),
                "created_at": item.created_at,
            }
            for item in movements
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }
