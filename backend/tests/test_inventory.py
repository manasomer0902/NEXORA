from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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
            "variant_id": "00000000-0000-0000-0000-000000000001",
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
        "/api/v1/admin/inventory/00000000-0000-0000-0000-000000000001/threshold",
        json={"low_stock_threshold": 10},
    )

    assert response.status_code == 401
