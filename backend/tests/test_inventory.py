import uuid

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.catalogue import VariantUpdate
from app.schemas.inventory import InventoryAdjustmentRequest

client = TestClient(app)


# ---------------- ADMIN ACCESS TESTS ----------------


def test_inventory_summary_requires_admin():
    response = client.get("/api/v1/admin/inventory/summary")

    assert response.status_code == 401


def test_inventory_list_requires_admin():
    response = client.get("/api/v1/admin/inventory")

    assert response.status_code == 401


def test_inventory_adjustment_requires_admin():
    response = client.post(
        "/api/v1/admin/inventory/adjustments",
        json={
            "variant_id": str(uuid.uuid4()),
            "movement_type": "stock_in",
            "quantity": 10,
            "reason": "New stock received",
        },
    )

    assert response.status_code == 401


def test_inventory_movements_require_admin():
    response = client.get("/api/v1/admin/inventory/movements")

    assert response.status_code == 401


def test_inventory_threshold_requires_admin():
    response = client.patch(
        f"/api/v1/admin/inventory/{uuid.uuid4()}/threshold",
        json={"low_stock_threshold": 10},
    )

    assert response.status_code == 401


# ---------------- VARIANT STOCK VALIDATION ----------------


def test_variant_update_rejects_stock_quantity():
    with pytest.raises(ValidationError):
        VariantUpdate.model_validate(
            {
                "stock_quantity": 50,
            }
        )


def test_variant_update_accepts_product_fields():
    payload = VariantUpdate.model_validate(
        {
            "sku": "NEXORA-TEST-001",
            "name": "Updated Variant",
            "price": "1499.00",
            "is_active": True,
        }
    )

    assert payload.sku == "NEXORA-TEST-001"
    assert payload.name == "Updated Variant"
    assert payload.price == 1499
    assert payload.is_active is True


# ---------------- INVENTORY REQUEST VALIDATION ----------------


def test_stock_in_requires_positive_quantity():
    with pytest.raises(ValidationError):
        InventoryAdjustmentRequest.model_validate(
            {
                "variant_id": str(uuid.uuid4()),
                "movement_type": "stock_in",
                "quantity": 0,
                "reason": "New stock received",
            }
        )


def test_stock_out_requires_positive_quantity():
    with pytest.raises(ValidationError):
        InventoryAdjustmentRequest.model_validate(
            {
                "variant_id": str(uuid.uuid4()),
                "movement_type": "stock_out",
                "quantity": 0,
                "reason": "Damaged stock removed",
            }
        )


def test_valid_inventory_adjustment_request():
    payload = InventoryAdjustmentRequest.model_validate(
        {
            "variant_id": str(uuid.uuid4()),
            "movement_type": "stock_in",
            "quantity": 25,
            "reason": "New stock received",
            "reference": "PO-2026-001",
        }
    )

    assert payload.movement_type == "stock_in"
    assert payload.quantity == 25
    assert payload.reference == "PO-2026-001"


def test_invalid_inventory_movement_type_is_rejected():
    with pytest.raises(ValidationError):
        InventoryAdjustmentRequest.model_validate(
            {
                "variant_id": str(uuid.uuid4()),
                "movement_type": "invalid",
                "quantity": 10,
                "reason": "Test invalid movement",
            }
        )
