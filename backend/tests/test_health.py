from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["data"]["status"] == "running"


def test_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["data"]["application"] == "NEXORA"
    assert data["data"]["status"] == "healthy"
    assert data["data"]["database"] == "connected"


def test_health_endpoint_returns_request_id():
    response = client.get("/api/v1/health")

    assert response.headers.get("X-Request-ID")
