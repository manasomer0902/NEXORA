import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.checkout import (
    AddressCreate,
    AddressUpdate,
    CheckoutQuoteRequest,
    CheckoutOrderRequest,
    RazorpayVerificationRequest,
    CheckoutSettingsUpdate,
)
from app.services import checkout


router = APIRouter(tags=["Checkout & Orders"])


def handle_checkout_error(exc: ValueError):
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(exc),
    )


# ---------------- CUSTOMER ADDRESSES ----------------


@router.get("/users/me/addresses")
def read_addresses(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "addresses": checkout.list_addresses(db, user.id),
    }


@router.post("/users/me/addresses", status_code=201)
def add_address(
    payload: AddressCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "address": checkout.create_address(
            db, user.id, payload.model_dump()
        ),
    }


@router.patch("/users/me/addresses/{address_id}")
def change_address(
    address_id: uuid.UUID,
    payload: AddressUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        address = checkout.update_address(
            db, user.id, address_id, payload.model_dump()
        )
    except ValueError as exc:
        db.rollback()
        handle_checkout_error(exc)

    return {"success": True, "address": address}


@router.delete("/users/me/addresses/{address_id}")
def remove_address(
    address_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        result = checkout.delete_address(db, user.id, address_id)
    except ValueError as exc:
        db.rollback()
        handle_checkout_error(exc)

    return result


# ---------------- CHECKOUT ----------------


@router.get("/checkout/config")
def read_checkout_config(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        return {
            "success": True,
            "config": checkout.get_checkout_config(db),
        }
    except ValueError as exc:
        handle_checkout_error(exc)


@router.post("/checkout/quote")
def create_checkout_quote(
    payload: CheckoutQuoteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        quote = checkout.calculate_quote(
            db,
            user.id,
            address_id=payload.address_id,
            shipping_method_id=payload.shipping_method_id,
            payment_method=payload.payment_method,
            coupon_code=payload.coupon_code,
        )
    except ValueError as exc:
        db.rollback()
        handle_checkout_error(exc)

    return {"success": True, "quote": quote}


@router.post("/checkout/orders", status_code=201)
def create_checkout_order(
    payload: CheckoutOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        result = checkout.place_order(db, user.id, payload.quote_id)
    except ValueError as exc:
        db.rollback()
        handle_checkout_error(exc)
    except Exception:
        db.rollback()
        raise

    return {
        "success": True,
        "message": "Order created successfully.",
        **result,
    }


@router.post("/checkout/payments/razorpay/verify")
def verify_payment(
    payload: RazorpayVerificationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        result = checkout.verify_razorpay_payment(
            db,
            user.id,
            order_id=payload.order_id,
            razorpay_payment_id=payload.razorpay_payment_id,
            razorpay_order_id=payload.razorpay_order_id,
            razorpay_signature=payload.razorpay_signature,
        )
    except ValueError as exc:
        db.rollback()
        handle_checkout_error(exc)

    return result


# ---------------- ADMIN CHECKOUT SETTINGS ----------------


@router.patch("/admin/checkout/settings")
def change_checkout_settings(
    payload: CheckoutSettingsUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        result = checkout.update_checkout_settings(
            db,
            payload.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        db.rollback()
        handle_checkout_error(exc)

    return {
        "success": True,
        "message": "Checkout settings updated.",
        "config": result,
    }
