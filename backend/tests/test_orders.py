
import uuid

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas.orders import (
    ReturnCreate,
    AdminOrderStatusUpdate,
    ReturnDecision,
    ReturnReceived,
)


client = TestClient(app)


def test_customer_order_list_requires_authentication():
    response = client.get("/api/v1/users/me/orders")
    assert response.status_code == 401


def test_customer_order_detail_requires_authentication():
    response = client.get(
        f"/api/v1/users/me/orders/{uuid.uuid4()}"
    )
    assert response.status_code == 401


def test_customer_order_history_requires_authentication():
    response = client.get(
        f"/api/v1/users/me/orders/{uuid.uuid4()}/history"
    )
    assert response.status_code == 401


def test_customer_order_cancellation_requires_authentication():
    response = client.post(
        f"/api/v1/users/me/orders/{uuid.uuid4()}/cancel",
        json={"reason": "Changed my mind"},
    )
    assert response.status_code == 401


def test_customer_returns_require_authentication():
    response = client.get("/api/v1/users/me/returns")
    assert response.status_code == 401


def test_customer_return_request_requires_authentication():
    response = client.post(
        f"/api/v1/users/me/orders/{uuid.uuid4()}/returns",
        json={
            "reason": "Damaged item",
            "items": [
                {
                    "order_item_id": str(uuid.uuid4()),
                    "quantity": 1,
                }
            ],
        },
    )
    assert response.status_code == 401


def test_customer_invoice_requires_authentication():
    response = client.get(
        f"/api/v1/users/me/orders/{uuid.uuid4()}/invoice"
    )
    assert response.status_code == 401


def test_admin_order_list_requires_admin():
    response = client.get("/api/v1/admin/orders")
    assert response.status_code == 401


def test_admin_order_status_requires_admin():
    response = client.patch(
        f"/api/v1/admin/orders/{uuid.uuid4()}/status",
        json={"status": "processing"},
    )
    assert response.status_code == 401


def test_admin_returns_require_admin():
    response = client.get("/api/v1/admin/returns")
    assert response.status_code == 401


def test_admin_refunds_require_admin():
    response = client.get("/api/v1/admin/refunds")
    assert response.status_code == 401


def test_admin_refund_submission_requires_admin():
    response = client.post(
        f"/api/v1/admin/refunds/{uuid.uuid4()}/submit"
    )
    assert response.status_code == 401


def test_return_request_validation():
    with pytest.raises(ValidationError):
        ReturnCreate.model_validate(
            {
                "reason": "x",
                "items": [],
            }
        )


def test_return_request_accepts_valid_payload():
    payload = ReturnCreate.model_validate(
        {
            "reason": "Damaged product",
            "customer_note": "Product arrived damaged.",
            "items": [
                {
                    "order_item_id": str(uuid.uuid4()),
                    "quantity": 1,
                }
            ],
        }
    )

    assert payload.reason == "Damaged product"
    assert len(payload.items) == 1


def test_admin_order_status_rejects_invalid_status():
    with pytest.raises(ValidationError):
        AdminOrderStatusUpdate.model_validate(
            {"status": "completed"}
        )


def test_admin_order_status_accepts_valid_status():
    payload = AdminOrderStatusUpdate.model_validate(
        {
            "status": "shipped",
            "note": "Handed to delivery partner.",
        }
    )

    assert payload.status == "shipped"


def test_return_decision_rejects_invalid_decision():
    with pytest.raises(ValidationError):
        ReturnDecision.model_validate(
            {"decision": "maybe"}
        )


def test_return_received_validation():
    payload = ReturnReceived.model_validate(
        {
            "restock_items": True,
            "admin_note": "Items inspected.",
        }
    )

    assert payload.restock_items is True
