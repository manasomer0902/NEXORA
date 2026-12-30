import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_public_catalogue_endpoints_are_available():
    categories = client.get("/api/v1/categories")
    products = client.get("/api/v1/products")

    assert categories.status_code == 200
    assert products.status_code == 200
    assert "categories" in categories.json()
    assert "items" in products.json()
    assert "total" in products.json()


def test_product_listing_pagination_validation():
    response = client.get("/api/v1/products?page=0")

    assert response.status_code == 422


def test_product_listing_sort_validation():
    response = client.get("/api/v1/products?sort=invalid")

    assert response.status_code == 422


def test_missing_product_returns_404():
    response = client.get(f"/api/v1/products/missing-product-{uuid.uuid4().hex}")

    assert response.status_code == 404


def test_missing_category_returns_404():
    response = client.get(f"/api/v1/categories/missing-category-{uuid.uuid4().hex}")

    assert response.status_code == 404


def test_admin_product_creation_requires_authentication():
    response = client.post(
        "/api/v1/admin/products",
        json={},
    )

    assert response.status_code == 401


def test_admin_category_creation_requires_authentication():
    response = client.post(
        "/api/v1/admin/categories",
        json={},
    )

    assert response.status_code == 401
