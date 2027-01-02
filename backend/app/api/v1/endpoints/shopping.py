import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.shopping import (
    CartItemCreate,
    CartItemUpdate,
    GuestCartMergeRequest,
    GuestWishlistMergeRequest,
)
from app.services import shopping


router = APIRouter(tags=["Customer Shopping"])


def shopping_error(exc: ValueError):
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(exc),
    )


# ---------------- CART ----------------


@router.get("/cart")
def read_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "cart": shopping.get_cart(db, user.id),
    }


@router.post("/cart/items", status_code=status.HTTP_200_OK)
def add_item_to_cart(
    payload: CartItemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        cart = shopping.add_cart_item(
            db,
            user.id,
            payload.variant_id,
            payload.quantity,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Item added to cart.",
        "cart": cart,
    }


@router.patch("/cart/items/{item_id}")
def change_cart_item_quantity(
    item_id: uuid.UUID,
    payload: CartItemUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        cart = shopping.update_cart_item(
            db,
            user.id,
            item_id,
            payload.quantity,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Cart quantity updated.",
        "cart": cart,
    }


@router.delete("/cart/items/{item_id}")
def delete_cart_item(
    item_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        cart = shopping.remove_cart_item(
            db,
            user.id,
            item_id,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Item removed from cart.",
        "cart": cart,
    }


@router.delete("/cart")
def delete_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "message": "Cart cleared.",
        "cart": shopping.clear_cart(db, user.id),
    }


@router.post("/cart/merge")
def merge_guest_cart(
    payload: GuestCartMergeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        cart = shopping.merge_guest_cart(
            db,
            user.id,
            payload.items,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Guest cart merged successfully.",
        "cart": cart,
    }


# ---------------- WISHLIST ----------------


@router.get("/wishlist")
def read_wishlist(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "wishlist": shopping.get_wishlist(db, user.id),
    }


@router.post("/wishlist/items/{product_id}")
def add_item_to_wishlist(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        wishlist = shopping.add_wishlist_item(
            db,
            user.id,
            product_id,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Product added to wishlist.",
        "wishlist": wishlist,
    }


@router.post("/wishlist/merge")
def merge_guest_wishlist(
    payload: GuestWishlistMergeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        wishlist = shopping.merge_guest_wishlist(
            db,
            user.id,
            payload.product_ids,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Guest wishlist merged successfully.",
        "wishlist": wishlist,
    }


@router.delete("/wishlist/items/{product_id}")
def delete_wishlist_item(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        wishlist = shopping.remove_wishlist_item(
            db,
            user.id,
            product_id,
        )
    except ValueError as exc:
        db.rollback()
        shopping_error(exc)

    return {
        "success": True,
        "message": "Product removed from wishlist.",
        "wishlist": wishlist,
    }


@router.delete("/wishlist")
def delete_wishlist(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "message": "Wishlist cleared.",
        "wishlist": shopping.clear_wishlist(db, user.id),
    }
