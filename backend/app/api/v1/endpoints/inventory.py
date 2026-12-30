import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.inventory import (
    InventoryAdjustmentRequest,
    InventoryThresholdUpdate,
)
from app.services.inventory import (
    adjust_inventory,
    get_inventory_summary,
    list_inventory,
    list_inventory_movements,
    update_inventory_threshold,
)

router = APIRouter(
    prefix="/admin/inventory",
    tags=["Admin Inventory"],
)


@router.get("/summary")
def inventory_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return get_inventory_summary(db)


@router.get("")
def inventory_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None, max_length=160),
    low_stock_only: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return list_inventory(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        low_stock_only=low_stock_only,
    )


@router.post("/adjustments")
def inventory_adjustment(
    payload: InventoryAdjustmentRequest,
    db: Session = Depends(get_db),
    administrator: User = Depends(require_admin),
):
    return adjust_inventory(
        db=db,
        variant_id=payload.variant_id,
        movement_type=payload.movement_type,
        quantity=payload.quantity,
        reason=payload.reason,
        reference=payload.reference,
        administrator_id=administrator.id,
    )


@router.patch("/{variant_id}/threshold")
def inventory_threshold_update(
    variant_id: uuid.UUID,
    payload: InventoryThresholdUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return update_inventory_threshold(
        db=db,
        variant_id=variant_id,
        low_stock_threshold=payload.low_stock_threshold,
    )


@router.get("/movements")
def inventory_movements(
    variant_id: uuid.UUID | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return list_inventory_movements(
        db=db,
        variant_id=variant_id,
        page=page,
        page_size=page_size,
    )
