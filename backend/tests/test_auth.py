import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.main import app
from app.models.user import User


client = TestClient(app)


def test_complete_customer_authentication_flow():
    email = f"auth-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2026"

    try:
        # Register
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "NEXORA Test Customer",
                "email": email,
                "password": password,
            },
        )

        assert register_response.status_code == 201
        assert register_response.json()["user"]["email"] == email
        assert client.cookies.get("nexora_access")
        assert client.cookies.get("nexora_refresh")

        # Get current user
        me_response = client.get("/api/v1/auth/me")

        assert me_response.status_code == 200
        assert me_response.json()["user"]["email"] == email
        assert me_response.json()["user"]["role"] == "customer"

        # Refresh session
        old_refresh = client.cookies.get("nexora_refresh")

        refresh_response = client.post("/api/v1/auth/refresh")

        assert refresh_response.status_code == 200
        assert client.cookies.get("nexora_refresh") != old_refresh

        # Logout
        logout_response = client.post("/api/v1/auth/logout")

        assert logout_response.status_code == 200

        # Authenticated endpoint should now reject the request.
        me_after_logout = client.get("/api/v1/auth/me")

        assert me_after_logout.status_code == 401

        # Login again
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

        assert login_response.status_code == 200

        # Login should establish a working session.
        me_after_login = client.get("/api/v1/auth/me")

        assert me_after_login.status_code == 200

    finally:
        client.cookies.clear()

        with SessionLocal() as db:
            user = db.scalar(
                select(User).where(User.email == email)
            )

            if user:
                db.delete(user)
                db.commit()
