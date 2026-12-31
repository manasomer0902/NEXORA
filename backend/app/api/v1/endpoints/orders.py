
import uuid
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.orders import (
    ReturnCreate,
    AdminOrderStatusUpdate,
    ReturnDecision,
    ReturnReceived,
)
from app.services import orders


router = APIRouter(tags=["Order Management"])


def handle_error(exc: ValueError):
    raise HTTPException(status_code=409, detail=str(exc))


# ---------------- CUSTOMER ORDERS ----------------


@router.get("/users/me/orders")
def customer_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return orders.list_customer_orders(
        db,
        user.id,
        page,
        page_size,
    )


@router.get("/users/me/orders/{order_id}")
def customer_order_detail(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        order = orders.get_order(db, order_id, user_id=user.id)
    except ValueError as exc:
        handle_error(exc)

    return orders.serialize_order(order)


@router.get("/users/me/orders/{order_id}/history")
def customer_order_history(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return {
            "items": orders.order_history(
                db,
                order_id,
                user_id=user.id,
            )
        }
    except ValueError as exc:
        handle_error(exc)


@router.post("/users/me/orders/{order_id}/cancel")
def cancel_order(
    order_id: uuid.UUID,
    payload: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return orders.cancel_customer_order(
            db,
            order_id,
            user.id,
            payload.get("reason"),
        )
    except ValueError as exc:
        db.rollback()
        handle_error(exc)


@router.get("/users/me/returns")
def customer_returns(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {"items": orders.list_customer_returns(db, user.id)}


@router.post("/users/me/orders/{order_id}/returns", status_code=201)
def request_return(
    order_id: uuid.UUID,
    payload: ReturnCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        result = orders.create_return_request(
            db,
            order_id,
            user.id,
            payload.reason,
            payload.customer_note,
            [
                {
                    "order_item_id": item.order_item_id,
                    "quantity": item.quantity,
                }
                for item in payload.items
            ],
        )
        return {"success": True, "return": result}
    except ValueError as exc:
        db.rollback()
        handle_error(exc)


@router.get("/users/me/orders/{order_id}/invoice")
def download_invoice(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        invoice, pdf_bytes = orders.build_invoice(
            db,
            order_id,
            user_id=user.id,
        )
    except ValueError as exc:
        handle_error(exc)

    filename = f"{invoice.invoice_number}.pdf"

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, no-store",
        },
    )


# ---------------- ADMIN ORDERS ----------------


@router.get("/admin/orders")
def admin_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    order_status: str | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return orders.list_admin_orders(
        db,
        page,
        page_size,
        order_status,
    )


@router.get("/admin/orders/{order_id}")
def admin_order_detail(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        order = orders.get_order(db, order_id)
        return orders.serialize_order(order)
    except ValueError as exc:
        handle_error(exc)


@router.get("/admin/orders/{order_id}/history")
def admin_order_history(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        return {"items": orders.order_history(db, order_id)}
    except ValueError as exc:
        handle_error(exc)


@router.patch("/admin/orders/{order_id}/status")
def admin_update_order_status(
    order_id: uuid.UUID,
    payload: AdminOrderStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        result = orders.update_order_status(
            db,
            order_id,
            admin.id,
            payload.status,
            payload.note,
        )
        return {"success": True, "order": result}
    except ValueError as exc:
        db.rollback()
        handle_error(exc)


# ---------------- ADMIN RETURNS ----------------


@router.get("/admin/returns")
def admin_returns(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return {"items": orders.list_admin_returns(db, status_filter)}


@router.patch("/admin/returns/{return_id}/decision")
def admin_return_decision(
    return_id: uuid.UUID,
    payload: ReturnDecision,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        result = orders.decide_return(
            db,
            return_id,
            admin.id,
            payload.decision,
            payload.admin_note,
        )
        return {"success": True, "return": result}
    except ValueError as exc:
        db.rollback()
        handle_error(exc)


@router.post("/admin/returns/{return_id}/received")
def admin_return_received(
    return_id: uuid.UUID,
    payload: ReturnReceived,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        return orders.receive_return(
            db,
            return_id,
            admin.id,
            payload.restock_items,
            payload.admin_note,
        )
    except ValueError as exc:
        db.rollback()
        handle_error(exc)


# ---------------- ADMIN REFUNDS ----------------


@router.get("/admin/refunds")
def admin_refunds(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return {"items": orders.list_refunds(db)}


@router.post("/admin/refunds/{refund_id}/submit")
def admin_submit_refund(
    refund_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        result = orders.submit_refund_to_razorpay(db, refund_id)
        return {"success": True, "refund": result}
    except ValueError as exc:
        db.rollback()
        handle_error(exc)


@router.patch("/admin/refunds/{refund_id}/status")
def admin_update_refund_status(
    refund_id: uuid.UUID,
    payload: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        result = orders.update_refund_status(
            db,
            refund_id,
            payload.get("status"),
            admin.id,
            payload.get("note"),
        )
        return {"success": True, "refund": result}
    except ValueError as exc:
        db.rollback()
        handle_error(exc)
