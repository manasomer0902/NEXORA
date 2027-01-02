import uuid

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.shopping import (
    CartItemCreate,
    CartItemUpdate,
    GuestCartMergeRequest,
    GuestWishlistMergeRequest,
)

client = TestClient(app)


def test_get_cart_requires_authentication():
    response = client.get("/api/v1/cart")
    assert response.status_code == 401


def test_add_cart_item_requires_authentication():
    response = client.post(
        "/api/v1/cart/items",
        json={
            "variant_id": str(uuid.uuid4()),
            "quantity": 1,
        },
    )
    assert response.status_code == 401


def test_update_cart_item_requires_authentication():
    response = client.patch(
        f"/api/v1/cart/items/{uuid.uuid4()}",
        json={"quantity": 2},
    )
    assert response.status_code == 401


def test_delete_cart_item_requires_authentication():
    response = client.delete(f"/api/v1/cart/items/{uuid.uuid4()}")
    assert response.status_code == 401


def test_clear_cart_requires_authentication():
    response = client.delete("/api/v1/cart")
    assert response.status_code == 401


def test_merge_guest_cart_requires_authentication():
    response = client.post(
        "/api/v1/cart/merge",
        json={"items": []},
    )
    assert response.status_code == 401


def test_get_wishlist_requires_authentication():
    response = client.get("/api/v1/wishlist")
    assert response.status_code == 401


def test_add_wishlist_item_requires_authentication():
    response = client.post(f"/api/v1/wishlist/items/{uuid.uuid4()}")
    assert response.status_code == 401


def test_delete_wishlist_item_requires_authentication():
    response = client.delete(f"/api/v1/wishlist/items/{uuid.uuid4()}")
    assert response.status_code == 401


def test_clear_wishlist_requires_authentication():
    response = client.delete("/api/v1/wishlist")
    assert response.status_code == 401


def test_cart_item_quantity_cannot_be_zero():
    with pytest.raises(ValidationError):
        CartItemCreate.model_validate(
            {
                "variant_id": str(uuid.uuid4()),
                "quantity": 0,
            }
        )


def test_cart_item_quantity_cannot_exceed_99():
    with pytest.raises(ValidationError):
        CartItemCreate.model_validate(
            {
                "variant_id": str(uuid.uuid4()),
                "quantity": 100,
            }
        )


def test_valid_cart_item_request():
    payload = CartItemCreate.model_validate(
        {
            "variant_id": str(uuid.uuid4()),
            "quantity": 3,
        }
    )

    assert payload.quantity == 3


def test_cart_update_quantity_validation():
    payload = CartItemUpdate.model_validate({"quantity": 5})
    assert payload.quantity == 5


def test_guest_cart_merge_accepts_multiple_items():
    first_variant = uuid.uuid4()
    second_variant = uuid.uuid4()

    payload = GuestCartMergeRequest.model_validate(
        {
            "items": [
                {"variant_id": str(first_variant), "quantity": 2},
                {"variant_id": str(second_variant), "quantity": 1},
            ]
        }
    )

    assert len(payload.items) == 2


def test_guest_cart_merge_rejects_more_than_100_items():
    items = [
        {
            "variant_id": str(uuid.uuid4()),
            "quantity": 1,
        }
        for _ in range(101)
    ]

    with pytest.raises(ValidationError):
        GuestCartMergeRequest.model_validate({"items": items})


def test_guest_wishlist_merge_requires_authentication():
    response = client.post(
        "/api/v1/wishlist/merge",
        json={"product_ids": []},
    )

    assert response.status_code == 401


def test_guest_wishlist_merge_accepts_multiple_products():
    first_product = uuid.uuid4()
    second_product = uuid.uuid4()

    payload = GuestWishlistMergeRequest.model_validate(
        {
            "product_ids": [
                str(first_product),
                str(second_product),
            ]
        }
    )

    assert len(payload.product_ids) == 2


def test_guest_wishlist_merge_accepts_empty_list():
    payload = GuestWishlistMergeRequest.model_validate({"product_ids": []})

    assert payload.product_ids == []


def test_guest_wishlist_merge_rejects_more_than_200_products():
    product_ids = [str(uuid.uuid4()) for _ in range(201)]

    with pytest.raises(ValidationError):
        GuestWishlistMergeRequest.model_validate({"product_ids": product_ids})
